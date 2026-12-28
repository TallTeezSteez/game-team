"""The people behind the launcher: who played what and for how long, what they wrote, who may play and with which code of their own.

Each person gets one code, so one can be taken away without the others noticing. A code is told once, to the owner. Here lies only a slow, salted
hash of it, and a quick one for each game that only that game's own server ever gets. Five words and a number are about 63 bits, nobody guesses that.
"""
import base64
import datetime
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing

from payments import Refused, require

PEOPLE, PLAYED, LETTERS, PCS, ROUNDS = 60, 3000, 100, 6, 300000
KINDS = ("bug", "idea", "word")
GAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Short words for a code, from the English list of BIP-39 (MIT licence, github.com/bitcoin/bips), without the ones nobody wants in an invite
WORDS = """able about above act actor adapt add admit adult again age agent agree ahead aim air aisle album alert alien all alley allow alone alpha also alter
among angle ankle any apart apple april arch area arena argue arm armed armor army arrow art ask asset audit aunt auto avoid awake aware away axis
baby bacon badge bag ball bar base basic beach bean beef begin below belt bench best bid bike bind bird birth black bless blue blur blush board boat
body boil bonus book boost boss box brain brand brass brave bread brick brief bring brisk broom brown brush buddy build bulb bulk burst bus busy buyer
buzz cabin cable cake call calm camp can canal candy canoe car card cargo carry cart case cash cat catch cause cave chair chalk chase chat check chef
chest chief chunk churn cigar city civil claim clap claw clay clean clerk click cliff climb clip clock clog close cloth cloud clown club clump coach
coast code coil coin color come comic cook cool copy coral core corn cost couch cover crack craft cram crane crawl crazy cream creek crew crisp crop
cross crowd cube cup curve cute cycle dad dance dash dawn day deal deer defy delay depth desk dial diary dice diet dish dog doll donor door dose dove
draft drama draw dream dress drift drill drip drive drop drum dry duck dune dust dutch duty eager eagle early earn earth east easy echo edge edit egg
eight elbow elder elite else empty enact end enemy enjoy enter entry equal equip era essay exact exist exit extra eye face fade faint faith fall false
fame fan fancy farm feed feel fence few fiber field file film final find fine fire firm first fish fit fix flag flame flash flat flee flip float flock
floor fluid flush fly foam focus fog foil fold food foot fork forum found fox frame fresh frog front frost frown fruit fuel fun funny fury gain game
gap gate gauge gaze genre giant gift give glad glare glass glide globe glory glove glow glue goat gold good goose gown grab grace grain grant grape
grass great green grid grit group grow guard guess guide gym habit hair half hand happy hard hat have hawk head heart heavy hello help hen hero high
hill hint hip hire hobby hold hole home honey hood hope horn horse host hotel hour hover hub huge humor hurry ice icon idea image inch index inner
input into iron issue item ivory jar jazz jeans jelly jewel job join joke joy judge juice jump just keen keep key kind kit kite kiwi knee know lab
label labor lake lamp large later latin laugh lava law lawn layer leaf learn leave left leg legal lemon lend lens level life lift light like limb
limit link lion list live load loan local lock logic long loop loud love loyal lucky lunar lunch magic maid mail main major make mango maple march
mask mass match math maze mean meat medal media melt menu merge merit merry mesh metal milk mimic mind minor miss mix mixed model mom month moon moral
more motor mouse move movie much mule music must myth name near neck need nerve nest net never news next nice night noble noise north nose note novel
now nurse nut oak obey occur ocean odor off offer often oil okay old olive omit once one onion only open opera orbit order organ other outer oval oven
over own owner ozone pact page pair palm panda panel paper park party pass patch path pause pave peace pear pen pet phone photo piano piece pilot pink
pipe pitch pizza place plate play pluck plug poem poet point polar pole pond pony pool post power price pride print prize proof proud pull pulp pulse
pupil puppy purse push put quick quit quiz quote rack radar radio rail rain raise rally ramp ranch range rapid rare rate raven raw razor ready real
rebel relax rely renew rent rib rice rich ride ridge rifle right rigid ring rival river road roast robot roof room rose rough round route royal rug
rule run rural safe sail salad salon salt same sand sauce save say scale scan scene scout scrap scrub sea seat seed seek sell sense setup seven shaft
share shed shell shift shine ship shoe shoot shop short shove shrug shy side sight sign silk silly since sing siren six size skate ski skill skin
skirt sleep slice slide slim slot slow slush small smart smile smoke snack snake snap sniff snow soap sock soda soft solar solid solve song soon sort
soul sound soup south space spare spawn speak speed spell spend spice spike spin split spoil spoon sport spot spray staff stage stamp stand start
state stay steak steel stem step stick still stock stone stool story stove stuff style such sugar suit sun sunny super sure surge swamp swap swarm
sweet swift swim swing syrup table tag tail talk tank tape task taste taxi teach team tell ten tent term test text thank that theme then there they
thing this three throw thumb tide tiger tilt time tiny tip title toast today token tone tool tooth top topic torch total tower town toy track trade
train tray treat tree trend trial tribe trim trip truck true truly trust truth try tube tuna turn twice twin twist two type uncle under undo unit
until upon upper urban urge usage use used usual vague valid valve van vapor vast vault venue verb very video view visa visit vital vivid vocal voice
void wage wagon wait walk wall want warm wash water wave way wear web west wet whale what wheat wheel when where whip wide width wife wild will win
wing wink wire wise wish wolf wood wool word work world worth wrap wrist write yard year you young youth zebra zero zone zoo""".split()


