"""Tries game/keeper.py with a pretend game, no Wine and no internet: python keeper_check.py <folder that doesn't exist yet> <Packer.exe>. About half a minute."""
import hashlib
import http.server
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXE = "RiverTown/Binaries/Win64/RiverTown-Win64-Shipping.exe"
PACKER = str(Path(sys.argv[2]).resolve())
GAME = '''import socket, sys, time
from pathlib import Path
port = int(next(one for one in sys.argv if one.startswith("-port=")).split("=")[1])
saved = Path(next(one for one in sys.argv if one.startswith("-UserDir=")).split("=", 1)[1]) / "Saved"
assert "-Server" in sys.argv and not (saved / "close.txt").exists()
(saved / "Logs").mkdir(parents=True, exist_ok=True)
def note(words):
    with open(saved / "Logs/server.txt", "a", encoding="utf-8") as file: file.write("2026-12-27 20:00:00  " + words + "\\n")
line = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); line.bind(("127.0.0.1", port)); line.settimeout(.1)
note("Open for friends at port 7777, version BUILD")
def count():
    try: return int((saved / "players").read_text())
    except (OSError, ValueError): return 0
while True:
    if (saved / "fall").exists(): (saved / "fall").unlink(); sys.exit(3)
    if (saved / "close.txt").exists():
        why = (saved / "close.txt").read_text().strip(); (saved / "close.txt").unlink(); note("Asked to close" + (", an update" if why == "update" else "")); (saved / "world.sav").write_text("BUILD"); note("Closed"); break
    try: said, there = line.recvfrom(999)
    except (TimeoutError, ConnectionError): continue
    if (saved / "deaf").exists(): continue
    line.sendto(f"river-town open|{said.decode().split('|')[1]}|a|b|BUILD|c|{count()}|d|e".encode(), there)
'''
WRAP = '''import json, os, sys
sys.path.insert(0, sys.argv[1])
import keeper
from pathlib import Path
keeper.LOOK, keeper.WAIT, keeper.LIST_EACH = 2, 6, .5
way = keeper.Server.way
keeper.Server.way = lambda self: [sys.executable, *[one.replace("Z:/", "/") for one in way(self) if one != "wine"]]
keeper.Server.around = lambda self: dict(os.environ)
root = Path(sys.argv[2])
sys.exit(keeper.Server(json.loads((root / "server.json").read_text(encoding="utf-8")), root).run())
'''


