"""The two files everything else is made from.

launcher.json  in the game: what this game is and what it can do
brand.json     in the owner's launcher folder: whose launcher it is. Never a password, a key or an address at home

Both are checked here, so a mistake is found before anything is built from it.
"""
import json
import re
from pathlib import Path

GAME_FILE = "launcher.json"
BRAND_FILE = "brand.json"
LETTERS = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # no 0 and O, no 1, I and L: nobody mixes them up
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
BUILD = re.compile(r"\d{8}-\d{6}-[0-9a-f]{7,40}")
MODULE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
PLAIN = re.compile(r"[A-Za-z0-9-]+")
MODES = ("server", "host", "invite")
TAKEN = ("official", "test", "library", "launcher", "pictures", "server", "server-test", "servers")
CHANNELS = ("official", "test")
# Keys and sign-ins that show by themselves, wherever they stand
KEYS = re.compile(r"\b[rs]k_(?:live|test)_\w{6}|\bwhsec_\w{6}|\bgh[oprsu]_\w{20}|\bgithub_pat_\w{20}|\bglpat-[\w-]{16}|\bAKIA[0-9A-Z]{16}|\bAIza[\w-]{30}|\bxox[abeoprs]-[\w-]{10}"
                  r"|\bsk-(?:ant-|proj-)?\w{20}|discord(?:app)?\.com/api/webhooks/\d|PRIVATE KEY-----(?:\\[nr]|\s){1,4}[\w+/=:,-]{10}")
# https://name:password@place, whatever is in the password. Nothing that everybody can read has a sign-in in an address
SIGNED = re.compile(r"://(?:[^\s/?#]{0,300}|[^\s/:@?#]{1,200}:(?!\d{1,5}(?:[/?#\"'\\]|\s|$))[^\s@]{0,300})@")
# The name of an option, as "--name", "/name" or "name=". Which words in it speak of a secret, anywhere or as the last one
OPTION = re.compile(r"(?<![^\s\"',])(?:-{1,2}|/|\+)([A-Za-z][\w.-]*)|([A-Za-z_][\w.-]*)[\"']?\s{0,9}=")
SECRET = re.compile(r"passw|passwd|passphrase|passcode|secret|token|ticket|credential|(?:api|access|private|auth|steam|user|license|sign|signing|join|server|host|client|account|encryption"
                    r"|invite|friend|room|lobby|game|master|admin|session)(?:key|code)s?(?![a-z])", re.I)
SPEAKS, LAST = {"pwd", "pw", "auth", "authorization", "jwt", "bearer", "otp", "creds", "cred"}, {"key", "keys", "code", "codes", "pass", "pin", "login"}
AFTER = {"value", "text", "string", "file", "path", "id"}
# Money in the smallest piece of its currency, the way Stripe counts it: 499 is 4.99 USD, but 500 is 500 JPY. https://docs.stripe.com/currencies
WHOLE = set("bif clp djf gnf jpy kmf krw mga pyg rwf vnd vuv xaf xof xpf".split())  # these have no cents
ROUND = {"isk", "ugx"}  # counted with two zeros behind, and never with cents
THOUSANDTHS = set("bhd jod kwd omr tnd".split())  # not supported here
REACH = ("home", "tailscale", "internet")
ENGINES = ("unreal", "other")


class Wrong(ValueError):
    """What is wrong, in words for a person."""


def need(right, words):
    if not right:
        raise Wrong(words)


def safe(path):
    """A path inside the game's own folder, on every system."""
    return (isinstance(path, str) and 0 < len(path) <= 200 and not re.search(r'[\\:*?"<>|\x00-\x1f]', path)
            and all(part not in ("", ".", "..") and part[-1] not in ". " for part in path.split("/")))


