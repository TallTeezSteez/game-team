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

import payments
from definition import CHANNELS, ID, price
from payments import Refused, require

RIGHTS = ("official", "test")
CODE_LIFE, TICKET_LIFE = 7 * 86400, 120
FILES = re.compile(r"/files/(official|test)/([a-z0-9-]{1,40})/(\d{8}-\d{6}-[0-9a-f]{7,40})/(files\.txt|pack-[1-9]\d{0,5}\.bin)")
PUBLIC = re.compile(r"/(list\.json|thanks|launcher\.exe|launcher/\d+\.\d+(\.\d+)?\.exe|pictures/[a-z0-9-]+\.jpg)")
KINDS = {".json": "application/json", ".jpg": "image/jpeg", ".exe": "application/octet-stream"}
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
CREATE TABLE IF NOT EXISTS recovery (purchase TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL);
"""


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class Library:
    LIMITS = {"redeem": 10, "restore": 10, "buy": 20, "": 600}  # questions a minute from one address
    clock = staticmethod(time.time)

    def __init__(self, root, brand, owner_hash, provider=None):
        self.root, self.brand, self.owner_hash, self.provider = Path(root).resolve(), brand, owner_hash, provider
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

    def may(self, db, device, game, right):
        require(right in RIGHTS)
        if device == "owner":
            return True
        if right == "official":
            entry = self.shelf("official").get(game)
            if entry and self.cost(entry)["amount"] == 0:
                return True
            if db.execute("SELECT 1 FROM orders WHERE device=? AND game=? AND state='paid' AND practice=?", (device, game, self.practice)).fetchone():
                return True
        return db.execute(f"SELECT 1 FROM passes WHERE device=? AND game=? AND {right}=1", (device, game)).fetchone() is not None

    def who(self, env):
        owner = env.get(self.brand.environ("Owner"), "")
        if owner:
            require(self.owner_hash and hmac.compare_digest(digest(owner), self.owner_hash))
            return "owner"
        token = env.get("HTTP_AUTHORIZATION", "")
        require(re.fullmatch("Bearer [0-9a-f]{64}", token))
        return digest(token[7:])

    # ---- the owner's page

    def manage(self, db, device, ask, game):
        require(device == "owner")
        action, now, out = ask["action"], int(self.clock()), {}
        if action in ("issue", "change"):
            rights = [ask.get(one, False) for one in RIGHTS]
            require(all(type(one) is bool for one in rights))
            if action == "issue":
                label = ask["label"].strip()
                require(any(rights) and 0 < len(label) <= 60 and label.isprintable())
                out["code"] = f"{self.brand.code}-{secrets.token_hex(16)}"
                db.execute("INSERT INTO passes VALUES(?,?,?,?,?,?,?,NULL)", (secrets.token_hex(16), label, game, *rights, digest(out["code"]), now + CODE_LIFE))
            else:
                require(db.execute("UPDATE passes SET official=?, test=? WHERE game=? AND id=?", (*rights, game, ask["id"])).rowcount)
        elif action == "remove":
            require(db.execute("DELETE FROM passes WHERE game=? AND id=?", (game, ask["id"])).rowcount)
        else:
            require(action == "list")
        out["people"] = [dict(id=one["id"], label=one["label"], **{right: bool(one[right]) for right in RIGHTS},
                              status="Active" if one["device"] else "Expired" if now >= one["expiry"] else "Waiting for code")
                         for one in db.execute("SELECT * FROM passes WHERE game=? ORDER BY label", (game,))]
        return out

    # ---- buying

    def settle(self, db, order):
        """Looks at the payment itself. A browser page, a notification or a player's word never unlocks anything."""
        info = self.provider.read(order["session"])
        require(info["id"] == order["session"] and info["client_reference_id"] == order["id"] and info["metadata"]["game"] == order["game"]
                and info["mode"] == "payment" and info["amount_total"] == order["amount"] and info["currency"] == order["currency"])
        if info["status"] == "expired":
            db.execute("UPDATE orders SET state='expired' WHERE id=? AND state='open'", (order["id"],))
            return {}
        if info["status"] == "open":
            return {"url": info["url"]}
        require(info["status"] == "complete" and info["payment_status"] == "paid")
        charge = info["payment_intent"]["latest_charge"]
        require(charge["paid"] and charge["amount"] == order["amount"] and charge["currency"] == order["currency"] and re.fullmatch(r"ch_[A-Za-z0-9]+", charge["id"]))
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
                db.execute("UPDATE orders SET session=?, state='open' WHERE id=? AND state='creating'", (made["id"], row["id"]))
                row, found = db.execute("SELECT * FROM orders WHERE id=?", (row["id"],)).fetchone(), {"url": made["url"]}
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
            cost = None if self.may(db, device, game, "official") else (price_["amount"], price_["currency"])
            # An answer that got lost asks for the same checkout again. After a day the provider has forgotten it, and nobody ever saw its page
            db.execute("UPDATE orders SET state='expired' WHERE device=? AND game=? AND state='creating' AND (created<? OR ?)", (device, game, now - 23 * 3600, cost is None))
            if buy and cost:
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
            if order and not order["session"]:
                raise OSError("The checkout isn't written down yet. They send it again")
            require(not order or order["session"] == about["id"])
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

    # ---- starting a game

    def ticket(self, db, device, game, track, build):
        now, made = int(self.clock()), secrets.token_hex(32)
        db.execute("DELETE FROM tickets WHERE expiry<=?", (now,))
        db.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?)", (digest(made), device, game, track, build, now + TICKET_LIFE))
        return made

    def consume(self, db, env):
        """The game itself asks this, once, before it opens anything."""
        shown = env.get(self.brand.environ("Launch"), "")
        require(re.fullmatch("[0-9a-f]{64}", shown))
        with db:
            db.execute("BEGIN IMMEDIATE")
            one = db.execute("SELECT * FROM tickets WHERE token=?", (digest(shown),)).fetchone()
            require(one and one["expiry"] > self.clock() and env["PATH_INFO"] == f"/start/{one['game']}/{one['track']}/{one['build']}")
            require(self.may(db, one["device"], one["game"], one["track"]))
            require(self.shelf(one["track"]).get(one["game"], {}).get("build") == one["build"])
            db.execute("DELETE FROM tickets WHERE token=?", (one["token"],))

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
            return {"game": row["game"]}
        if action == "catalog":
            out = {}
            for name, track in (("games", "official"), ("tests", "test")):
                out[name] = [one for one in self.shelf(track).values() if self.may(db, device, one["id"], track)]
            paid = [row[0] for row in db.execute("SELECT game FROM orders WHERE state='paid' AND device=? AND practice=?", (device, self.practice))]
            prices = {one["id"]: self.cost(one) for one in self.shelf("official").values()}
            return {"format": 1, **out, "paid": paid, "prices": prices, "sandbox": bool(self.practice),
                    "buy": [game for game, cost in prices.items() if self.provider and device != "owner" and cost["amount"]]}
        game = ask["game"]
        require(isinstance(game, str) and ID.fullmatch(game))
        if action in ("backup", "restore"):
            return self.move(db, device, game, ask)
        if action in ("play", "start"):
            track = ask["track"]
            require(track in CHANNELS and self.may(db, device, game, track))
            entry = self.shelf(track).get(game)
            require(entry and entry["build"] == ask["build"])
            return {"play": True} if action == "play" else {"ticket": self.ticket(db, device, game, track, entry["build"])}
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