class Try:
    def __init__(self, folder, port, site="http://127.0.0.1:9", test=False):
        self.folder, self.port, self.log, self.run, self.site = folder, port, folder / "said.txt", None, site
        (folder / "root").mkdir(parents=True)
        (folder / "wrap.py").write_text(WRAP, encoding="utf-8")
        (folder / "root/server.json").write_text(json.dumps({"id": "river-town", "word": "River", "name": "Long Pond", "exe": EXE, "port": port, "asking": port, "list": str(folder / "index.json"), "service": site, **({"test": True} if test else {}),
                                                             "words": ["-Server", "-port={port}", "-UserDir={saves}/"]}), encoding="utf-8")
        self.saved, self.before = folder / "root/saves/Saved", None
        self.noise = random.Random(port).randbytes(9 << 20)

    def bring(self, build, sha=None):
        stage, out = self.folder / f"stage-{build}", self.folder / "river-town" / build
        out.parent.mkdir(exist_ok=True)
        base = f"{{home}}/river-town/{build}"
        (stage / EXE).parent.mkdir(parents=True)
        (stage / EXE).write_text(GAME.replace("BUILD", build), encoding="utf-8")
        (stage / "data.pak").write_bytes(self.noise[:4 << 20] + build.encode() * 999 + self.noise[4 << 20:])
        (stage / "same file.txt").write_bytes(b"the same in every version " * 9999)
        (stage / "empty").write_bytes(b"")
        before = [str(self.before)] if self.before else []
        done = subprocess.run([*([] if os.name == "nt" else ["mono"]), PACKER, str(stage), "river-town", build, base, str(out), *before], capture_output=True, text=True)
        assert not done.returncode, done.stderr
        self.before = out / "files.txt"
        self.offer(build, base + "/files.txt", sha or json.loads(done.stdout)["sha256"])
        return stage

    def offer(self, build, files, sha):
        (self.folder / "index.json").write_text(json.dumps({"games": [{"id": "river-town", "build": build, "number": "", "files": files, "sha256": sha}]}), encoding="utf-8")

    def start(self):
        self.out = open(self.log, "a", encoding="utf-8")
        self.run = subprocess.Popen([sys.executable, str(self.folder / "wrap.py"), str(ROOT / "game"), str(self.folder / "root")],
                                    stdin=subprocess.PIPE, stdout=self.out, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def say(self, words):
        self.run.stdin.write(words + "\n")
        self.run.stdin.flush()

    def end(self):
        """Also after something went wrong nothing goes on running: the pretend game closes when it finds this file."""
        if self.run and self.run.poll() is None:
            self.run.stdin.close(); self.run.kill(); self.run.wait()
            (self.saved / "close.txt").write_text("stop")

    def heard(self, words, times=1, wait=40):
        until = time.monotonic() + wait
        while time.monotonic() < until:
            if len(re.findall(re.escape(words), self.log.read_text(encoding="utf-8"))) >= times:
                return
            time.sleep(.1)
        raise AssertionError(f"never said '{words}':\n{self.log.read_text(encoding='utf-8')}")

    def quiet(self, words):
        assert words not in self.log.read_text(encoding="utf-8"), f"said '{words}' too soon"

    def same(self, stage):
        there = {one.relative_to(self.folder / "root/game").as_posix(): hashlib.sha256(one.read_bytes()).hexdigest() for one in (self.folder / "root/game").rglob("*") if one.is_file()}
        meant = {one.relative_to(stage).as_posix(): hashlib.sha256(one.read_bytes()).hexdigest() for one in stage.rglob("*") if one.is_file()}
        assert there == meant, "the version on the server isn't the one that was packed"


KEY = "a-key-only-for-this-check-0123456789"
SAM, JOE, ANN = "a" * 64, "b" * 64, "c" * 32


class Site(http.server.BaseHTTPRequestHandler):
    """The owner's own server, as far as a game's server asks it."""
    answer, asked, status, to, raw = "", [], 200, "", b""

    def do_GET(self):
        Site.asked.append((self.path, self.headers.get("X-River-Server")))
        right = self.path == "/api/server?game=river-town" and self.headers.get("X-River-Server") == KEY
        if Site.raw:  # no answer as it should be, but these bytes
            self.wfile.write(Site.raw)
            self.close_connection = True
            return
        self.send_response(Site.status if right else 404)
        if Site.to:
            self.send_header("Location", Site.to)
        self.end_headers()
        self.wfile.write(Site.answer.encode() if right else b"{}")

    def log_message(self, *_):
        pass


def friends(folder):
    """Who may come in: from the owner's server into a file the game reads, and never half of it."""
    place = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=place.serve_forever, daemon=True).start()
    one = Try(folder / "friends", 42773, f"http://127.0.0.1:{place.server_port}")
    file, key = one.saved / "friends.txt", folder / "friends/root/key.txt"
    lines = lambda: [line for line in file.read_text(encoding="utf-8").splitlines() if not line.startswith("#")]

    def until(what, why):
        end = time.monotonic() + 15
        while not what():
            assert time.monotonic() < end, f"{why}: {file.read_text(encoding='utf-8') if file.is_file() else 'no file'} {one.log.read_text(encoding='utf-8')}"
            time.sleep(.05)

    def again():
        """Two more questions were asked, so whatever the last answer does has been done."""
        there = len(Site.asked)
        until(lambda: len(Site.asked) >= there + 2, "it asks again")

    try:
        one.saved.mkdir(parents=True)
        (one.saved / "server.txt").write_text("password = maple-river-lantern-42\n", encoding="utf-8")
        one.bring("20260101-000000-aaaaaaaa")
        one.start(); one.heard("The server is open"); time.sleep(1.2)
        assert not Site.asked and not file.exists(), "without a key nobody is asked and nothing is written"
        print("without key.txt everything is as it was")
        key.write_text("another key that is long enough 0123456789\n", encoding="utf-8"); one.heard("key.txt is empty or damaged")
        key.write_text("another-key-that-is-long-enough-0123456789\n", encoding="utf-8"); one.heard("the owner's server doesn't know this key")
        assert not file.exists(), "a wrong key writes nothing"
        Site.answer = json.dumps({"shared": True, "in": [{"key": SAM, "name": "Sam"}], "out": []})
        key.write_text(KEY + "\n", encoding="utf-8")
        until(file.is_file, "the list comes"); assert lines() == ["shared = on", f"in {SAM} Sam"], lines()
        Site.answer = json.dumps({"shared": False, "in": [{"key": SAM, "name": "Sam"}, {"key": JOE, "name": "Uncle Jos\u00e9\nshared = on\n#"}], "out": [{"who": ANN, "name": ""}]})
        until(lambda: len(lines()) == 4, "it changes"); assert lines() == ["shared = off", f"in {SAM} Sam", f"in {JOE} Uncle Jos\u00e9 shared on", f"out {ANN} Friend"], lines()
        one.heard("2 with a code of their own, 1 taken out, the shared code is off")
        print("the list is written as the game reads it, and a name can't sneak a line in")
        stamp, words = file.stat().st_mtime_ns, file.read_bytes()
        again(); assert file.stat().st_mtime_ns == stamp, "nothing new, nothing written"
        for broken in ("", "<html>", "null", "[]", "{}", json.dumps({"shared": "off", "in": [], "out": []}), json.dumps({"shared": True, "in": [{"key": "zz", "name": "Eve"}], "out": []}), json.dumps({"shared": True, "in": [], "out": None}), json.dumps({"shared": True, "in": [{"key": SAM + "\n", "name": "Eve"}], "out": []})):
            Site.answer = broken; again(); assert file.read_bytes() == words, f"nonsense changes nothing: {broken}"
        Site.status = 502; again(); assert file.read_bytes() == words
        elsewhere = len(Site.asked); Site.status, Site.to = 302, "http://127.0.0.1:%d/elsewhere" % place.server_port; again()
        assert file.read_bytes() == words and not any(path == "/elsewhere" for path, _ in Site.asked[elsewhere:]), "the key isn't sent on"
        Site.status, Site.to = 200, ""
        deep = b"HTTP/1.1 200 OK\r\n\r\n" + b"[" * 200000
        for what, Site.raw in (("cut off", b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nff\r\n{\"shared\""), ("not a website", b"SSH-2.0-something\r\n"), ("nested without end", deep)):
            again(); assert file.read_bytes() == words, f"it stays, and it asks again: {what}"
        Site.raw = b""
        key.write_text(KEY + "\n", encoding="utf-16")
        there = one.log.read_text(encoding="utf-8").count("key.txt is empty or damaged"); one.heard("key.txt is empty or damaged", there + 1); time.sleep(1.2)
        assert one.log.read_text(encoding="utf-8").count("key.txt is empty or damaged") == there + 1, "said once"
        key.unlink(); one.heard("key.txt is gone, and the last list of players still counts"); assert file.read_bytes() == words
        key.write_text(KEY + "\n", encoding="utf-8"); Site.answer = json.dumps({"shared": False, "in": [], "out": [{"who": ANN, "name": "Ann"}]})
        until(lambda: lines() == ["shared = off", f"out {ANN} Ann"], "after all of that somebody can still be taken out")
        print("no kind of broken answer ends the questions")
        Site.answer = json.dumps({"shared": False, "in": [], "out": []}); until(lambda: lines() == ["shared = off"], "and then it goes on")
        place.shutdown(); place.server_close(); one.heard("No list of players just now, so the last one stays", 1); time.sleep(1.2); assert lines() == ["shared = off"]
        said = one.log.read_text(encoding="utf-8")
        assert KEY not in said and SAM not in said and said.count("No list of players") < 16, "it says it once, and never the key"
        assert not (one.saved / "friends.part").exists()
        print("without an answer, or with nonsense, the last list stays")
        one.say("who"); one.heard("0 playing"); one.say("stop"); assert one.run.wait(20) == 0
    finally:
        one.end()


def main(folder):
    folder.mkdir()
    trouble = []

    def part(work):
        try:
            work(folder)
        except BaseException as problem:
            trouble.append(problem)
    parts = [threading.Thread(target=part, args=(work,)) for work in (life, falls, friends, trial)]
    for one in parts:
        one.start()
    for one in parts:
        one.join()
    if trouble:
        raise trouble[0]
    print("The keeper: all fine")


def life(folder):
    one = Try(folder / "life", 42771)
    try:
        first = one.bring("20260101-000000-aaaaaaaa")
        one.start()
        one.heard("It needs codes first")
        assert one.run.wait(10) == 1, "it stays shut without a code"
        rules = one.saved / "server.txt"
        rules.write_text(rules.read_text(encoding="utf-8").replace("password =", "password = short"), encoding="utf-8")
        one.start(); one.heard("It needs codes first", 2); assert one.run.wait(10) == 1, "a short code isn't one"
        rules.write_text(rules.read_text(encoding="utf-8").replace("password = short", "password = maple-river-lantern-42"), encoding="utf-8")
        one.start()
        one.heard("The server is open"); one.heard("version 20260101-000000-aaaaaaaa")
        one.same(first)
        assert "maple" not in one.log.read_text(encoding="utf-8"), "the code never shows"
        print("opens with a code only")
        one.say("who"); one.heard("0 playing"); one.say("what?"); one.heard("Words it knows")
        (one.saved / "players").write_text("2")
        second = one.bring("20260102-000000-bbbbbbbb")
        one.heard("It is ready"); one.quiet("Asked to close"); time.sleep(2); one.quiet("Asked to close")
        (one.saved / "players").write_text("0")
        one.heard("Asked to close, an update"); one.heard("The server is open", 2)
        one.same(second)
        assert (one.saved / "world.sav").read_text() == "20260101-000000-aaaaaaaa" and list((folder / "life/root/backups").glob("*before-update.tar.gz"))
        said = one.log.read_text(encoding="utf-8"); got = float(re.findall(r"Getting (\d+) MB", said)[-1])
        assert got <= 6, f"an update takes {got} MB, it could keep most"
        print("waits for the players, then updates and keeps the saves")
        (one.saved / "players").write_text("1")
        third = one.bring("20260103-000000-cccccccc")
        one.heard("The server is open", 3); one.same(third)
        print("doesn't wait forever")
        (one.saved / "fall").write_text(""); one.heard("The game ended by itself, code 3"); one.heard("The server is open", 4)
        print("gets up after a fall")
        one.bring("20260104-000000-dddddddd", sha="0" * 64); one.heard("The list of files isn't the right one"); one.same(third)
        one.offer("20260105-000000-eeeeeeee", str(folder / "nowhere/files.txt"), "0" * 64); one.heard("No such file"); one.same(third)
        print("a damaged or missing version changes nothing")
        closed = one.log.read_text(encoding="utf-8").count("Asked to close")
        one.say("stop"); assert one.run.wait(20) == 0; one.heard("Asked to close", closed + 1); one.heard("\nClosed")
        assert (one.saved / "world.sav").read_text() == "20260103-000000-cccccccc"
        print("closes politely")
    finally:
        one.end()


def trial(folder):
    """A Test server beside the Official one: it doesn't wait for players, and takes nothing but the Test versions of its own game."""
    one = Try(folder / "trial", 42777, test=True)
    try:
        one.saved.mkdir(parents=True)
        (one.saved / "server.txt").write_text("password = test-only-for-this-check-1\n", encoding="utf-8")
        one.bring("20260101-000000-aaaaaaa1")
        one.start(); one.heard("The server is open")
        (one.saved / "players").write_text("2")
        second = one.bring("20260102-000000-bbbbbbb1")
        one.heard("Asked to close, an update"); one.heard("The server is open", 2); one.same(second)
        assert not (one.saved / "friends.txt").exists(), "it asks nobody who may come in"
        print("the Test server updates with people on it")
        for at, files in enumerate((str(one.folder / "river-town/20260102-000000-bbbbbbb1/files.txt"), "https://example.com/files.txt", "{home}/../trial/index.json", "{home}/bell-game/20260103-000000-ccccccc1/files.txt")):
            one.offer(f"20260103-00000{at}-ccccccc1", files, "0" * 64); one.heard("A Test server only takes versions", at + 1)
        one.same(second)
        print("and takes nothing from anywhere else")
        one.say("stop"); assert one.run.wait(20) == 0
    finally:
        one.end()


def falls(folder):
    one = Try(folder / "falls", 42775)
    try:
        one.saved.mkdir(parents=True)
        (one.saved / "server.txt").write_text("password = maple-river-lantern-42\n", encoding="utf-8")
        one.bring("20260101-000000-aaaaaaaa")
        one.start()
        for turn in range(4):
            one.heard("The server is open", 1 + turn); (one.saved / "fall").write_text(""); one.heard("The game ended by itself", 1 + turn)
        one.heard("It fell four times"); assert one.run.wait(10) == 1
        print("doesn't get up forever")
    finally:
        one.end()


main(Path(sys.argv[1]).resolve())
