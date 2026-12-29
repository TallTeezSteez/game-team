"""The library: who owns which game, private downloads, start tickets and purchases. service.py runs it on the owner's server.

Bought, free copy and Test are kept here, and none of them grants another. Who may enter a dedicated server is in people.py. A private game's
invite never comes to this server at all, it lives between the host and their friends.
"""
import hashlib
import hmac
import html
import json
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing, suppress
from pathlib import Path

import itch
import payments
from definition import CHANNELS, ID, price
from payments import Refused, require

RIGHTS = ("official", "test")
# The ways to play, as the launcher and the game's start check name them. A right is the sum of the ones it holds, and ALL also holds what the game learns later
MODES, ALL = {"solo": 1, "host": 2, "invite": 4, "server": 8}, 15
OFF = 16  # stands beside the ways to play while the owner has switched all of them off, so the ones chosen before aren't forgotten
CODE_LIFE, TICKET_LIFE = 7 * 86400, 120
ITCH_LIFE, ITCH_FRESH = 86400, 300  # itch.io may be away for a day before anybody notices, and is asked again after five minutes
FILES = re.compile(r"/files/(official|test)/([a-z0-9-]{1,40})/(\d{8}-\d{6}-[0-9a-f]{7,40})/(files\.txt|pack-[1-9]\d{0,5}\.bin)")
PUBLIC = re.compile(r"/(list\.json|thanks|launcher\.exe|launcher/\d+\.\d+(\.\d+)?\.exe|pictures/[a-z0-9-]+\.(?:jpg|png))")
KINDS = {".json": "application/json", ".jpg": "image/jpeg", ".png": "image/png", ".exe": "application/octet-stream"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS passes (id TEXT PRIMARY KEY, label TEXT NOT NULL, game TEXT NOT NULL,
  official INTEGER NOT NULL, test INTEGER NOT NULL, code TEXT UNIQUE NOT NULL, expiry INTEGER NOT NULL, device TEXT);
CREATE INDEX IF NOT EXISTS by_device ON passes(device, game);
CREATE TABLE IF NOT EXISTS tickets (token TEXT PRIMARY KEY, device TEXT NOT NULL, game TEXT NOT NULL, track TEXT NOT NULL,
  build TEXT NOT NULL, expiry INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, device TEXT NOT NULL, game TEXT NOT NULL, session TEXT UNIQUE, state TEXT NOT NULL,
  amount INTEGER NOT NULL, currency TEXT NOT NULL, practice INTEGER NOT NULL, created INTEGER NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS one_order ON orders(device, game) WHERE state IN ('creating','open','paid');
CREATE TABLE IF NOT EXISTS receipts (purchase TEXT PRIMARY KEY, charge TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS pass_modes (id TEXT PRIMARY KEY, official INTEGER NOT NULL, test INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS registered (fingerprint TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS limits (device TEXT, game TEXT, label TEXT NOT NULL, official INTEGER NOT NULL, test INTEGER NOT NULL, PRIMARY KEY (device, game));
CREATE TABLE IF NOT EXISTS ticket_modes (token TEXT PRIMARY KEY, mode TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS itch_links (account TEXT PRIMARY KEY, device TEXT NOT NULL, proof TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS itch_owned (device TEXT NOT NULL, game TEXT NOT NULL, until INTEGER NOT NULL, turn INTEGER NOT NULL, PRIMARY KEY (device, game));
CREATE TABLE IF NOT EXISTS itch_held (account TEXT NOT NULL, game TEXT NOT NULL, label TEXT NOT NULL, official INTEGER NOT NULL, PRIMARY KEY (account, game));
CREATE TABLE IF NOT EXISTS itch_turns (last INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS recovery (purchase TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL);
"""


def ways(held):
    """What a kept number allows now. None is from before there were ways to choose."""
    return ALL if held is None else 0 if held & OFF else held & ALL


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class Library:
    LIMITS = {"redeem": 10, "itch-login": 10, "restore": 10, "buy": 20, "": 600}  # questions a minute from one address
    clock = staticmethod(time.time)

    def __init__(self, root, brand, owner_hash, provider=None, selling=True, store=None):
        self.root, self.brand, self.owner_hash, self.provider = Path(root).resolve(), brand, owner_hash, provider
        self.selling = selling  # paused: nobody can buy, and payments, refunds and disputes still arrive
        self.itch = store  # itch.py, for the games that are sold there. None: nobody signs in with itch.io
        self.counted, self.lock = {}, threading.Lock()
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)

    def connect(self):
        db = sqlite3.connect(self.root / "library.sqlite", timeout=8, isolation_level=None)
        db.row_factory = sqlite3.Row
        return db

    def shelf(self, track):
        """What is out on this channel. The list lies here on the server, so its prices are the owner's and nobody else's."""
        path = self.root / track / "index.json"
        games = json.loads(path.read_text(encoding="utf-8"))["games"] if path.is_file() else []
        return {one["id"]: one for one in games if one.get("files") and one.get("build")}

    def cost(self, entry):
        return price(entry.get("price") or self.brand.price)

    @property
    def practice(self):
        """A purchase from practice never counts once real money is switched on."""
        return int(bool(self.provider and self.provider.practice))

    # ---- who may do what. A later way to pay, like a subscription, is one more line here. The launcher and the games only ever ask

    def supported(self, game, track):
        """What this version of a game can do, out of its own entry in the list. Nothing about any one game is written in here."""
        entry = self.shelf(track).get(game)
        if not entry:
            return ALL
        found = 1 + sum(MODES[one] for one in ("host", "invite") if entry.get(one))
        return found + (MODES["server"] if track == "official" and entry.get("join") else 0)

    def modes(self, db, device, game, right, limits=True):
        """In which ways this PC may play it now: what it bought or was given, less what the owner switched off for it."""
        require(right in RIGHTS)
        most = self.supported(game, right)
        if device == "owner":
            return most
        entry, found = self.shelf("official").get(game) if right == "official" else None, 0
        if entry and self.cost(entry)["amount"] == 0 or right == "official" and (self.paid(db, device, game) or self.from_itch(db, device, game)):
            found = ALL
        for (held,) in db.execute(f"SELECT m.{right} FROM passes p LEFT JOIN pass_modes m ON p.id=m.id WHERE p.device=? AND p.game=? AND p.{right}=1", (device, game)):
            found |= ways(held)
        if limits:
            limit = db.execute(f"SELECT {right} FROM limits WHERE device=? AND game=?", (device, game)).fetchone()
            found &= ways(limit[0]) if limit else ALL
        return found & most

    def paid(self, db, device, game):
        return db.execute("SELECT 1 FROM orders WHERE device=? AND game=? AND state='paid' AND practice=?", (device, game, self.practice)).fetchone() is not None

    def sold(self):
        """Is there a real purchase that may still be given back?"""
        with closing(self.connect()) as db:
            return db.execute("SELECT 1 FROM orders WHERE state IN ('creating','open','paid') AND practice=0").fetchone() is not None

    def may(self, db, device, game, right):
        return bool(self.modes(db, device, game, right))

    def blocked(self, db, device, game):
        return db.execute("SELECT 1 FROM limits WHERE device=? AND game=? AND (official=0 OR official>=?)", (device, game, OFF)).fetchone() is not None

    def for_sale(self, entry):
        """Is it sold here, through the payment provider? A game that has its page on itch.io is sold there and nowhere else,
        also while this server can't ask itch.io: whoever bought it there would pay twice."""
        return bool(self.provider and self.selling and self.cost(entry)["amount"] and not entry.get("itch") and self.whole(entry))

    def whole(self, entry):
        """Looked at again with every Buy. Nobody pays for a version that can't be downloaded whole."""
        if self.practice:
            return True  # made-up money, and mostly made-up files
        game, build = entry["id"], entry["build"]
        folder, base = self.root / "official" / game / build, f"private/official/{game}/{build}"
        try:
            data = (folder / "files.txt").read_bytes()
            lines = data.decode("utf-8").splitlines()
            packs = [line for line in lines if line.startswith("pack ")]
            sizes = [(folder / f"pack-{one}.bin").stat().st_size for one in range(1, len(packs) + 1)]
            return (FILES.fullmatch(f"/files/official/{game}/{build}/files.txt") is not None and entry["files"] == base + "/files.txt" and hashlib.sha256(data).hexdigest() == entry["sha256"]
                    and lines[:3] == [self.brand.word.lower() + " 1", "game " + game, "build " + build] and lines[-1] == "end"
                    and packs == [f"pack {base}/pack-{one}.bin" for one in range(1, len(packs) + 1)] and packs != [] and all(sizes) and sum(sizes) == entry["download"])
        except (OSError, UnicodeError, KeyError):
            return False

    def who(self, env):
        owner = env.get(self.brand.environ("Owner"), "")
        if owner:
            require(self.owner_hash and hmac.compare_digest(digest(owner), self.owner_hash))
            return "owner"
        token = env.get("HTTP_AUTHORIZATION", "")
        require(re.fullmatch("Bearer [0-9a-f]{64}", token))
        return digest(token[7:])

    # ---- the owner's page

    @staticmethod
    def label(ask):
        label = ask["label"].strip()
        require(0 < len(label) <= 60 and label.isprintable())
        return label

    def chosen(self, ask, field, game, track, before=None, drafted=False):
        """The ways to play the owner ticked. All that this version has means all, also those a later one brings, unless some were taken away before:
        what this version doesn't have can't be seen on the page, so it stays as it was. drafted: made on a PC that couldn't ask."""
        most = self.supported(game, track)
        found = ask.get(field, most)
        require(type(found) is int and 0 <= found <= ALL)
        if drafted:
            found &= most
        require(found & most == found)
        was = ALL if before in (None, 0) else before & ALL
        if not found:
            return was | OFF
        return (ALL if found == most else found) if was == ALL else found | was & ~most

    def player(self, db, shown):
        """The PC behind the number the owner sees. The real one never leaves this server."""
        rows = db.execute("SELECT device FROM passes WHERE device IS NOT NULL UNION SELECT device FROM orders WHERE state='paid' UNION SELECT device FROM limits UNION SELECT device FROM itch_links")
        found = next((device for (device,) in rows if digest(device) == shown), None)
        require(found)
        return found

    def players(self, db):
        out = []
        for device, game in db.execute("""SELECT device, game FROM passes WHERE device IS NOT NULL UNION SELECT device, game FROM orders WHERE state='paid'
                                          UNION SELECT device, game FROM limits UNION SELECT device, game FROM itch_owned WHERE until>0""").fetchall():
            limit = db.execute("SELECT * FROM limits WHERE device=? AND game=?", (device, game)).fetchone()
            pass_ = db.execute("SELECT label FROM passes WHERE device=? AND game=? ORDER BY rowid LIMIT 1", (device, game)).fetchone()
            one = {"person": digest(device), "game": game, "paid": self.paid(db, device, game), "itch": self.from_itch(db, device, game),
                   "label": limit["label"] if limit else pass_["label"] if pass_ else "Player " + digest(device)[:8]}
            for track in RIGHTS:
                most = self.supported(game, track)
                one[track + "Mask"], one[track + "Limit"] = self.modes(db, device, game, track, False), ways(limit[track]) & most if limit else most
            out.append(one)
        return out

    def manage(self, db, device, ask, game):
        require(device == "owner")
        action, now, out = ask["action"], int(self.clock()), {}
        with db:
            db.execute("BEGIN IMMEDIATE")
            if action == "limit":  # what is off here stays off, whatever that PC buys or types
                player = self.player(db, ask["person"])
                old = db.execute("SELECT official, test FROM limits WHERE device=? AND game=?", (player, game)).fetchone() or {one: None for one in RIGHTS}
                db.execute("INSERT OR REPLACE INTO limits VALUES(?,?,?,?,?)", (player, game, self.label(ask), *(self.chosen(ask, one + "Limit", game, one, old[one]) for one in RIGHTS)))
                self.forgive(db, player, game)
            elif action in ("issue", "give", "register", "change"):
                rights = [ask.get(one, False) for one in RIGHTS]
                require(all(type(one) is bool for one in rights) and (any(rights) or action == "change"))
                old = action == "change" and db.execute("SELECT official, test FROM pass_modes WHERE id=?", (ask.get("id"),)).fetchone() or {one: None for one in RIGHTS}
                modes = [self.chosen(ask if right else {one + "Mask": 0}, one + "Mask", game, one, old[one], action == "register") for one, right in zip(RIGHTS, rights)]
                require([bool(ways(one)) for one in modes] == rights)
                name, code, given = ask.get("id"), None, None
                if action == "change":
                    require(db.execute("UPDATE passes SET official=?, test=? WHERE game=? AND id=?", (*rights, game, name)).rowcount)
                else:
                    label, name = self.label(ask), secrets.token_hex(16)
                    if action == "issue":
                        out["code"] = f"{self.brand.code}-{secrets.token_hex(16)}"
                        code = digest(out["code"])
                    elif action == "give":  # straight to a PC that is known already. This one can't be typed anywhere
                        given, code = self.player(db, ask["person"]), digest(secrets.token_hex(32))
                    else:  # made while this server didn't answer. Only the code's fingerprint comes here
                        code = ask["fingerprint"]
                        require(isinstance(code, str) and re.fullmatch("[0-9a-f]{64}", code))
                        out["registered"] = True
                        if not db.execute("INSERT OR IGNORE INTO registered VALUES(?)", (code,)).rowcount:
                            return out  # asked again after an answer that got lost. One that was taken back doesn't return
                    db.execute("INSERT INTO passes VALUES(?,?,?,?,?,?,?,?)", (name, label, game, *rights, code, now + CODE_LIFE, given))
                db.execute("INSERT OR REPLACE INTO pass_modes VALUES(?,?,?)", (name, *modes))
                if action == "register":
                    return out
            elif action == "remove":
                require(db.execute("DELETE FROM passes WHERE game=? AND id=?", (game, ask["id"])).rowcount)
                db.execute("DELETE FROM pass_modes WHERE id=?", (ask["id"],))
            else:
                require(action in ("list", "dashboard"))
            out["people"] = [dict(id=one["id"], label=one["label"], game=one["game"], person=digest(one["device"]) if one["device"] else "", **{right: bool(one[right]) for right in RIGHTS},
                                  **{right + "Mask": ways(one["m" + right]) & self.supported(one["game"], right) if one[right] else 0 for right in RIGHTS},
                                  status="Active" if one["device"] else "Expired" if now >= one["expiry"] else "Waiting for code")
                             for one in db.execute("""SELECT p.*, m.official mofficial, m.test mtest FROM passes p LEFT JOIN pass_modes m ON p.id=m.id
                                                      WHERE p.game=? OR ? ORDER BY p.label""", (game, action == "dashboard")).fetchall()]
            if action == "dashboard":
                out["players"] = self.players(db)
                out["supported"] = {one: {track: self.supported(one, track) for track in RIGHTS if one in self.shelf(track)} for one in {**self.shelf("official"), **self.shelf("test")}}
        return out

    # ---- buying

    def right(self, info, order):
        """Is this checkout the one for that order, over the same money, and real or not as this server is?"""
        require(info["livemode"] is self.provider.live and info["mode"] == "payment" and info["client_reference_id"] == order["id"]
                and info["metadata"]["game"] == order["game"] and info["amount_total"] == order["amount"] and info["currency"] == order["currency"])

    def settle(self, db, order, told=None):
        """Looks at the payment itself. A browser page, a notification or a player's word never unlocks anything. told: the checkout a notification names."""
        session = order["session"] or told
        require(session and told in (None, session))
        info = self.provider.read(session)
        require(info["id"] == session)
        self.right(info, order)
        if not order["session"]:  # it was made, but the answer got lost on its way here. Written down only now that it is surely the one for this order
            db.execute("UPDATE orders SET session=?, state='open' WHERE id=? AND state='creating' AND session IS NULL", (session, order["id"]))
            if not db.execute("SELECT 1 FROM orders WHERE id=? AND session=?", (order["id"], session)).fetchone():
                require(info["status"] == "expired")  # given up here and there
                return {}
        if info["status"] == "expired":
            db.execute("UPDATE orders SET state='expired' WHERE id=? AND state='open'", (order["id"],))
            return {}
        if info["status"] == "open":
            return {"url": info["url"]}
        require(info["status"] == "complete" and info["payment_status"] == "paid")
        charge = info["payment_intent"]["latest_charge"]
        require(charge["livemode"] is self.provider.live and charge["paid"] is True and charge["captured"] is True and charge["amount_captured"] == order["amount"] and charge["amount"] == order["amount"] and charge["currency"] == order["currency"] and re.fullmatch(r"ch_[A-Za-z0-9]+", charge["id"]))
        db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?)", (order["id"], charge["id"]))
        require(db.execute("SELECT 1 FROM receipts WHERE purchase=? AND charge=?", (order["id"], charge["id"])).fetchone())
        state = "withdrawn" if charge["amount_refunded"] or charge["disputed"] else "paid"
        db.execute("UPDATE orders SET state=? WHERE id=? AND state IN ('open','paid')", (state, order["id"]))
        return {}

    def purchase(self, db, device, game, buy):
        """Asked to buy, it gives the address of a checkout at today's price, and only one is ever open. An older one with another price is closed first."""
        require(device != "owner" and self.provider)
        for _ in range(4):  # each turn settles one older checkout
            row, cost, name = self.order(db, device, game, buy)
            if not row:
                return {}
            if not cost:  # theirs already, or free by now: nobody should pay for it in a page that is still open
                with suppress(OSError, Refused):
                    if self.settle(db, row):
                        self.close(db, row)
                return {}
            if not row["session"]:
                if not buy:
                    return {}
                # The same order gives the same checkout, also when the first answer got lost on its way
                made = self.provider.create(row, name, row["amount"], row["currency"])
                self.right(made, row)
                db.execute("UPDATE orders SET session=?, state='open' WHERE id=? AND state='creating'", (made["id"], row["id"]))
                row, found = db.execute("SELECT * FROM orders WHERE id=?", (row["id"],)).fetchone(), {"url": made["url"]}
                if row["state"] != "open":  # a notification was faster
                    continue
            else:
                found = self.settle(db, row)
            if not buy:
                return {}
            if found and (row["amount"], row["currency"]) == cost:
                return found
            if found:
                self.close(db, row)
        raise OSError("The checkouts can't be settled just now")

    def order(self, db, device, game, buy):
        """(the order that isn't settled yet or None, what the game costs this player today as (amount, currency) or None when it's theirs, its name)."""
        with db:
            db.execute("BEGIN IMMEDIATE")
            entry, now = self.shelf("official").get(game), int(self.clock())
            require(entry)
            price_ = self.cost(entry)
            cost = None if self.modes(db, device, game, "official", False) else (price_["amount"], price_["currency"])
            # An answer that got lost asks for the same checkout again. After a day the provider has forgotten it, and nobody ever saw its page
            db.execute("UPDATE orders SET state='expired' WHERE device=? AND game=? AND state='creating' AND (created<? OR ?)", (device, game, now - 23 * 3600, cost is None))
            if buy and cost:
                require(self.for_sale(entry) and not self.blocked(db, device, game))
                db.execute("INSERT OR IGNORE INTO orders VALUES(?,?,?,NULL,'creating',?,?,?,?)", (secrets.token_hex(16), device, game, *cost, self.practice, now))
            return db.execute("SELECT * FROM orders WHERE device=? AND game=? AND state IN ('creating','open')", (device, game)).fetchone(), cost, entry["name"]

    def close(self, db, row):
        """An open checkout with a price from before. Paid in the meantime? Then it counts. Can't be closed? Then nobody gets its address again."""
        with suppress(OSError):
            self.provider.expire(row["session"])
        if self.settle(db, row):
            raise OSError("The old checkout is still open")

    def notified(self, db, env):
        require(self.provider)
        event = self.provider.event(env)
        about, order = event["data"]["object"], None
        if event["type"] in payments.DONE:
            order = db.execute("SELECT * FROM orders WHERE id=?", (about.get("client_reference_id"),)).fetchone()
            if order:
                require(about["id"])
                self.settle(db, order, about["id"])
            return
        elif event["type"] == "charge.refunded":
            order = db.execute("SELECT * FROM orders WHERE id=?", (about.get("metadata", {}).get("order"),)).fetchone()
        elif event["type"] == "charge.dispute.created":  # names the charge, not the checkout
            db.execute("UPDATE orders SET state='withdrawn' WHERE state='paid' AND id IN (SELECT purchase FROM receipts WHERE charge=?)", (about["charge"],))
        if order and order["session"]:
            self.settle(db, order)

    def move(self, db, device, game, ask):
        """A purchase goes to a new PC with a code that works once. Free copies, Test, the server and saves stay where they are."""
        require(device != "owner")
        with db:
            db.execute("BEGIN IMMEDIATE")
            if ask["action"] == "backup":
                row = db.execute("SELECT id FROM orders WHERE device=? AND game=? AND state='paid'", (device, game)).fetchone()
                require(row)
                code = f"{self.brand.code}-move-{secrets.token_hex(16)}"
                db.execute("INSERT OR REPLACE INTO recovery VALUES(?,?)", (row["id"], digest(code)))
                return {"code": code}
            row = db.execute("SELECT o.id FROM orders o JOIN recovery r ON o.id=r.purchase WHERE r.code=? AND o.state='paid' AND o.game=?",
                             (digest(ask["code"].strip().lower()), game)).fetchone()
            require(row and not db.execute("SELECT 1 FROM orders WHERE device=? AND game=? AND state IN ('creating','open','paid')", (device, game)).fetchone())
            db.execute("UPDATE orders SET device=? WHERE id=?", (device, row["id"]))
            db.execute("DELETE FROM recovery WHERE purchase=?", (row["id"],))
            return {}

    # ---- sold on itch.io. One itch.io account is good for one PC at a time, and only somebody who signs in can move it. A game that is open
    # already stays open there, as after every purchase that moves and every key that is taken back: a game asks once, when it starts

    def on_itch(self, entry):
        return bool(self.itch and entry.get("itch") and self.cost(entry)["amount"])

    def from_itch(self, db, device, game):
        return db.execute("SELECT 1 FROM itch_owned WHERE device=? AND game=? AND until>?", (device, game, int(self.clock()))).fetchone() is not None

    def linked(self):
        """Does anybody play because of itch.io?"""
        with closing(self.connect()) as db:
            return db.execute("SELECT 1 FROM itch_owned WHERE until>0").fetchone() is not None

    def numbers(self):
        """{game: its number on itch.io}. Two games with one number would both open for one purchase, so only the first of them counts."""
        found = {}
        for one in self.shelf("official").values():
            if self.on_itch(one) and one["itch"]["id"] not in found.values():
                found[one["id"]] = one["itch"]["id"]
        return found

    def unasked(self):
        """Games with a page on itch.io that this server doesn't ask about: LIBRARY_ITCH_CLIENT is missing, or another game has the same number."""
        return [one["id"] for one in self.shelf("official").values() if one.get("itch") and one["id"] not in self.numbers()]

    def held_back(self, limits):
        """Did the owner switch something off that shows, in a game from itch.io? Then a new sign-in must not be the way around it."""
        return any(ways(one["official"]) & self.supported(one["game"], "official") != self.supported(one["game"], "official") for one in limits if one["game"] in self.numbers())

    def chained(self, db, device):
        """What was ever switched off on this PC for games from itch.io, also what this version of a game doesn't have, so that nobody sees it now."""
        shelf = self.shelf("official")
        return [one for one in db.execute("SELECT * FROM limits WHERE device=?", (device,)).fetchall()
                if one["official"] != ALL and (one["game"] not in shelf or shelf[one["game"]].get("itch"))]

    def chains(self, db, account, link):
        """The same for an account: its PC's as long as it is signed in there. After that what was off when it signed out, and nothing that the
        owner switches off later on that PC, because that is meant for somebody else."""
        return self.chained(db, link["device"]) if link["proof"] else db.execute("SELECT * FROM itch_held WHERE account=?", (account,)).fetchall()

    def forgive(self, db, device, game):
        """What the owner switches on again on a PC counts for those who signed out there too."""
        now = ways(db.execute("SELECT official FROM limits WHERE device=? AND game=?", (device, game)).fetchone()[0])
        for one in db.execute("SELECT h.* FROM itch_held h JOIN itch_links l ON h.account=l.account WHERE l.device=? AND l.proof='' AND h.game=?", (device, game)).fetchall():
            if now | ways(one["official"]) != ways(one["official"]):
                db.execute("UPDATE itch_held SET official=? WHERE account=? AND game=?", (now | ways(one["official"]), one["account"], game))

    def carry(self, db, limits, device):
        """An account that moves takes along what was switched off for it."""
        for one in limits:
            mine = db.execute("SELECT * FROM limits WHERE device=? AND game=?", (device, one["game"])).fetchone()
            here = mine["official"] if mine else ALL
            db.execute("INSERT OR REPLACE INTO limits VALUES(?,?,?,?,?)", (device, one["game"], mine["label"] if mine else one["label"], one["official"] & here & ALL | (one["official"] | here) & OFF, mine["test"] if mine else ALL))

    def turn(self, db):
        """A number for each time itch.io is asked, so that an answer that was long on its way never undoes a newer one."""
        with db:
            db.execute("BEGIN IMMEDIATE")
            last = (db.execute("SELECT max(last) FROM itch_turns").fetchone()[0] or 0) + 1
            db.execute("DELETE FROM itch_turns")
            db.execute("INSERT INTO itch_turns VALUES(?)", (last,))
        return last

    def owned(self, db, device, found, turn):
        """What itch.io said just now. A no counts at once. Where it said nothing, the last yes runs out by itself."""
        for game, right in found.items():
            if not db.execute("SELECT 1 FROM itch_owned WHERE device=? AND game=? AND turn>?", (device, game, turn)).fetchone():
                db.execute("INSERT OR REPLACE INTO itch_owned VALUES(?,?,?,?)", (device, game, int(self.clock()) + ITCH_LIFE if right else 0, turn))

    def sign_in(self, db, device, ask):
        require(self.itch and device != "owner" and self.numbers())
        try:
            account, token = self.itch.login(ask["code"], ask["verifier"], ask["port"])
        except itch.Rejected:
            return {"status": "denied"}
        except itch.Unavailable:
            return {"status": "unavailable"}
        turn = self.turn(db)
        found, status = self.itch.look(token, self.numbers())
        with db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT device, proof FROM itch_links WHERE account=?", (account,)).fetchone()
            if old and old["proof"]:  # a no counts at once, wherever this account is signed in
                self.owned(db, old["device"], {game: right for game, right in found.items() if not right}, turn)
            if not any(found.values()):
                return {"status": "missing" if status == "linked" else status}
            moves = bool(old and old["device"] != device)
            limits = self.chains(db, account, old) if moves else []
            if self.held_back(limits):
                return {"status": "limited"}
            if moves and old["proof"] and ask.get("move") is not True:
                return {"status": "move"}
            others = [proof for (proof,) in db.execute("SELECT proof FROM itch_links WHERE device=? AND account<>?", (device, account))]
            if any(others) or others and (moves or not old) and self.held_back(self.chained(db, device)):
                return {"status": "different" if any(others) else "limited"}
            self.carry(db, limits, device)
            db.execute("DELETE FROM itch_held WHERE account=?", (account,))
            if moves and old["proof"]:  # with what itch.io said before, for the games it says nothing about just now
                db.execute("UPDATE OR REPLACE itch_owned SET device=? WHERE device=?", (device, old["device"]))
            db.execute("INSERT OR REPLACE INTO itch_links VALUES(?,?,?)", (account, device, digest(token)))
            self.owned(db, device, found, turn)
        return {"status": "linked", "token": token}

    def sign_out(self, db, device):
        require(device != "owner")
        with db:
            db.execute("BEGIN IMMEDIATE")
            limits, mine = self.chained(db, device), db.execute("SELECT account FROM itch_links WHERE device=? AND proof<>''", (device,)).fetchone()
            if limits and mine:  # the account isn't forgotten, so what is off for it stays off wherever it signs in next
                db.executemany("INSERT OR REPLACE INTO itch_held VALUES(?,?,?,?)", [(mine["account"], one["game"], one["label"], one["official"]) for one in limits])
                db.execute("UPDATE itch_links SET proof='' WHERE account=?", (mine["account"],))
            elif mine:
                db.execute("DELETE FROM itch_links WHERE account=?", (mine["account"],))
            db.execute("DELETE FROM itch_owned WHERE device=?", (device,))
        return {"status": ""}

    def still(self, db, device, token):
        """Asks itch.io again, with the sign-in this PC kept. That can never undo a move or a sign-out."""
        if not self.itch or device == "owner" or not token:
            return ""
        require(isinstance(token, str) and itch.TOKEN.fullmatch(token))
        mine = lambda: db.execute("SELECT 1 FROM itch_links WHERE device=? AND proof=?", (device, digest(token))).fetchone()
        if not mine():
            return "denied"
        fresh = {game for (game,) in db.execute("SELECT game FROM itch_owned WHERE device=? AND until>?", (device, int(self.clock()) + ITCH_LIFE - ITCH_FRESH))}
        asked = {game: number for game, number in self.numbers().items() if game not in fresh}
        if not asked:
            return "linked"
        turn = self.turn(db)
        found, status = self.itch.look(token, asked)
        with db:
            db.execute("BEGIN IMMEDIATE")
            if not mine():
                return "denied"
            self.owned(db, device, found, turn)
        return status

    # ---- starting a game

    def ticket(self, db, device, game, track, build, mode="solo"):
        now, made = int(self.clock()), secrets.token_hex(32)
        db.execute("DELETE FROM tickets WHERE expiry<=?", (now,))
        db.execute("DELETE FROM ticket_modes WHERE token NOT IN (SELECT token FROM tickets)")
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?)", (digest(made), device, game, track, build, now + TICKET_LIFE))
            db.execute("INSERT INTO ticket_modes VALUES(?,?)", (digest(made), mode))
        return made

    def consume(self, db, env):
        """The game itself asks this, once, before it opens anything."""
        shown = env.get(self.brand.environ("Launch"), "")
        require(re.fullmatch("[0-9a-f]{64}", shown))
        with db:
            db.execute("BEGIN IMMEDIATE")
            one = db.execute("SELECT * FROM tickets WHERE token=?", (digest(shown),)).fetchone()
            require(one and one["expiry"] > self.clock() and env["PATH_INFO"] == f"/start/{one['game']}/{one['track']}/{one['build']}")
            held = db.execute("SELECT mode FROM ticket_modes WHERE token=?", (one["token"],)).fetchone()
            mode, told, mask = held[0] if held else "solo", env.get(self.brand.environ("Mode"), ""), self.modes(db, one["device"], one["game"], one["track"])
            # What the game is about to do has to be what the ticket is for. A build from before this says nothing: only solo, and only with every right
            require(told == mode if told else mode == "solo" and mask == self.supported(one["game"], one["track"]))
            require(mask & MODES[mode])
            require(self.shelf(one["track"]).get(one["game"], {}).get("build") == one["build"])
            db.execute("DELETE FROM tickets WHERE token=?", (one["token"],))
            db.execute("DELETE FROM ticket_modes WHERE token=?", (one["token"],))

    # ---- what the launcher asks

    def reply(self, db, device, ask):
        action = ask["action"]
        if action == "redeem":
            code = ask["code"].strip().lower()
            require(device != "owner" and re.fullmatch(self.brand.code + "-[0-9a-f]{32}", code))
            with db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT * FROM passes WHERE code=?", (digest(code),)).fetchone()
                require(row and (row["device"] == device or row["device"] is None and row["expiry"] > self.clock()))  # the first PC that types it keeps it
                db.execute("UPDATE passes SET device=? WHERE id=?", (device, row["id"]))
            return {"game": row["game"], "official": bool(row["official"]), "test": bool(row["test"])}
        if action == "itch-login":
            return {"itch": self.sign_in(db, device, ask)}
        if action == "itch-logout":
            return {"itch": self.sign_out(db, device)}
        if action == "catalog":
            out, status = {}, self.still(db, device, ask.get("itchToken"))
            for name, track in (("games", "official"), ("tests", "test")):
                held = [(one, self.modes(db, device, one["id"], track)) for one in self.shelf(track).values()]
                out[name] = [{**one, "accessMask": mask} for one, mask in held if mask]
            paid = [row[0] for row in db.execute("SELECT game FROM orders WHERE state='paid' AND device=? AND practice=?", (device, self.practice))]
            shelf = self.shelf("official")
            prices = {one["id"]: self.cost(one) for one in shelf.values()}
            pages = {} if device == "owner" else {game: shelf[game]["itch"]["page"] for game in self.numbers() if self.whole(shelf[game])}
            if pages:
                out["itch"] = {"client": self.itch.client, "status": status, "pages": pages,
                               "buy": [game for game in pages if self.selling and not self.modes(db, device, game, "official", False) and not self.blocked(db, device, game)]}
            return {"format": 1, **out, "paid": paid, "prices": prices, "sandbox": bool(self.practice),
                    "buy": [] if device == "owner" else [game for game, one in shelf.items() if not self.modes(db, device, game, "official", False)
                                                        and not self.blocked(db, device, game) and self.for_sale(one)]}
        game = ask["game"]
        require(isinstance(game, str) and ID.fullmatch(game))
        if action in ("backup", "restore"):
            return self.move(db, device, game, ask)
        if action in ("play", "start"):
            track = ask["track"]
            require(track in CHANNELS and self.may(db, device, game, track))
            entry = self.shelf(track).get(game)
            require(entry and entry["build"] == ask["build"])
            if action == "play":
                return {"play": True}
            mode = ask.get("mode", "solo")
            require(mode in MODES and self.modes(db, device, game, track) & MODES[mode])
            return {"ticket": self.ticket(db, device, game, track, entry["build"], mode)}
        if action in ("buy", "check"):
            found = self.purchase(db, device, game, action == "buy")
            return found if action == "buy" else {**found, "play": self.may(db, device, game, "official")}
        return self.manage(db, device, ask, game)

    def public(self, path, start):
        """What anybody may see: which games there are, their pictures and the launcher. Never where a game's files lie."""
        headers = [("X-Content-Type-Options", "nosniff")]
        if path == "/thanks":
            data = f"<!doctype html><meta charset=utf-8><title>{html.escape(self.brand.name)}</title><p>Go back to {html.escape(self.brand.name)}. If you paid, your game is there in a moment.".encode()
            start("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(data))), *headers])
            return [data]
        if path == "/list.json":
            file = self.root / "official" / "index.json"
            found = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {"format": 1, "games": []}
            found["games"] = [{key: value for key, value in one.items() if key not in ("files", "sha256")} for one in found["games"]]
            data = json.dumps(found, ensure_ascii=False).encode()
            start("200 OK", [("Content-Type", KINDS[".json"]), ("Cache-Control", "no-cache"), ("Content-Length", str(len(data))), *headers])
            return [data]
        file = self.root / path[1:]
        require(file.is_file() and file.resolve() == file)
        size = file.stat().st_size
        start("200 OK", [("Content-Type", KINDS[file.suffix]), ("Cache-Control", "no-cache" if path == "/launcher.exe" else "public, max-age=31536000, immutable"), ("Content-Length", str(size)), *headers])
        return self.blocks(file, 0, size)

    def download(self, db, device, env, start):
        found = FILES.fullmatch(env["PATH_INFO"])
        require(found)
        track, game, build, name = found.groups()
        require(self.may(db, device, game, track) and self.shelf(track).get(game, {}).get("build") == build)
        file = self.root / track / game / build / name
        require(file.is_file() and file.resolve() == file)
        size, span = file.stat().st_size, env.get("HTTP_RANGE", "")
        headers = [("Cache-Control", "private, no-store"), ("Content-Type", "application/octet-stream"), ("Accept-Ranges", "bytes")]
        first, last, status = 0, size - 1, "200 OK"
        if span or name != "files.txt":  # packs only come in parts, so a broken download can go on
            wanted = re.fullmatch(r"bytes=(\d{1,16})-(\d{1,16})", span)
            require(wanted)
            first, last, status = int(wanted[1]), int(wanted[2]), "206 Partial Content"
            require(first <= last < size)
            headers.append(("Content-Range", f"bytes {first}-{last}/{size}"))
        start(status, headers + [("Content-Length", str(last - first + 1))])
        return self.blocks(file, first, last - first + 1)

    @staticmethod
    def blocks(file, at, left):
        with file.open("rb") as stream:
            stream.seek(at)
            while left:
                part = stream.read(min(left, 256 * 1024))
                if not part:
                    return
                left -= len(part)
                yield part

    def calm(self, address, action):
        """Guessing a code or flooding the payment provider ends here."""
        minute, name = int(self.clock() // 60), action if action in self.LIMITS else ""
        with self.lock:
            self.counted = {one: count for one, count in self.counted.items() if one[0] == minute}
            seen = self.counted[(minute, address, name)] = self.counted.get((minute, address, name), 0) + 1
        return seen <= self.LIMITS[name]

    def __call__(self, env, start):
        status, reply = "200 OK", {}
        try:
            path, method = env.get("PATH_INFO", ""), env["REQUEST_METHOD"]
            with closing(self.connect()) as db:
                if method == "POST" and (path == "/payment" or path.startswith("/start/")):
                    self.notified(db, env) if path == "/payment" else self.consume(db, env)
                    start("204 No Content", [("Cache-Control", "no-store")])
                    return []
                if method == "GET" and PUBLIC.fullmatch(path):
                    return self.public(path, start)
                device = self.who(env)
                if method == "GET":
                    return self.download(db, device, env, start)
                require(method == "POST" and path == "/access")
                length = int(env["CONTENT_LENGTH"])
                require(0 < length <= 4096)
                ask = json.loads(env["wsgi.input"].read(length))
                require(isinstance(ask, dict) and isinstance(ask.get("action"), str))
                if self.calm(env.get("REMOTE_ADDR", ""), ask["action"]):
                    reply = self.reply(db, device, ask)
                else:
                    status = "429 Too Many Requests"
        except (Refused, ValueError, KeyError, TypeError, AttributeError):
            status, reply = "403 Forbidden", {}  # the same answer for every "no", so nobody learns anything from it
        except (sqlite3.Error, OSError):
            status, reply = "503 Service Unavailable", {}
        body = json.dumps(reply).encode()
        start(status, [("Content-Type", "application/json"), ("Cache-Control", "private, no-store"), ("Content-Length", str(len(body)))])
        return [body]