def is_game(name):
    return isinstance(name, str) and len(name) <= 40 and GAME.fullmatch(name) is not None


def is_who(who):
    return isinstance(who, str) and re.fullmatch("[0-9a-f]{32}", who) is not None


def line(value, most):
    return re.sub(r"[\x00-\x1f\x7f]+", " ", str(value if value is not None else "")).strip()[:most]


def sha(words):
    return hashlib.sha256(words.encode()).hexdigest()


def tidy(code):
    """Typed any way: capitals, spaces and dashes don't matter. The launcher writes it the same way."""
    return "-".join(re.findall(r"[^\W_]+", str(code or "")[:200].lower()))


def stamp(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{int(seconds * 1000) % 1000:03d}Z"


class Pacer:
    """So often one address may ask in a while, and all of them together. Counted in memory only and never written down."""

    def __init__(self, each, all_, span):
        self.each, self.all, self.span, self.since, self.sum, self.tries, self.lock = each, all_, span, 0, 0, {}, threading.Lock()

    def full(self, address, now):
        with self.lock:
            if now - self.since > self.span:
                self.since, self.sum, self.tries = now, 0, {}
            if self.tries.get(address, 0) >= self.each or self.sum >= self.all:
                return True
            self.tries[address] = self.tries.get(address, 0) + 1
            self.sum += 1
            return False

    def forgive(self, address):
        with self.lock:
            self.sum -= bool(self.tries.pop(address, 0))


class People:
    clock = staticmethod(time.time)
    least = 1.0  # so long an answer about a code takes at least, right or wrong

    def __init__(self, root, brand, owner_hash):
        self.file, self.brand, self.owner_hash = root / "people.sqlite", brand, owner_hash
        self.tries, self.letters = Pacer(8, 200, 600), Pacer(200, 2000, 86400)
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS notes (name TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def connect(self):
        return sqlite3.connect(self.file, timeout=8, isolation_level=None)

    @staticmethod
    def read(db, name):
        row = db.execute("SELECT body FROM notes WHERE name=?", (name,)).fetchone()
        return json.loads(row[0]) if row else None

    @staticmethod
    def write(db, name, value):
        db.execute("INSERT OR REPLACE INTO notes VALUES(?,?)", (name, json.dumps(value, ensure_ascii=False)))

    def access(self, db):
        return self.read(db, "access") or {"format": 1, "salt": base64.b64encode(secrets.token_bytes(16)).decode(), "games": {}, "servers": {}, "people": []}

    def now(self):
        return stamp(self.clock())

    # ---- codes

    @staticmethod
    def lock(access, code):
        return base64.b64encode(hashlib.pbkdf2_hmac("sha256", tidy(code).encode(), base64.b64decode(access["salt"]), ROUNDS, 24)).decode()

    def new_code(self, access, one, games):
        """Told once, to the owner, and the old one stops working."""
        code = "-".join([*(secrets.choice(WORDS) for _ in range(5)), str(1000 + secrets.randbelow(9000))])
        one["lock"], one["keys"] = self.lock(access, code), {game: sha(f"{game}:{code}") for game in games}
        # Whoever had the old code types the new one first. Only then do we know which PC is really theirs, and not one it was passed on to
        before = list(one["used"])
        one["past"] = list(dict.fromkeys([*one["past"], *before]))[-PCS:]
        one["who"] = [who for who in one["who"] if who not in before]
        one["coded"], one["used"] = self.now(), {}
        return code

    # ---- who may what

    @staticmethod
    def rule(access, game):
        return access["games"].get(game, {"open": True, "shared": False})

    @staticmethod
    def taken(one, who, game):
        return one["games"].get(game) == "out" and (who in one["who"] or who in one["past"])

    def may(self, access, who, game):
        """Being let in by name wins over having been taken out by the number of a launcher."""
        if any(who in one["who"] and (one["me"] or one["games"].get(game) == "in") for one in access["people"]):
            return True
        return not any(self.taken(one, who, game) for one in access["people"]) and self.rule(access, game)["open"]

    def answer(self, access, who):
        """What a launcher hears about itself. A game that isn't named is open."""
        games = set(access["games"]) | {game for one in access["people"] for game in one["games"] if who in one["who"] or self.taken(one, who, game)}
        return {"games": {game: self.may(access, who, game) for game in sorted(games)}, "own": any(one["lock"] and who in one["used"] for one in access["people"]),
                "shared": {game: self.rule(access, game)["shared"] for game in access["games"]}}

    def meet(self, access, person, who):
        """Somebody typed their own code: from now on we know which launcher is theirs. Whoever was taken out stays out under their old entry."""
        person["who"] = [*(one for one in person["who"] if one != who), who][-PCS:]
        person["used"] = {one: when for one, when in {who: self.now(), **person["used"]}.items() if one in person["who"]}
        for old in access["people"]:
            out = "out" in old["games"].values()
            if who in old["past"] and (old is person or not out):
                old["past"].remove(who)
            if old is person or who not in old["who"]:
                continue
            old["who"].remove(who)  # the newer code counts
            old["used"].pop(who, None)
            if not old["lock"]:
                old["games"] = {game: said for game, said in old["games"].items() if said != "in"}
            if out:
                old["past"] = list(dict.fromkeys([*old["past"], who]))[-PCS:]
        access["people"] = [one for one in access["people"] if one["lock"] or one["games"]]

    @staticmethod
    def forget(access, which):
        """Everything about somebody goes, except that they were taken out of a game. The owner's own entry stays."""
        left = []
        for one in access["people"]:
            if which(one) and not one["me"]:
                out = {game: said for game, said in one["games"].items() if said == "out"} if one["who"] or one["past"] else {}
                if not out:
                    continue
                one.update(games=out, lock="", keys={}, coded="", used={})
            left.append(one)
        access["people"] = left

    @staticmethod
    def shows(access, one):
        """A new code isn't typed at once: until then the only PC that had the old one still shows with its person."""
        lone = len(one["past"]) == 1 and not one["used"] and not any(one["past"][0] in each["who"] for each in access["people"])
        return one["who"] + one["past"] if lone else one["who"]

    def view(self, access):
        return {"games": access["games"], "servers": {game: True for game in access["servers"]},
                "people": [{**{key: one[key] for key in ("id", "name", "since", "games", "coded", "used", "me")}, "who": self.shows(access, one), "own": bool(one["lock"])} for one in access["people"]]}

    def guests(self, access, game):
        """For a dedicated server: the fingerprints of the codes that open it, and the launchers that were taken out."""
        rule = self.rule(access, game)
        welcome = {who for one in access["people"] if one["me"] or one["games"].get(game) == "in" for who in one["who"]}
        return {"shared": rule["open"] and rule["shared"],
                "in": [{"key": one["keys"][game], "name": one["name"]} for one in access["people"] if game in one["keys"] and (one["me"] or one["games"].get(game) == "in" or rule["open"] and one["games"].get(game) != "out")],
                "out": [{"who": who, "name": one["name"]} for one in access["people"] if one["games"].get(game) == "out" for who in dict.fromkeys([*one["who"], *one["past"]]) if who not in welcome]}

    # ---- what the owner's launcher changes. False: it can't be done, and nothing is written

    def person(self, access, body):
        found = next((one for one in access["people"] if (one["id"] == body["id"] if body.get("id") else is_who(body.get("who")) and body["who"] in one["who"])), None)
        return found or (self.made(access, line(body.get("name"), 20), [body["who"]]) if is_who(body.get("who")) and not body.get("id") else None)

    def made(self, access, name, who):
        if len(access["people"]) >= PEOPLE:
            return None
        one = {"id": secrets.token_hex(8), "name": name, "since": self.now(), "who": who, "games": {}, "lock": "", "keys": {}, "coded": "", "used": {}, "past": [], "me": False}
        access["people"].append(one)
        return one

    def change(self, access, body):
        do, game = body.get("do"), body.get("game")
        some = lambda key: list(dict.fromkeys(one for one in body.get(key) or [] if is_game(one)))[:24]
        if do == "rule":
            if not is_game(game):
                return False
            opened = body.get("open") is not False
            access["games"][game] = {"open": opened, "shared": opened and (body["shared"] if isinstance(body.get("shared"), bool) else self.rule(access, game)["shared"])}
            for each in [] if opened else (body.get("stay") or [])[:PEOPLE]:  # whoever has played so far stays in
                one = self.person(access, each) if is_who(each.get("who")) else None
                if one and not one["me"] and one["games"].get(game) != "out":
                    one["games"][game] = "in"
        elif do == "door":
            one = self.person(access, body) if is_game(game) and body.get("say") in ("in", "out", "") else None
            if not one or one["me"]:
                return False
            if body["say"] == "in" and not one["lock"]:
                one["who"] = self.shows(access, one)
            one["games"].pop(game, None)
            if body["say"]:
                one["games"][game] = body["say"]
            if not one["lock"] and not one["games"]:
                access["people"].remove(one)
        elif do == "invite":
            name = line(body.get("name"), 20)
            one = self.made(access, name, []) if name else None
            if not one:
                return False
            one["games"] = {each: "in" for each in some("games")}
            return self.new_code(access, one, list(dict.fromkeys(some("known") + some("games"))))
        elif do == "code":
            one = self.person(access, body)
            if not one or one["me"]:
                return False
            one["name"] = one["name"] or line(body.get("name"), 20) or "Friend"
            for each in some("games"):
                if one["games"].get(each) != "out":
                    one["games"][each] = "in"
            return self.new_code(access, one, some("known"))
        elif do == "me":  # the owner's own code, which no switch ever locks out
            one = next((each for each in access["people"] if each["me"]), None) or self.made(access, "", [])
            if not one:
                return False
            one.update(me=True, name=line(body.get("name"), 20) or one["name"] or "The owner")
            return self.new_code(access, one, some("known"))
        elif do == "server":
            if not is_game(game) or not re.fullmatch("[0-9a-f]{64}", str(body.get("print"))):
                return False
            access["servers"][game] = body["print"]
            access["games"].setdefault(game, {"open": True, "shared": body.get("shared") is True})
        elif do == "drop":
            require(re.fullmatch("[0-9a-f]{16}", str(body.get("id"))))
            self.forget(access, lambda one: one["id"] == body["id"])
        else:
            raise Refused()
        return True

    # ---- what players send

    def played(self, person, body):
        one, whole = body.get("played") or {}, lambda value: min(2880, max(0, round(float(value or 0))))
        start = datetime.datetime.fromisoformat(str(one.get("start")).replace("Z", "+00:00")).timestamp()
        require(is_game(one.get("game")) and 1767225600 < start < self.clock() + 86400)
        fresh = {"game": one["game"], "build": line(one.get("build"), 60), "start": stamp(start), "minutes": whole(one.get("minutes")), "open": whole(one.get("open")),
                 "server": one.get("server") is True, "end": one["end"] if one.get("end") in ("closed", "crashed") else "unknown"}
        did = {line(what, 40): line(value, 80) for what, value in list((one.get("did") or {}).items())[:24]}  # what the game itself says about the round, like "Day: 14"
        if any(did.values()):
            fresh["did"] = {what: value for what, value in did.items() if what and value}
        person["played"] = [each for each in person["played"] if (each["start"], each["game"]) != (fresh["start"], fresh["game"])] + [fresh]  # sent twice when an answer got lost
        person["played"] = person["played"][-PLAYED:]

    def letter(self, person, body):
        text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", re.sub(r"\r\n?", "\n", str(body.get("text") or ""))).strip()[:4000]
        require(is_game(body.get("game")) and text)
        now, recent = self.clock(), stamp(self.clock() - 3600)
        if any(one["text"] == text and one["at"] >= recent for one in person["letters"]):
            return
        if sum(one["at"] >= recent for one in person["letters"]) >= 20:
            raise OSError("Later")
        while any(one["at"] == stamp(now) for one in person["letters"]):
            now += 0.001  # the owner puts a letter away by its moment
        person["letters"].append({"at": stamp(now), "game": body["game"], "build": line(body.get("build"), 60), "name": line(body.get("name"), 20), "text": text,
                                  "pc": line(body.get("pc"), 300), **({"kind": body["kind"]} if body.get("kind") in KINDS else {})})
        person["letters"] = person["letters"][-LETTERS:]

    def note(self, db, who, name, work):
        """Changes one player's page. Full: they hear "later", so their launcher keeps what it has."""
        person = self.read(db, who)
        if not person:
            if db.execute("SELECT count(*) FROM notes").fetchone()[0] > PEOPLE:
                raise OSError("Full")
            person = {"name": "", "since": self.now(), "played": [], "letters": []}
        work(person)
        person["seen"], person["name"] = self.now(), line(name, 20) or person["name"]
        self.write(db, who, person)

    # ---- the doors

    def is_owner(self, env):
        given = env.get(self.brand.environ("Owner"), "")
        return bool(given) and hmac.compare_digest(sha(given), self.owner_hash)

    def door(self, db, env, method, name, body, ask):
        who = body.get("who")
        if name == "server" and method == "GET":  # a dedicated server asks once a minute, with the key that lies beside it
            access = self.access(db)
            require(is_game(ask.get("game")) and hmac.compare_digest(sha(env.get(self.brand.environ("Server"), "")), access["servers"].get(ask["game"], "")))
            return self.guests(access, ask["game"])
        if name == "friends":
            require(self.is_owner(env))
            if method == "DELETE":
                require(is_who(ask.get("who")))
                db.execute("DELETE FROM notes WHERE name=?", (ask["who"],))
                access = self.access(db)
                self.forget(access, lambda one: ask["who"] in one["who"])
                self.write(db, "access", access)
                return {"gone": True, "access": self.view(access)}
            return {"people": [{"who": one, **json.loads(page)} for one, page in db.execute("SELECT name, body FROM notes WHERE name!='access'")], "access": self.view(self.access(db))}
        require(method == "POST")
        if name == "manage":
            require(self.is_owner(env))
            if body.get("do") == "done":
                page = self.read(db, who) if is_who(who) else None
                letter = next((one for one in page["letters"] if one["at"] == body.get("at")), None) if page else None
                if letter:
                    letter["done"] = body.get("done") is not False
                    self.write(db, who, page)
                return {"ok": letter is not None}
            access = self.access(db)
            said = self.change(access, body)
            if said is False:
                access = self.access(db)
            else:
                self.write(db, "access", access)
            return {"ok": said is not False, **({"full": True} if said is False and len(access["people"]) >= PEOPLE else {}), **({"code": said} if isinstance(said, str) else {}), "access": self.view(access)}
        require(is_who(who))
        if name == "may":
            return self.answer(self.access(db), who)
        if name == "code":
            access = self.access(db)
            typed, found = self.lock(access, body.get("code")), None
            for one in access["people"]:  # always the same work, however wrong it is
                if one["lock"] and hmac.compare_digest(one["lock"], typed):
                    found = one
            if not found:
                return {"right": False}
            self.meet(access, found, who)
            self.write(db, "access", access)
            return {"right": True, **self.answer(access, who)}
        if name == "played" and body.get("forget") is True:
            db.execute("DELETE FROM notes WHERE name=?", (who,))
        elif name == "played":
            self.note(db, who, body.get("name"), lambda person: self.played(person, body))
        elif name == "feedback":
            self.note(db, who, "", lambda person: self.letter(person, body))
        else:
            raise Refused()
        return {"saved": True}

    def __call__(self, env, start):
        status, reply, begun = "200 OK", {}, time.monotonic()
        name, method, address = env.get("PATH_INFO", "").strip("/"), env["REQUEST_METHOD"], env.get("REMOTE_ADDR", "")
        try:
            ask = dict(one.split("=", 1) for one in env.get("QUERY_STRING", "").split("&") if "=" in one)
            size = int(env.get("CONTENT_LENGTH") or 0)
            require(0 <= size <= 200000)
            body = json.loads(env["wsgi.input"].read(size)) if size else {}
            require(isinstance(body, dict))
            pacer = self.tries if name == "code" else self.letters if name in ("played", "feedback") else None
            if pacer and pacer.full(address, self.clock()):
                status = "429 Too Many Requests"
            else:
                with closing(self.connect()) as db, db:
                    db.execute("BEGIN IMMEDIATE")
                    reply = self.door(db, env, method, name, body, ask)
                if name == "code" and reply["right"]:
                    self.tries.forgive(address)
        except Refused:
            # A round or letter that will never be right is dropped by the launcher, anything else hears that there is nothing here
            status, reply = ("200 OK", {"saved": False}) if name in ("played", "feedback") else ("404 Not Found", {})
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            status, reply = ("200 OK", {"saved": False}) if name in ("played", "feedback") else ("400 Bad Request", {})
        except (sqlite3.Error, OSError):
            status = "503 Service Unavailable"
        if name == "code":
            time.sleep(max(0, self.least - (time.monotonic() - begun)))
        data = json.dumps(reply).encode()
        start(status, [("Content-Type", "application/json"), ("Cache-Control", "no-store"), ("Content-Length", str(len(data)))])
        return [data]
