"""Playing together, the same in every game: invite codes, how a server stands, and the door that lets people in.

This is the reference. templates/LauncherLink.h says the same in C++ for the game, and examples.json holds both to it.
"""
import hashlib
import hmac
import re
import secrets
import time
from pathlib import Path

from definition import LETTERS, need

# ---------------------------------------------------------------------------------------------- the invite code
# 21 symbols: version, game, 18 for the address, the port and a secret (88 bits), and one that notices typing mistakes.

VERSION, BYTES, MIDDLE, ALL = "A", 11, 18, 21
MISTAKE = "Something is wrong or missing in that code. Copy it again from your friend."
UNKNOWN = "That code is for a game this launcher doesn't know yet."
NEWER = "That code comes from a newer version. Yours has to be updated first."


def tidy(typed):
    """Small letters, spaces and dashes don't matter."""
    return re.sub(r"[\s\-\u2011\u2013\u2014]", "", (typed or "").upper())


def groups(plain):
    return "-".join(plain[at:at + 3] for at in range(0, len(plain), 3))


def check(digits):
    return sum((at % 30 + 1) * one for at, one in enumerate(digits)) % 31


def write_invite(letter, address, port, secret=None):
    """address like 203.0.113.7, or 0.0.0.0 when the host can only be found at home."""
    secret = secrets.token_bytes(5) if secret is None else secret
    parts = [int(one) for one in address.split(".")]
    need(letter in LETTERS and len(parts) == 4 and all(0 <= one < 256 for one in parts) and 0 < port < 65536 and len(secret) == 5, "An invite needs a letter, an address, a port and five random bytes")
    value, middle = int.from_bytes(bytes(parts) + port.to_bytes(2, "big") + secret, "big"), []
    for _ in range(MIDDLE):
        value, rest = divmod(value, 31)
        middle.append(rest)
    digits = [LETTERS.index(VERSION), LETTERS.index(letter), *reversed(middle)]
    return groups("".join(LETTERS[one] for one in [*digits, check(digits)]))


def read_invite(typed, letters):
    """{'game', 'address', 'port', 'secret', 'wrong'}. 'wrong' is empty when the code is good, or else what to tell the player."""
    out, plain = {"game": "", "address": "", "port": 0, "secret": b"", "wrong": MISTAKE}, tidy(typed)
    if len(plain) < 3 or any(one not in LETTERS for one in plain):
        return out
    digits = [LETTERS.index(one) for one in plain]
    if check(digits[:-1]) != digits[-1]:
        return out
    if plain[1] not in letters:  # these three keep their places in every version, so an old game can say what is wrong
        return {**out, "wrong": UNKNOWN}
    out["game"] = letters[plain[1]]
    if plain[0] != VERSION:
        return {**out, "wrong": NEWER}
    value = 0
    for one in digits[2:2 + MIDDLE]:
        value = value * 31 + one
    if len(plain) != ALL or value >> 88:
        return out
    held = value.to_bytes(BYTES, "big")
    port = int.from_bytes(held[4:6], "big")
    return out if not port else {**out, "address": ".".join(map(str, held[:4])), "port": port, "secret": held[6:], "wrong": ""}


# ---- from the launcher into the game. Other programs can read how a program was started, so the code goes in a file the game deletes at once

FRESH = 120  # seconds


def hand(folder, game, code):
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / f"{game}-invite.txt").write_text(f"code = {groups(tidy(code))}\n", encoding="utf-8")


def take(folder, game, now=None):
    """The code, once. An old one is thrown away and not used."""
    file = Path(folder) / f"{game}-invite.txt"
    try:
        age, words = (time.time() if now is None else now) - file.stat().st_mtime, file.read_text(encoding="utf-8-sig")
    except OSError:
        return ""
    finally:
        file.unlink(missing_ok=True) if file.parent.is_dir() else None
    found = re.search(r"(?m)^\s*code\s*=\s*(\S.*?)\s*$", words)
    return tidy(found[1]) if found and -5 <= age <= FRESH else ""


# ---------------------------------------------------------------------------------------------- how a server stands

GREEN, AMBER, GREY, RED = "#7FD88F", "#E9B65C", "#8A7FA6", "#EE8E82"


def stands(there, mine, refused=False, internet=True, asked=True, silent=None, had=""):
    """(word, color, may press Join, the sentence). there: what hear() gave, or None. mine: the build this player has.
    silent: seconds since it was last open. had: its build back then."""
    older = lambda build: bool(build and mine and build < mine)
    if refused:
        return "Not let in", RED, False, "You aren't on the list for this game just now. Ask whoever invited you."
    if not there and not internet:
        return "No internet", GREY, False, "Check your internet connection."
    if not there and not asked:
        return "Looking", GREY, True, "One moment."
    if there:
        if older(there["build"]):
            return "Updating", AMBER, False, "It is getting the new version. That takes a few minutes."
        if there["build"] and mine and there["build"] != mine:
            return "Different version", AMBER, False, "It has a newer version than your game. Start the game from the launcher to get it."
        if there["most"] and there["players"] >= there["most"]:
            return f"Full, {there['players']} playing", AMBER, False, "Everybody who fits is there already. Somebody has to leave first."
        return ("Open, nobody there yet" if not there["players"] else f"Open, {there['players']} playing"), GREEN, True, ""
    if silent is not None and silent < 900 and older(had):
        return "Updating", AMBER, False, "It is getting the new version. That takes a few minutes."
    if silent is not None and silent < 240:
        return "Starting", AMBER, False, "It was open a moment ago and is starting again. That takes a minute or two."
    return "Closed", GREY, False, "Nobody answers there. The server may be off just now."


def call(game, word):
    return f"{game} who is open?|{word}"