def tells(words):
    """What in these start words is, or names, a key, a code or a password. Other programs on the PC can read a command line, and the list of games
    is public. "" when there is nothing."""
    if KEYS.search(words) or SIGNED.search(words) or re.search(r"(?<![0-9A-Za-z])[0-9A-Fa-f]{24,}(?![0-9A-Za-z])", words):
        return "a value in them"
    if re.search(r"(?<!\S)[\"']?[^\s:@/\"'=]{1,100}:(?!//)[^\s@]{1,100}@[\w.-]+", words):  # name:password@place without the https
        return "a sign-in in them"
    if "{code}" in words.lower():
        return "{code}"
    for hit in OPTION.finditer(words):
        name = hit[1] or hit[2]
        parts = [one.lower() for one in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", name)]
        while len(parts) > 1 and parts[-1] in AFTER:
            parts.pop()
        if SECRET.search(re.sub(r"[_.:-]", "", name)) or SPEAKS & set(parts) or parts and parts[-1] in LAST:
            return name
    return ""


def quiet(words, where):
    found = tells(words)
    need(not found, f"{where}: {found} looks like a key, a code or a password. Those never go in start words, other programs on the PC can read them and the list of games is public. launcher/TOGETHER.md says how a game gets them")


def public(found, where):
    """Everybody can read this file or a list made from it."""
    text = json.dumps(found, ensure_ascii=False)
    need(not KEYS.search(text) and not SIGNED.search(text), f"There is a key or a password in {where}. Everybody can read what comes out of it. Take it out, and make a new one if it was sent anywhere")


def number(value, least, most):
    return type(value) is int and least <= value <= most


def read(path):
    try:
        found = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise Wrong(f"There is no {Path(path).name} in {Path(path).parent}") from None
    except ValueError as problem:
        raise Wrong(f"{Path(path).name} can't be read: {problem}") from None
    need(isinstance(found, dict), f"{Path(path).name} has to be one list of names and values")
    return found


def write(path, value):
    Path(path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def known(found, names, where):
    extra = sorted(set(found) - set(names))
    need(not extra, f"{where} has words nobody reads: {', '.join(extra)}")


class Brand:
    """Whose launcher this is. Everything a player, a game or a server sees gets its names from here."""
    WORDS = ("name", "company", "word", "accent", "site", "service", "releases", "code", "access", "price", "refund", "donate")

    def __init__(self, found):
        known(found, self.WORDS, BRAND_FILE)
        public(found, BRAND_FILE)
        self.found = {"company": "", "accent": "#5B8DEF", "site": "", "service": "", "releases": "", "access": "open", "price": {"amount": 0, "currency": "usd"}, "refund": {"days": 0, "hours": 0}, "donate": "", **found}
        need(all(isinstance(self.found.get(one, ""), str) for one in self.WORDS if one not in ("price", "refund")), f"Everything in {BRAND_FILE} but the price and the refund is text")
        self.name, self.word = self.found.get("name", ""), self.found.get("word", "")
        need(re.fullmatch(r"[^\W_][\w .'&-]{0,38}[^\W_]", self.name), "The launcher needs a name of up to 40 letters, like River Games Launcher. It becomes a file name, so no signs like : or /")
        need(re.fullmatch(r"[A-Z][A-Za-z0-9]{1,23}", self.word), "'word' is one word with a capital, like River. Folders and headers are made from it, and it never changes afterwards")
        self.company, self.accent, self.releases, self.access = (self.found[one] for one in ("company", "accent", "releases", "access"))
        need(re.fullmatch("#[0-9A-Fa-f]{6}", self.accent), "The colour looks like #5B8DEF")
        self.site, self.service, self.donate = (self.found[one].rstrip("/") for one in ("site", "service", "donate"))
        for one in (self.site, self.donate):
            need(one == "" or re.fullmatch(r"https://[^\s\"<>]+", one), "'site' and 'donate' are web addresses that start with https://, or empty")
        need(self.service == "" or re.fullmatch(r"https://(?=.*[a-z])[a-z0-9.-]+(?::\d+)?|http://127\.0\.0\.1:\d+", self.service), "'service' is your own server's name, like https://games.example.com, or empty. Never a plain number: the launcher goes to everybody")
        need(self.releases == "" or re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", self.releases), "'releases' is a GitHub repo like you/your-games, or empty")
        need(self.access in ("open", "locked"), "'access' is open or locked")
        need(self.access == "open" or self.service, "Locked games need your own server under 'service', it checks who may play")
        self.locked = self.access == "locked"
        self.code = self.found.get("code") or self.word[:3].lower()
        need(re.fullmatch(r"[a-z][a-z0-9]{1,5}", self.code), "'code' is two to six small letters, the start of every code that unlocks a game")
        self.found["code"], self.price, self.refund = self.code, price(self.found["price"]), self.found["refund"]
        need(isinstance(self.refund, dict) and set(self.refund) == {"days", "hours"} and number(self.refund["days"], 0, 365) and number(self.refund["hours"], 0, 1000), "A refund has the days after buying and the hours of play it is good for, 0 and 0 for no promise")

    @property
    def ticket(self):
        """How a start ticket reaches the game. Never on a command line, where other programs can read it."""
        return self.word.upper() + "_LAUNCH"

    @property
    def door(self):
        """How the game hears which private server the launcher used. It believes that one only by its fingerprint, which is built into the game."""
        return self.word.upper() + "_DOOR"

    def header(self, what):
        return f"X-{self.word}-{what}"

    def environ(self, what):
        return "HTTP_" + self.header(what).upper().replace("-", "_")

    def start_path(self, game, channel, build):
        need(ID.fullmatch(game) and channel in CHANNELS and BUILD.fullmatch(build), "A start needs a game, official or test, and a build like 20260101-120000-0123abc")
        return f"/library/start/{game}/{channel}/{build}"


LOOK = {"background": "", "behind": "empty", "accent": "", "one": False, "title": "", "message": "", "links": []}


def look(found):
    """How the whole launcher looks, for everybody who has it. It travels with the list of games, so nobody needs a new launcher for it."""
    known(found, LOOK, "The look")
    public(found, "the look")
    found = {**LOOK, **found}
    need(isinstance(found["background"], str) and re.fullmatch(r"(look-[0-9a-f]{12}\.jpg)?", found["background"]), "The background is set with --background <picture>")
    need(found["behind"] in ("empty", "all"), "'behind' is empty (only where a game has no picture) or all (behind every game)")
    need(isinstance(found["accent"], str) and re.fullmatch("(#[0-9A-Fa-f]{6})?", found["accent"]), "The colour looks like #5B8DEF")
    need(type(found["one"]) is bool, "One colour for every game is yes or no")
    for key, most, what in (("title", 14, "The name at the top"), ("message", 120, "The line for everybody")):
        need(isinstance(found[key], str) and len(found[key]) <= most and (not found[key] or found[key].isprintable()), f"{what} is one line of up to {most} letters")
    need(isinstance(found["links"], list) and len(found["links"]) <= 4, "There is room for four buttons")
    for one in found["links"]:
        need(isinstance(one, dict) and set(one) == {"name", "url"} and all(isinstance(each, str) for each in one.values()), "A button has a name and an address")
        need(0 < len(one["name"].strip()) <= 20 and one["name"].isprintable(), "A button's name has up to 20 letters")
        need(re.fullmatch(r"https://[^\s\"<>]{4,300}", one["url"]), f"The address of {one['name']} has to start with https://")
    return found


def price(found):
    need(isinstance(found, dict) and set(found) == {"amount", "currency"}, "A price has an amount and a currency")
    need(isinstance(found["currency"], str) and re.fullmatch("[a-z]{3}", found["currency"]), "A currency is three small letters, like usd")
    need(found["currency"] not in THOUSANDTHS, f"Prices in {found['currency'].upper()} aren't supported, it has three places behind the point")
    need(found["amount"] == 0 and type(found["amount"]) is int or number(found["amount"], 50, 10 ** 8 - 1), "A price counts the smallest piece of its currency, so 499 is 4.99 USD and 500 is 500 JPY: 0 for a free game, or 50 and more")
    need(found["currency"] not in ROUND or found["amount"] % 100 == 0, f"{found['currency'].upper()} has no cents, but is counted with two zeros behind: 500 {found['currency'].upper()} is 50000")
    return dict(found)


def sold_on_itch(found):
    """The game's page on itch.io and its number there, for a game that is sold on that page. {} when it isn't."""
    need(isinstance(found, dict) and (not found or set(found) == {"page", "id"}), "'itch' has the game's page and its number, like {\"page\": \"https://you.itch.io/river-town\", \"id\": 1234567}")
    if found:
        need(isinstance(found["page"], str) and re.fullmatch(r"https://[a-z0-9][a-z0-9-]*\.itch\.io/[A-Za-z0-9_-]+", found["page"]), "The itch.io page looks like https://you.itch.io/river-town")
        need(number(found["id"], 1, 10 ** 12), "The game's number on itch.io stands in the address when you edit it there: itch.io/game/edit/1234567")
    return dict(found)


def money(found):
    """A price in words. The launcher says it the same way (Cost in Library.cs)."""
    if not found["amount"]:
        return "free"
    amount = str(found["amount"]) if found["currency"] in WHOLE else str(found["amount"] // 100) if found["currency"] in ROUND else f"{found['amount'] / 100:.2f}"
    return f"{amount} {found['currency'].upper()}"


def priced(words, currency):
    """What somebody typed, like free, 5 or 4.99, as a price."""
    words = str(words).strip().lower().lstrip("$")
    if words in ("free", "0", "no", ""):
        return {"amount": 0, "currency": currency}
    if currency in WHOLE or currency in ROUND:
        need(re.fullmatch(r"\d{1,8}", words), f"The price is free or a whole amount like 500. {currency.upper()} has no cents")
        return price({"amount": int(words) * (100 if currency in ROUND else 1), "currency": currency})
    need(re.fullmatch(r"\d{1,6}([.]\d{1,2})?", words), "The price is free or an amount like 5 or 4.99")
    whole, _, part = words.partition(".")
    return price({"amount": int(whole) * 100 + int((part + "00")[:2]), "currency": currency})


class Game:
    """One game as the launcher, the library and the game itself see it."""
    WORDS = ("format", "id", "name", "line", "about", "accent", "face", "story", "picture", "logo", "engine", "module", "exe", "test_exe",
             "saves", "words", "open", "pipe", "multiplayer", "server", "price", "itch")

    def __init__(self, found, brand):
        known(found, self.WORDS, GAME_FILE)
        public(found, GAME_FILE)
        need(found.get("format") == 1, f"{GAME_FILE} needs \"format\": 1")
        self.brand, self.found = brand, found
        self.id, self.name, self.line = found.get("id", ""), found.get("name", ""), found.get("line", "")
        need(isinstance(self.id, str) and ID.fullmatch(self.id) and len(self.id) <= 40, "The ID is small letters, numbers and dashes, like river-town. It never changes afterwards")
        need(self.id not in TAKEN, f"{self.id} is a word the launcher uses itself. Take another ID")
        need(not re.search(r"-(?:test|preview)$", self.id), "The ID can't end in -test or -preview, the launcher uses those itself")
        need(isinstance(self.name, str) and 0 < len(self.name.strip()) <= 60 and self.name.isprintable(), "The game needs a name of up to 60 letters")
        need(isinstance(self.line, str) and len(self.line) <= 140, "The line under the name has up to 140 letters")
        self.accent, self.face, self.story = found.get("accent", "#8C8C96"), found.get("face", "Segoe UI"), found.get("story", [])
        need(isinstance(self.accent, str) and re.fullmatch("#[0-9A-Fa-f]{6}", self.accent), "The colour looks like #D2A65A")
        need(isinstance(self.face, str) and self.face and isinstance(self.story, list) and all(isinstance(one, str) for one in self.story), "The story is a list of paragraphs, the title face a font every PC has")
        self.picture = found.get("picture", "")
        need(self.picture == "" or safe(self.picture) and self.picture.lower().endswith(".jpg"), "The picture is a .jpg inside the game's folder")
        self.about, self.logo = found.get("about", ""), found.get("logo", "")
        need(isinstance(self.about, str) and len(self.about) <= 400 and (not self.about or self.about.isprintable()), "'about' says what one does in the game, in two or three sentences without spoilers, up to 400 letters")
        need(self.logo == "" or safe(self.logo) and self.logo.lower().endswith(".png"), "The logo is a square .png inside the game's folder, best 128 by 128 and see-through around it")
        self.engine, self.module = found.get("engine", "unreal"), found.get("module", "")
        need(self.engine in ENGINES, f"The engine is {' or '.join(ENGINES)}")
        need(self.engine != "unreal" or isinstance(self.module, str) and MODULE.fullmatch(self.module), "An Unreal game needs its module, the name of the folder in Source")
        unreal = f"{self.module}/Binaries/Win64/{self.module}"
        self.exe = found.get("exe") or (unreal + "-Win64-Shipping.exe" if self.engine == "unreal" else "")
        self.test_exe = found.get("test_exe") or (unreal + ".exe" if self.engine == "unreal" else self.exe)
        need(safe(self.exe) and safe(self.test_exe), "The program is a path inside the finished game, like MyGame/Binaries/Win64/MyGame-Win64-Shipping.exe")

        saves = found.get("saves", {})
        need(isinstance(saves, dict), "'saves' has a folder and parts")
        known(saves, ("folder", "test", "parts"), "saves")
        self.saves, self.parts = saves.get("folder", ""), saves.get("parts", [])
        need(self.saves == "" or isinstance(self.saves, str) and PLAIN.fullmatch(self.saves), "The save folder is one plain name in AppData\\Local. Leave it out when the game takes the folder the launcher gives it")
        need(isinstance(self.parts, list) and all(isinstance(one, str) and re.fullmatch(r"\*\.[A-Za-z0-9]+|[A-Za-z0-9][A-Za-z0-9 _.-]*", one) for one in self.parts), "Each part of the saves is a name or an ending like *.json")
        need(not self.saves or self.parts, "A game with its own save folder has to say which files in it are saves")
        # The Test version never touches the saves of the Official one. A game that takes the folder it is given gets another one, any other has to name it
        self.own_saves = saves.get("test", "")
        need(self.own_saves == "" or self.saves and isinstance(self.own_saves, str) and PLAIN.fullmatch(self.own_saves) and self.own_saves.lower() != self.saves.lower(), "'test' under 'saves' is the folder the Test version keeps its saves in. One plain name in AppData\\Local, and another one than 'folder'")
        self.words = found.get("words", '-UserDir="{saves}/"' if self.engine == "unreal" else '--saves "{saves}"')
        need(isinstance(self.words, str) and (self.saves or "{saves}" in self.words), "The start words have to hand over {saves}, or the game names its own save folder")
        quiet(self.words, "'words'")
        self.test_saves = self.own_saves or (self.saves + "-Test" if self.saves and "{saves}" in self.words else "")

        together = found.get("multiplayer", {})
        need(isinstance(together, dict), "'multiplayer' says what the game supports")
        known(together, (*MODES, "most", "reach", "letter"), "multiplayer")
        self.modes = tuple(one for one in MODES if together.get(one, False))
        need(all(type(together.get(one, False)) is bool for one in MODES), "server, host and invite are true or false")
        need(("host" in self.modes) == ("invite" in self.modes), "Hosting and joining a friend belong together: both or neither")
        self.most, self.reach, self.letter = together.get("most", 1), together.get("reach", []), together.get("letter", "")
        if self.modes:
            need(number(self.most, 2, 200), "Playing together needs a player limit of 2 or more")
            need(isinstance(self.reach, list) and self.reach and set(self.reach) <= set(REACH), f"'reach' says over which networks it was made to work: {', '.join(REACH)}")
        else:
            need(self.most == 1 and not self.reach, "A solo game has one player and no reach. Add multiplayer once the game has it")
        need(self.letter == "" or isinstance(self.letter, str) and len(self.letter) == 1 and self.letter in LETTERS, f"The letter for invite codes is one of {LETTERS}")
        need("invite" not in self.modes or self.letter, "Private games need a letter of their own for the invite codes")

        self.server = found.get("server", {})
        need(isinstance(self.server, dict) and bool(self.server) == ("server" in self.modes), "A game with a dedicated server describes it under 'server', any other leaves that out")
        if self.server:
            known(self.server, ("exe", "words", "port", "asking", "name", "test"), "server")
            need(safe(self.server.get("exe", "")), "The server's program is a path inside its own finished build")
            need(isinstance(self.server.get("words", []), list) and all(isinstance(one, str) for one in self.server.get("words", [])), "The server's start words are a list")
            quiet(" ".join(self.server.get("words", [])), "The server's 'words'")
            need(isinstance(self.server.get("name"), str) and 0 < len(self.server["name"].strip()) <= 40, "Players see the server's name on the button, so it needs one")
            need(all(number(self.server.get(one), 1024, 65535) for one in ("port", "asking")) and self.server["port"] != self.server["asking"], "The server needs two different ports between 1024 and 65535: port for playing, asking for \"are you open?\"")
            trial = self.server.get("test", {})
            need(isinstance(trial, dict), "The Test server's own ports stand under 'test'")
            known(trial, ("exe", "port", "asking"), "server test")
            need(not trial or all(number(trial.get(one), 1024, 65535) for one in ("port", "asking")) and safe(trial.get("exe", "x")), "The Test server needs two ports of its own, and its program is a path inside the Test build")
            need(not trial or len(set(self.ports)) == 4, "The Test server runs beside the Official one, so all four ports have to be different")
        self.price, self.itch = price(found.get("price", brand.price)), sold_on_itch(found.get("itch", {}))
        need(not self.itch or self.price["amount"], "A game that is sold on itch.io needs its price in 'price' too, the same one as on its page. With 0 it is free for everybody")
        self.open, self.pipe = found.get("open", ""), found.get("pipe", "")
        need(isinstance(self.open, str) and (self.open == "" or "{slot}" in self.open), "'open' is what is added to go straight into a save, with {slot} for its name")
        quiet(self.open, "'open'")
        need(isinstance(self.pipe, str) and re.fullmatch("[A-Z0-9]{0,12}", self.pipe), "'pipe' is one word in capitals, for a game that gets its key through its input")

    def server_words(self):
        """How keeper.py starts the server. {saves}, {port} and {asking} are filled in there."""
        words, own = list(self.server.get("words", [])), self.engine == "unreal"
        for sign, usual in (("{saves}", "-UserDir={saves}/" if own else "--saves={saves}"), ("{port}", "-port={port}" if own else "--port={port}"), ("{asking}", "-asking={asking}" if own else "--asking={asking}")):
            if not any(sign in one for one in words):
                words.append(usual)
        return words

    @property
    def ports(self):
        return [one[key] for one in (self.server, self.server.get("test")) if one for key in ("port", "asking")]

    @property
    def test_server(self):
        """The server for the owner's Test versions: another world with its own ports. {} without one."""
        found = self.server.get("test", {})
        return found and {"exe": found.get("exe") or (self.test_exe if self.server["exe"] == self.exe else self.server["exe"]), "port": found["port"], "asking": found["asking"]}

    def fits(self, others):
        """No two games may share an ID, a letter or a port. "others" are the entries the launcher has already."""
        for one in others:
            if one["id"] == self.id:
                need(one["exe"] == self.exe, f"The launcher already has another game with the ID {self.id}")
                need(not one.get("letter") or one["letter"] == self.letter, f"{self.id} has the letter {one.get('letter')} already. With another one its old codes stop working")
                continue
            need(not self.letter or one.get("letter") != self.letter, f"The letter {self.letter} belongs to {one['name']}. Free: {free(others)}")
            both = sorted(set(one.get("ports", [])) & set(self.ports))
            need(not both, f"Port {both and both[0]} belongs to the server of {one['name']}")

    def entry(self):
        """What the launcher's list says about this game. Builds, dates and files come with each release."""
        out = {"id": self.id, "name": self.name, "line": self.line, "accent": self.accent, "face": self.face}
        if self.about:
            out["about"] = self.about
        if self.story:
            out["story"] = self.story
        out["exe"], out["play"] = self.exe, self.words
        if "server" in self.modes:
            out["join"] = self.words + " -JoinServer -Launcher={who}"
        if "invite" in self.modes:
            out["host"], out["invite"] = self.words + " -HostPrivate", self.words + " -JoinInvite"
        for key, value in (("letter", self.letter), ("pipe", self.pipe), ("open", self.open), ("ports", self.ports)):
            if value:
                out[key] = value
        if self.saves:
            out["saves"], out["parts"] = self.saves, self.parts
        out["price"] = self.price
        if self.itch:
            out["itch"] = self.itch
        out["test"] = {"exe": self.test_exe, **({"saves": self.test_saves} if self.test_saves else {})}
        return out

    def protocol(self):
        """What the game's own build says about itself, checked against the launcher's list before packing."""
        return {"id": self.id, "protocol": 1, "multiplayer": list(self.modes)}


def free(entries):
    return "".join(one for one in LETTERS if one not in {entry.get("letter") for entry in entries})


def brand_in(folder):
    return Brand(read(Path(folder) / BRAND_FILE))


def game_in(folder, brand):
    return Game(read(Path(folder) / GAME_FILE), brand)
