#!/usr/bin/env python3
"""Keeps one game's dedicated server running, day and night: python3 keeper.py

Unraid, AMP, a spare PC or a rented server: one folder and one keeper for each game, so every game has its own program, ports, settings, saves,
backups and log. On Linux it starts a Windows program through Wine. launcher.py keeper makes the folder: this file, server.json and key.txt.

It gets the version the players have, from the same list as their launchers, and starts it. When a newer one comes out it waits until
nobody plays (half an hour at most), closes the old one politely, copies the saves and starts the new one. Whatever the game writes into
its diary shows up here. Typing there: stop, update, backup, who.

With key.txt beside it, it also asks the owner's own server once a minute who may come in, and writes that down for the game in
saves/Saved/friends.txt. Without the file it doesn't ask anybody, and the game needs a code in saves/Saved/server.txt.

A Test server is a second folder with a server.json of its own that says "test". It is another world: its own saves, backups, ports, log and Wine.
It takes the Test versions from the folder the owner's PCs share, looks every 15 seconds and doesn't wait for players, and nobody but the owner's
own launcher knows its code.

Everything lies beside this file: game/ (this version), saves/, backups/. Only Python's own library, so there is nothing to install.
What the game has to do is in TOGETHER.md."""
import argparse
import hashlib
import json
import os
import queue
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

LINUX = sys.platform != "win32"
LOOK, WAIT, KEEP = 300, 1800, 14  # seconds between looks for a new version, how long it waits for players, backups kept
LIST_EACH = 60  # seconds between questions who may come in


def say(words):
    print(words, flush=True)


# ---------------------------------------------------------------------------------------------- versions

def fetch(address, first=0, count=0):
    """All of it, or count bytes from first on. A folder on this network works too."""
    if not address.startswith("https://"):
        with open(address, "rb") as file:
            file.seek(first)
            return file.read(count) if count else file.read()
    for turn in range(5):
        try:
            ask = urllib.request.Request(address, headers={"User-Agent": "game-server", **({"Range": f"bytes={first}-{first + count - 1}"} if count else {})})
            with urllib.request.urlopen(ask, timeout=60) as answer:
                if count and answer.status != 206:
                    raise OSError("the whole file came instead of a part")
                got = answer.read()
            if count and len(got) != count:
                raise OSError("a part was cut off")
            return got
        except OSError:
            if turn == 4:
                raise
            time.sleep(2 ** turn)


class Version:
    """A version's list of files, as app/Pieces.cs writes it."""
    def __init__(self, text):
        self.game, self.build, self.packs, self.pieces, self.files = "", "", [], [], []
        lines = text.splitlines()
        if not re.fullmatch(r"[a-z0-9]+ 1", lines[0]) or lines[-1] != "end":
            raise ValueError("The list of files is damaged or of a newer kind")
        for line in lines[1:-1]:
            what, rest = line.split(" ", 1)
            if what == "game":
                self.game = rest
            elif what == "build":
                self.build = rest
            elif what == "pack":
                self.packs.append(rest)
            elif what == "piece":
                digest, *numbers = rest.split(" ")
                self.pieces.append((digest, *map(int, numbers)))  # digest, size, pack, at, stored, pressed
            elif what == "file":
                size, parts, path = rest.split(" ", 2)
                if any(part in ("", ".", "..") for part in path.split("/")) or re.search(r'[\\:*?"<>|]', path):
                    raise ValueError(f"A file wants to lie outside of the game: {path}")
                self.files.append((int(size), [] if parts == "-" else [int(one) for one in parts.split(",")], path))

    def places(self):
        """Every piece: where it goes."""
        out = {}
        for _, parts, path in self.files:
            at = 0
            for one in parts:
                out.setdefault(one, []).append((path, at))
                at += self.pieces[one][1]
        return out