def answer(game, asked, build, players, most, port, name, note="", locked=True):
    """The server's reply to call(), or None when that wasn't one. It says nothing private: no names of players, no addresses."""
    head, _, word = asked.partition("|")
    if head != f"{game} who is open?" or not re.fullmatch("[0-9A-F]{8}", word):
        return None
    clean = lambda words: re.sub(r"[|\r\n]", " ", str(words))[:60]
    return "|".join([f"{game} open", word, game, str(port), build, "1" if locked else "0", str(players), clean(note), clean(name), str(most)])


def hear(game, said, word):
    part = said.split("|")
    if len(part) < 9 or part[0] != f"{game} open" or part[1] != word or not part[6].isdigit():
        return None
    return {"build": part[4], "players": int(part[6]), "name": part[8], "most": int(part[9]) if len(part) > 9 and part[9].isdigit() else 0}


# ---------------------------------------------------------------------------------------------- the door

def key_of(game, code):
    """What a server keeps of a code. The code itself can't be read out of it."""
    return hashlib.sha256(f"{game}:{code}".encode()).digest()


def proof(key, game, build, challenge):
    """Shows that somebody has the code without sending it. Right for one challenge only."""
    return hmac.new(key, f"{game}|{build}|{challenge}".encode(), "sha256").hexdigest()


class Door:
    """Who comes in, on the host's or the server's side. The game asks it before a player gets a body in the world.

    keys: {key: name}. A private game has one key, its invite code. A dedicated server has one for each player on its list.
    Nothing a player says about themselves counts: who somebody is comes from their key, or from the seat this door gave them.
    """
    TRIES, PAUSE, LIFE, GRACE = 5, 60, 30, 120  # wrong ones before an address is told to wait, for how long, a challenge's life, how long a seat is kept when the line broke

    def __init__(self, game, build, most, keys, shared=False, clock=time.monotonic):
        self.game, self.build, self.most, self.keys, self.shared, self.clock = game, build, most, dict(keys), shared, clock
        self.asked, self.wrong, self.seats, self.open = {}, {}, {}, True

    def challenge(self, address):
        now = self.clock()
        self.asked = {one: (who, until) for one, (who, until) in self.asked.items() if until > now}
        if len(self.asked) >= 1000 or sum(1 for who, _ in self.asked.values() if who == address) >= 20:
            return ""  # a flood. The players who are in don't notice it
        made = secrets.token_hex(16)
        self.asked[made] = (address, now + self.LIFE)
        return made

    def playing(self):
        return sum(1 for one in self.seats.values() if one["here"])

    def taken(self):
        """Also the seats of those whose line just broke."""
        now = self.clock()
        return sum(1 for one in self.seats.values() if one["here"] or one["until"] > now)

    def knock(self, address, challenge, said, build, seat="", seat_proof=""):
        """{'word': 'in', 'seat', 'secret', 'player', 'instead'} or {'word': why not}. 'instead' is True when the same player's
        old connection has to be dropped first."""
        now = self.clock()
        if not self.open:
            return {"word": "Closed"}
        self.wrong = {who: one for who, one in self.wrong.items() if one[1] > now}
        known = self.asked.pop(challenge, None)  # each one counts once, so an answer somebody overheard is worth nothing
        key = None
        if known and known[0] == address and known[1] > now:
            for one in self.keys:
                if hmac.compare_digest(proof(one, self.game, build, challenge), str(said)):
                    key = one
        if key is None:
            tries = self.wrong.get(address, (0, 0))[0] + 1
            self.wrong[address] = (tries, now + self.PAUSE)
            return {"word": "Wait" if tries > self.TRIES else "Not let in"}  # a right one is never refused: friends in one home share an address
        if build != self.build:
            return {"word": "Different version"}
        mine = None
        if self.shared:  # everybody has the same code, so only the seat says who comes back
            held = self.seats.get(seat)
            if held and hmac.compare_digest(hmac.new(held["secret"].encode(), challenge.encode(), "sha256").hexdigest(), str(seat_proof)):
                mine = seat
        else:
            mine = next((name for name, one in self.seats.items() if one["key"] == key), None)
        free = self.taken() < self.most or mine and (self.seats[mine]["here"] or self.seats[mine]["until"] > now)
        if not free:
            return {"word": "Full"}
        instead = bool(mine and self.seats[mine]["here"])
        if not mine:
            mine = secrets.token_hex(8)
            player = "guest-" + mine if self.shared else hashlib.sha256(b"player" + key).hexdigest()[:16]  # the same on every visit, so their things are found again
            self.seats[mine] = {"key": key, "secret": secrets.token_hex(32), "player": player}
        held = self.seats[mine]
        held.update(here=True, until=0)
        return {"word": "in", "seat": mine, "secret": held["secret"], "player": held["player"], "instead": instead}

    def left(self, seat, meant=False):
        """meant: they chose Leave, so nobody waits for them."""
        if seat in self.seats:
            self.seats[seat].update(here=False, until=0 if meant else self.clock() + self.GRACE)

    def allow(self, keys):
        """A new list. Gives back the seats that have to be sent off now."""
        self.keys = dict(keys)
        return self.out([name for name, one in self.seats.items() if one["key"] not in self.keys])

    def new_code(self, key):
        """A private game's old invite ends at once. Whoever is in stays in."""
        self.keys = {key: ""}
        for one in self.seats.values():
            one["key"] = key

    def send_off(self, seat):
        """Taken out by the host. With a shared code the host makes a new code as well, or they could come straight back."""
        return self.out([seat] if seat in self.seats else [])

    def out(self, names):
        return [name for name in names if self.seats.pop(name)["here"]]

    def close(self):
        """The host leaves. Gives back everybody who has to be told."""
        self.open, self.asked = False, {}
        return self.out(list(self.seats))