def bring(new, folder, old=None, old_folder=None):
    """Builds a version in a new folder. Files and pieces the old version has are taken from there, the rest is downloaded."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    same, had = {}, {}
    if old:
        same = {(size, tuple(old.pieces[one][0] for one in parts)): path for size, parts, path in old.files}
        had = {old.pieces[one][0]: (places[0], old.pieces[one][1]) for one, places in old.places().items()}
    done = set()
    for size, parts, path in new.files:
        to = folder / path
        to.parent.mkdir(parents=True, exist_ok=True)
        twin = same.get((size, tuple(new.pieces[one][0] for one in parts)))
        if twin and (old_folder / twin).is_file() and (old_folder / twin).stat().st_size == size:
            shutil.copyfile(old_folder / twin, to)  # checked with everything else below
        else:
            with open(to, "wb") as file:
                file.truncate(size)

    def put(index, block):
        for path, at in new.places_[index]:
            with open(folder / path, "r+b") as file:
                file.seek(at)
                file.write(block)
        done.add(index)

    def good(index, block):
        return hashlib.sha256(block).hexdigest() == new.pieces[index][0]

    new.places_ = new.places()
    for index, places in new.places_.items():  # what is right already, and what the old version has elsewhere
        size, digest = new.pieces[index][1], new.pieces[index][0]
        held = all(good(index, read(folder / path, at, size)) for path, at in places)
        if held:
            done.add(index)
        elif digest in had:
            (path, at), length = had[digest]
            block = read(old_folder / path, at, length)
            if good(index, block):
                put(index, block)
    left = sorted((one for one in new.places_ if one not in done), key=lambda one: new.pieces[one][2:4])
    total, came, told = sum(new.pieces[one][4] for one in left), 0, 0
    if left:
        say(f"Getting {total / 2**20:.0f} MB")
    while left:
        first = new.pieces[left[0]]
        run, end = [], first[3]
        while left and new.pieces[left[0]][2] == first[2] and new.pieces[left[0]][3] == end and end - first[3] < 32 << 20:
            run.append(left.pop(0))
            end += new.pieces[run[-1]][4]
        block = fetch(new.packs[first[2]], first[3], end - first[3])
        for index in run:
            _, size, _, at, stored, pressed = new.pieces[index]
            part = block[at - first[3]:at - first[3] + stored]
            part = zlib.decompressobj(-15).decompress(part, size + 1) if pressed else part
            if len(part) != size or not good(index, part):
                raise ValueError("A piece arrived damaged")
            put(index, part)
        came += end - first[3]
        if came * 10 // total > told:
            told = came * 10 // total
            say(f"{told * 10} %")


def read(path, at, size):
    try:
        with open(path, "rb") as file:
            file.seek(at)
            return file.read(size)
    except OSError:
        return b""


# ---------------------------------------------------------------------------------------------- who may come in

class Straight(urllib.request.HTTPRedirectHandler):
    """The key goes to one address and is never sent on to another."""
    def redirect_request(self, *_):
        return None


def written(said):
    """The answer of the owner's server as the game reads it, or an error when anything in it isn't as it should be: then the old list stays."""
    def name(words):
        return " ".join(re.sub(r"[^\w .,'()-]", " ", words if isinstance(words, str) else "").split())[:40] or "Friend"
    if not isinstance(said, dict) or not isinstance(said.get("shared"), bool) or not all(isinstance(said.get(part), list) for part in ("in", "out")):
        raise ValueError("the answer isn't a list")
    lines = []
    for part, key, long in (("in", "key", 64), ("out", "who", 32)):
        for one in said[part]:
            if not isinstance(one, dict) or not re.fullmatch(f"[0-9a-f]{{{long}}}", str(one.get(key))):
                raise ValueError("a line in it is damaged")
            lines.append(f"{part} {one[key]} {name(one.get('name'))}")
    return "\n".join(["# Who may come in. The launcher's page Manage changes it, keeper.py writes it.", f"shared = {'on' if said['shared'] else 'off'}", *sorted(lines)]) + "\n"


class List:
    """Keeps friends.txt up to date beside everything else, so that the game never waits for it."""
    def __init__(self, game, root, site, word):
        self.header = f"X-{word}-Server"
        self.address, self.key, self.file, self.said = f"{site}server?game={game}", root / "key.txt", root / "saves/Saved/friends.txt", None

    def once(self):
        """Yes when there is a list now. Trouble of any kind is told once, not every minute, and changes nothing: were this to end, the
        game would go on with an old list and nobody could be taken out any more."""
        key = ""
        try:
            try:
                key = self.key.read_text(encoding="utf-8-sig").strip()
            except FileNotFoundError:  # nobody gave this server a key: only the code in server.txt counts, as always
                if self.file.is_file():
                    self.tell("key.txt is gone, and the last list of players still counts. To end that as well, delete saves/Saved/friends.txt and restart the server")
                return False
            except UnicodeError:
                raise ValueError("key.txt is empty or damaged") from None
            if not re.fullmatch(r"[\w-]{32,200}", key):
                raise ValueError("key.txt is empty or damaged")
            ask = urllib.request.Request(self.address, headers={self.header: key, "User-Agent": "game-server"})
            with urllib.request.build_opener(Straight).open(ask, timeout=20) as answer:
                words = written(json.loads(answer.read(1 << 20)))
            old = self.file.read_text(encoding="utf-8") if self.file.is_file() else ""
            if words != old:
                self.file.parent.mkdir(parents=True, exist_ok=True)
                part = self.file.with_name("friends.part")
                part.write_text(words, encoding="utf-8", newline="\n")
                os.replace(part, self.file)
                count = len(re.findall("(?m)^in ", words))
                self.tell(f"The list of players is new: {count} with a code of their own, {len(re.findall('(?m)^out ', words))} taken out, the shared code is {'on' if 'shared = on' in words else 'off'}")
            elif self.said is not None and self.said.startswith("No list"):
                self.tell("The list of players comes again")
            return True
        except Exception as problem:
            why = "the owner's server doesn't know this key" if isinstance(problem, urllib.error.HTTPError) and problem.code == 404 else (str(problem) or type(problem).__name__).replace(key or "\0", "the key")
            self.tell(f"No list of players just now, so the last one stays: {why}")
            return False

    def tell(self, words):
        if words != self.said:
            self.said = words
            say(words)

    def forever(self):
        while True:
            self.once()
            time.sleep(LIST_EACH)


# ---------------------------------------------------------------------------------------------- the server

class Server:
    def __init__(self, game, root):
        """game: what server.json says: id, word, name, exe, words, port, asking, list, service."""
        self.id, self.game, self.root, self.index = game["id"], game, root, game["list"]
        self.test = game.get("test") is True
        self.look, self.wait, self.display = (min(15, LOOK), 0, ":98") if self.test else (LOOK, WAIT, ":97")
        self.friends = None if self.test else List(self.id, root, game["service"] + "/api/", game["word"])
        self.saves, self.words = root / "saves/Saved", queue.Queue()
        self.process = self.screen = None
        self.open, self.stopping, self.silent = False, False, 0
        self.diary, self.said = self.saves / "Logs/server.txt", 0

    # ---- versions

    def current(self):
        try:
            return Version((self.root / "game.txt").read_text(encoding="utf-8"))
        except (OSError, ValueError, IndexError):
            return None

    def newer(self):
        """The version players have, if this isn't it."""
        now = next((one for one in json.loads(fetch(self.index))["games"] if one["id"] == self.id and one.get("files")), None)
        old = self.current()
        return now if now and not (old and old.build == now["build"] and (self.root / "game" / self.game["exe"]).is_file()) else None

    def at_home(self, address):
        """{home} is the folder the owner's PCs share. The list this server reads lies in it, or one folder below."""
        if not address.startswith("{home}/"):
            if self.test:
                raise ValueError("A Test server only takes versions from the Test folder")
            return address
        near = Path(self.index).resolve().parent
        if self.test:  # only what lies in the owner's own Test folder, wherever a list may point. A server that is a program of its own has its list in server-test
            near = near.parent if near.name == "server-test" else near
            found = (near / address[7:]).resolve()
            if not re.fullmatch("(server-test/)?" + re.escape(self.id) + r"/\d{8}-\d{6}-[0-9a-f]{7,40}/(?:files\.txt|pack-\d+\.bin)", address[7:]) or near not in found.parents:
                raise ValueError("A Test server only takes versions of its game from the Test folder")
            return str(found)
        return next((str(there / address[7:]) for there in (near, near.parent) if (there / address[7:]).is_file()), str(near / address[7:]))

    def prepare(self, now):
        text = fetch(self.at_home(now["files"]))
        if hashlib.sha256(text).hexdigest() != now["sha256"]:
            raise ValueError("The list of files isn't the right one")
        new, old = Version(text.decode("utf-8")), self.current()
        if new.game != self.id or new.build != now["build"]:
            raise ValueError("The list and the version don't belong together")
        new.packs = [self.at_home(one) for one in new.packs]
        if not any(path == self.game["exe"] for _, _, path in new.files):
            raise ValueError("That version has no server in it")
        say(f"Version {now.get('number') or now['build']} is coming")
        bring(new, self.root / "next", old, self.root / "game")
        (self.root / "next.txt").write_bytes(text)
        say("It is ready")

    def swap(self):
        """The new version takes the old one's place. The saves lie elsewhere and are copied first."""
        self.backup("before-update")
        shutil.rmtree(self.root / "old", ignore_errors=True)
        if (self.root / "game").exists():
            (self.root / "game").rename(self.root / "old")
        (self.root / "next").rename(self.root / "game")
        (self.root / "next.txt").replace(self.root / "game.txt")
        shutil.rmtree(self.root / "old", ignore_errors=True)

    def backup(self, why):
        if not self.saves.is_dir():
            return
        folder = self.root / "backups"
        folder.mkdir(exist_ok=True)
        to = folder / f"{time.strftime('%Y%m%d-%H%M%S')}-{why}.tar.gz"
        with tarfile.open(str(to) + ".part", "w:gz") as pack:
            pack.add(self.saves, "Saved", filter=lambda one: None if one.name.startswith("Saved/Logs") else one)
        os.replace(str(to) + ".part", to)
        for old in sorted(folder.glob("*.tar.gz"))[:-KEEP]:
            old.unlink()
        say(f"The saves are copied to backups/{to.name}")

    # ---- the game itself

    def locked(self):
        """A door to the whole internet never opens without a code: each player's own, or one for everybody in server.txt."""
        rules = self.saves / "server.txt"
        if not rules.is_file():
            rules.parent.mkdir(parents=True, exist_ok=True)
            rules.write_text("# One code for everybody, 14 letters or more, small letters with a dash between the words. Empty: only players with a code of their own.\npassword =\n"
                             f"# Players read this name in the game.\nname = {self.game['name']}\n", encoding="utf-8")
        code = re.search(r"(?im)^[ \t]*password[ \t]*=[ \t]*(\S.*)$", rules.read_text(encoding="utf-8-sig"))
        if code:
            return len(code[1].strip()) >= 14
        return (self.root / "key.txt").is_file() and (self.saves / "friends.txt").is_file()

    def way(self):
        saves = ("Z:" if LINUX and self.game["exe"].endswith(".exe") else "") + str(self.saves.parent).replace("\\", "/")
        words = [one.replace("{saves}", saves).replace("{port}", str(self.game["port"])).replace("{asking}", str(self.game["asking"])) for one in self.game["words"]]
        return [*(["wine"] if LINUX and self.game["exe"].endswith(".exe") else []), str(self.root / "game" / self.game["exe"]), *words]

    def around(self):
        out = dict(os.environ)
        if LINUX and self.game["exe"].endswith(".exe"):
            out.update(WINEPREFIX=str(self.root / ".wine"), WINEDEBUG="-all", WINEDLLOVERRIDES="mscoree,mshtml=")
            if shutil.which("Xvfb") and not self.screen:  # nothing is drawn, but Windows programs like to have a screen
                self.screen = subprocess.Popen(["Xvfb", self.display, "-screen", "0", "800x600x24", "-nolisten", "tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                time.sleep(1)
            if self.screen:
                out["DISPLAY"] = self.display
            if not (self.root / ".wine/system.reg").is_file():
                say("Setting up Wine, once")
                subprocess.run(["wineboot", "--init"], env=out, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return out

    def start(self):
        (self.saves / "close.txt").unlink(missing_ok=True)
        self.said = self.diary.stat().st_size if self.diary.is_file() else 0
        self.open, self.silent, self.begun = False, 0, time.monotonic()
        say("Starting the game")
        if LINUX and self.players() is not None:  # AMP was stopped the hard way and the game went on without it
            say("An older one is still open and closes first")
            (self.saves / "close.txt").write_text("\n", encoding="utf-8")
            time.sleep(12)
            subprocess.run(["wineserver", "-k"], env=self.around(), check=False)
            (self.saves / "close.txt").unlink(missing_ok=True)
        self.process = subprocess.Popen(self.way(), cwd=self.root / "game", env=self.around(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **({"start_new_session": True} if LINUX else {}))

    def close(self, why="", patience=25):
        """Asks the game to save, say goodbye and end. Only when it doesn't listen is it ended for it."""
        if self.process and self.process.poll() is None:
            (self.saves / "close.txt").write_text(why + "\n", encoding="utf-8")
            until = time.monotonic() + patience
            while self.process.poll() is None and time.monotonic() < until:
                self.tell()
                time.sleep(.3)
            if self.process.poll() is None:
                say("It didn't close by itself, so it was ended")
                self.process.kill()
                self.process.wait()
                if LINUX:
                    subprocess.run(["wineserver", "-k"], env=self.around(), check=False)
        self.tell()
        self.process, self.open = None, False

    def tell(self):
        """Passes on what is new in the game's diary."""
        try:
            size = self.diary.stat().st_size
            if size < self.said:
                self.said = 0  # a new diary began
            if size > self.said:
                with open(self.diary, "rb") as file:
                    file.seek(self.said)
                    new = file.read()
                new = new[:new.rfind(b"\n") + 1]
                self.said += len(new)
                for line in new.decode("utf-8", "replace").splitlines():
                    say(line)
        except OSError:
            pass

    def players(self):
        """How many play, or None when nobody answers. The same question the players' launchers ask."""
        word = secrets.token_hex(4).upper()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
            line.settimeout(1)
            for _ in range(3):
                try:
                    line.sendto(f"{self.id} who is open?|{word}".encode(), ("127.0.0.1", self.game["asking"]))
                    part = line.recv(2048).decode("utf-8", "replace").split("|")
                    if len(part) >= 9 and part[0] == f"{self.id} open" and part[1] == word:
                        return int(part[6])
                except (OSError, ValueError):
                    pass
        return None

    # ---- day and night

    def listen(self):
        for line in sys.stdin:
            self.words.put(line.strip().lower())

    def stop(self, *_):
        self.stopping = True

    def run(self):
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        threading.Thread(target=self.listen, daemon=True).start()
        if self.friends:
            threading.Thread(target=self.friends.forever, daemon=True).start()
        looked = asked = saved = -1e9
        ready, falls = None, []
        while not self.stopping:
            clock = time.monotonic()
            while not self.words.empty():
                word = self.words.get()
                if word in ("stop", "quit", "exit"):
                    self.stopping = True
                elif word == "update":
                    looked = -1e9
                elif word == "backup":
                    self.backup("asked")
                elif word == "who":
                    count = self.players()
                    say("Nobody answers" if count is None else f"{count} playing")
                elif word:
                    say("Words it knows: stop, update, backup, who")
            if self.stopping:
                break
            if ready is None and clock - looked > self.look:
                looked = clock
                try:
                    now = self.newer()
                    if now:
                        self.prepare(now)
                        ready = clock = time.monotonic()
                except (OSError, ValueError, KeyError) as problem:
                    say(f"No new version now: {problem}")
            if ready is not None and (not self.process or self.wait == 0 or self.players() == 0 or clock - ready > self.wait):
                self.close("update")
                self.swap()
                ready = None
            if self.process and self.process.poll() is not None:
                self.tell()
                say(f"The game ended by itself, code {self.process.returncode}")
                self.process = None
                falls = [one for one in falls if clock - one < 900] + [clock]
                if len(falls) >= 4:
                    say("It fell four times in a quarter of an hour. Something is wrong, so it stays closed")
                    return 1
                time.sleep(5)
            if not self.process and (self.root / "game" / self.game["exe"]).is_file():
                if self.friends and (self.root / "key.txt").is_file():
                    self.friends.once()  # the first list, before the first player
                if not self.locked():
                    say(f"It needs codes first: key.txt beside keeper.py, or at least 14 letters after 'password =' in {self.saves / 'server.txt'}")
                    return 1
                self.start()
                saved = clock
            elif not self.process and looked == clock:
                say("There is no version for players yet. Looking again in five minutes")
            self.tell()
            if self.process and clock - asked > (5 if not self.open else 60):
                asked = clock
                count = self.players()
                if count is not None:
                    self.silent = 0
                    if not self.open:
                        self.open = True
                        say("The server is open")
                elif self.open or clock - self.begun > 600:
                    self.silent += 1
                    if self.silent >= 5:
                        say("The game hasn't answered for a while, so it starts again")
                        self.close()
            if self.process and clock - saved > 86400:
                saved = clock
                self.backup("daily")
            time.sleep(.5)
        say("Closing")
        self.close()
        if self.screen:
            self.screen.terminate()
        say("Closed")
        return 0


if __name__ == "__main__":
    ways = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ways.add_argument("--folder", type=Path, default=Path(__file__).resolve().parent, help="where server.json lies. Normally beside this file")
    folder = ways.parse_args().folder.resolve()
    sys.exit(Server(json.loads((folder / "server.json").read_text(encoding="utf-8")), folder).run())
