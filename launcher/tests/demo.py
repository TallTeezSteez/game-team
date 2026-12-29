"""A brand-new made-up game goes the whole way: registered, packed, installed, updated, bought, started, taken away again.

    python demo.py <folder that doesn't exist yet> [--build]

Nothing leaves this PC, nothing costs anything and your own launcher isn't touched: it makes a launcher of its own in that folder.
--build (Windows) also builds that launcher, and packs with the real packer. About ten seconds without, half a minute with it.

What is real here: every command of launcher.py, the owner's server with its lists, keys, purchases and tickets, a real connection to it, the way a
version is cut into pieces and put together again. What is pretended: the game is thirty lines of Python, the money is practice money, and this
script presses Install and Play. The real buttons are pressed by Look.cs and Checks.cs.
"""
import hashlib
import json
import os
import shlex
import struct
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import zlib
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KIT), str(KIT / "service"), str(KIT / "game")]
import keeper  # noqa: E402
import library  # noqa: E402
import payments  # noqa: E402
import people  # noqa: E402
import service  # noqa: E402
from definition import brand_in  # noqa: E402

BUILDS = [f"2026010{day}-120000-0123abc" for day in range(1, 6)]
ANSWERS = {"name": "Maple Hill", "line": "One hill, forty trees and a sugar house.", "about": "You tap trees, boil syrup and keep the fire going until spring.",
           "play": "friends", "most": "4", "reach": "home tailscale", "price": "5"}
GAME = '''# A pretend game. It asks the owner's server whether it may start, then opens its save, then plays one day
import json, os, sys, urllib.request
from pathlib import Path
START, TICKET, HEADERS, VERSION = {start!r}, {ticket!r}, {headers!r}, {version!r}
if START:
    ticket = os.environ.pop(TICKET, "")
    way = {{"-HostPrivate": "host", "-JoinInvite": "invite"}}
    mode = next((way[one] for one in sys.argv if one in way), "solo")
    try: right = urllib.request.urlopen(urllib.request.Request(START, b"", dict(zip(HEADERS, (ticket, mode)))), timeout=9).status == 204
    except OSError: right = False
    if not right: sys.exit("Please start the game from the launcher.")
save = Path(sys.argv[sys.argv.index("--saves") + 1]) / "Saved/SaveGames/farm.json"
save.parent.mkdir(parents=True, exist_ok=True)
day = json.loads(save.read_text())["day"] + 1 if save.exists() else 1
save.write_text(json.dumps({{"format": 1, "day": day}}))
print(f"{{VERSION}}, day {{day}}")
'''
PACKER = '''import hashlib, json, sys
from pathlib import Path
stage, game, build, base, out = sys.argv[1:6]
SIZE, packs, pieces, known = 1 << 16, [f"{base}/pack-1.bin"], [], {}
if len(sys.argv) > 6:  # what the version before has is taken from there
    lines = [one.split(" ") for one in Path(sys.argv[6]).read_text().splitlines()]
    old = [one[1] for one in lines if one[0] == "pack"]
    for one in lines:
        if one[0] == "piece": known[one[1]] = (int(one[2]), old[int(one[3])], *map(int, one[4:]))
Path(out).mkdir()
at, where, files = 0, {}, []
with open(Path(out) / "pack-1.bin", "wb") as pack:
    for one in sorted(Path(stage).rglob("*")):
        if not one.is_file(): continue
        data, parts = one.read_bytes(), []
        for part in (data[first:first + SIZE] for first in range(0, len(data), SIZE)):
            mark = hashlib.sha256(part).hexdigest()
            if mark not in where:
                where[mark] = len(pieces)
                if mark in known:
                    size, there, *rest = known[mark]
                    if there not in packs: packs.append(there)
                    pieces.append((mark, size, packs.index(there), *rest))
                else:
                    pack.write(part); pieces.append((mark, len(part), 0, at, len(part), 0)); at += len(part)
            parts.append(str(where[mark]))
        files.append((len(data), ",".join(parts) or "-", one.relative_to(stage).as_posix()))
row = lambda name, some: "".join(" ".join(map(str, (name, *one))) + "\\n" for one in some)
text = f"maple 1\\ngame {game}\\nbuild {build}\\n" + row("pack", [(one,) for one in packs]) + row("piece", pieces) + row("file", files) + "end\\n"
(Path(out) / "files.txt").write_bytes(text.encode())
print(json.dumps({"sha256": hashlib.sha256(text.encode()).hexdigest(), "size": sum(one[0] for one in files), "download": sum(one[4] for one in pieces), "fresh": at}))
'''


def png(size=128):
    """A small round logo, so that there is one."""
    rows = b"".join(b"\0" + b"".join(bytes((217, 120, 60, 255 if (x - size / 2) ** 2 + (y - size / 2) ** 2 < size * size / 4 else 0)) for x in range(size)) for y in range(size))
    part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")


class Player:
    """What a player's launcher does: asks for the list, brings a version over, keeps the saves apart from it, gets a ticket and starts the game."""

    def __init__(self, folder, brand, name, port=0, home=None):
        self.folder, self.brand, self.device, self.site, self.home, self.came = folder, brand, hashlib.sha256(name.encode()).hexdigest(), f"http://127.0.0.1:{port}/library/", home, 0

    def ask(self, action, **more):
        body = json.dumps({"action": action, "game": "maple-hill", **more}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.site + "access", body, {"Authorization": "Bearer " + self.device}), timeout=9) as answer:
            return json.loads(answer.read())

    def fetch(self, address, first=0, count=0):
        if self.home:
            data = (self.home / address[len("{home}/"):]).read_bytes()
            data = data[first:first + count] if count else data
        else:
            assert address.startswith("private/")
            ask = urllib.request.Request(self.site + "files/" + address[len("private/"):], headers={"Authorization": "Bearer " + self.device, **({"Range": f"bytes={first}-{first + count - 1}"} if count else {})})
            with urllib.request.urlopen(ask, timeout=20) as answer:
                data = answer.read()
        self.came += len(data)
        return data

    def install(self, entry):
        """The same way as the launcher and the servers' keeper: only the missing pieces, checked one by one, in a folder beside the old version."""
        text = self.fetch(entry["files"])
        assert hashlib.sha256(text).hexdigest() == entry["sha256"], "that isn't the promised version"
        now, next_, kept = self.folder / "game", self.folder / "next", self.folder / "files.txt"
        old = keeper.Version(kept.read_text()) if kept.is_file() else None
        keeper.fetch, keeper.say, self.came = self.fetch, lambda _: None, 0
        keeper.bring(keeper.Version(text.decode()), next_, old, now)
        if now.exists():
            now.rename(self.folder / f"before-{old.build}")
        next_.rename(now)
        kept.write_bytes(text)
        self.entry = entry
        return self.came

    def play(self, *words, ticket=None):
        play = shlex.split(self.entry["play"].replace("{saves}", (self.folder / "saves").as_posix()))
        env = {**os.environ, **({self.brand.ticket: ticket} if ticket else {})}
        done = subprocess.run([sys.executable, str(self.folder / "game" / self.entry["exe"]), *play, *words], capture_output=True, text=True, env=env)
        return done.stdout.strip() if not done.returncode else "refused: " + done.stderr.strip()

    def refused(self, work):
        try:
            work()
        except urllib.error.HTTPError as answer:
            return answer.code == 403
        return False


def main(folder, build):
    folder.mkdir(parents=True)
    game, mine, shared, step = folder / "Maple Hill", folder / "mine", folder / "shared", iter(range(1, 99))
    game.mkdir()
    shared.mkdir()
    (folder / "packer.py").write_text(PACKER, encoding="utf-8")
    env = {**os.environ, "LAUNCHER_NOTE": str(folder / "note"), "LAUNCHER_BUILDS": str(folder / "builds"), "LIBRARY_ROOT": str(folder / "library"), "PYTHONIOENCODING": "utf-8"}
    say = lambda words: print(words, flush=True)
    title = lambda words: say(f"\n{next(step)}. {words}")

    def run(*words, cwd=game, wrong=False):
        words = list(map(str, words))
        say("   > launcher.py " + " ".join(f'"{one}"' if " " in one else one for one in words).replace(str(folder), "."))
        pack = "" if build else f"launcher.Mine.packer = lambda self: [sys.executable, {str(folder / 'packer.py')!r}];"
        done = subprocess.run([sys.executable, "-c", f"import launcher, sys; {pack} sys.argv[1:] = {words!r}; launcher.main()"], cwd=cwd, env={**env, "PYTHONPATH": str(KIT)}, capture_output=True, text=True, encoding="utf-8")
        assert bool(done.returncode) == wrong, done.stdout + done.stderr
        for line in (done.stderr if wrong else done.stdout).strip().splitlines():
            say("     " + line.replace(str(folder), "."))
        return done.stdout

    def made(at, version, gate=None):
        """The finished build of a version. A big part of it stays the same from version to version, as in a real game."""
        out = folder / "finished" / BUILDS[at]
        out.mkdir(parents=True)
        headers = [brand.header("Launch"), brand.header("Mode")]
        start = brand.service + brand.start_path("maple-hill", gate, BUILDS[at]) if gate else ""
        (out / "MapleHill.exe").write_text(GAME.format(start=start, ticket=brand.ticket, headers=headers, version=version), encoding="utf-8")
        (out / "hill.pak").write_bytes(b"".join(hashlib.sha256(b"tree %d" % one).digest() for one in range(60000)) + version.encode() * 99)
        return out

    app = service.Service(None, None)
    with service.local(lambda env_, start: doors(env_, start)) as small:
        port = small.server_port
        title("A launcher of its own, for a made-up studio. It has nothing to do with yours")
        run("setup", "--name", "Maple Games Launcher", "--access", "locked", "--service", f"http://127.0.0.1:{port}", "--folder", mine, "--builds", shared, *([] if build else ["--no-build"]), cwd=folder)
        brand, home = brand_in(mine), shared / "Maple"
        key = json.loads((home / "owner.json").read_text())["key"]
        shop = payments.Practice(brand.service + "/library/thanks")
        root = folder / "library"
        root.mkdir(exist_ok=True)
        owner = hashlib.sha256(key.encode()).hexdigest()
        app.doors.update({"/library/": library.Library(root, brand, owner, shop), "/api/": people.People(root, brand, owner)})
        outside, inside = service.players(app), service.owners(app)
        doors = lambda env_, start: (inside if brand.environ("Owner") in env_ else outside)(env_, start)
        threading.Thread(target=small.serve_forever, daemon=True).start()

        title("The new game: a few answers, and everything it needs is prepared")
        (folder / "answers.json").write_text(json.dumps(ANSWERS), encoding="utf-8")
        run("new", "--from", folder / "answers.json")
        (game / "launcher/background.jpg").write_bytes((KIT / "tests/pictures/background.jpg").read_bytes())
        (game / "launcher/logo.png").write_bytes(png())
        (game / "whats-new.txt").write_text((game / "whats-new.txt").read_text(encoding="utf-8") + f"== {BUILDS[0]}\nFirst day | Tap a tree and boil it\n== {BUILDS[1]}\n[fix] Fire | It no longer goes out in the rain\n== {BUILDS[3]}\nSled | Carry four buckets at once\n", encoding="utf-8")

        title("A Test version. It shows up in the owner's launcher and nobody else hears of it")
        run("test", made(0, "Test 1"), "--build", BUILDS[0])
        listed = lambda file: next(one for one in json.loads(file.read_text(encoding="utf-8"))["games"] if one["id"] == "maple-hill")
        entry = listed(home / "index.json")
        assert entry["picture"] and entry["logo"] and entry["about"] and not (root / "official/index.json").exists() or not json.loads((root / "official/index.json").read_text())["games"]
        tester = Player(folder / "owner-pc", brand, "owner", home=home)
        tester.folder.mkdir()
        whole = tester.install(entry)
        say(f"   Installed, {whole / 1024:.0f} KB. Played: {tester.play()}")

        title("The next Test version: only what is new comes over, and the save stays")
        run("test", made(1, "Test 2"), "--build", BUILDS[1])
        part = tester.install(listed(home / "index.json"))
        said = tester.play()
        assert said == "Test 2, day 2" and part < whole / 2, (said, part, whole)
        say(f"   Updated, {part / 1024:.0f} KB. Played: {said}")

        title("Official 1.0, on the owner's server, for sale. It gets the start check built in")
        run("official", made(2, "1.0", "official"), "--number", "1.0", "--build", BUILDS[2])
        with urllib.request.urlopen(brand.service + "/library/list.json", timeout=9) as answer:
            seen = json.loads(answer.read())["games"][0]
        assert seen["name"] == "Maple Hill" and not {"files", "sha256"} & set(seen)
        anna = Player(folder / "player-pc", brand, "anna", port)
        anna.folder.mkdir()
        held = anna.ask("catalog")
        assert not held["games"] and held["buy"] == ["maple-hill"] and anna.refused(lambda: anna.fetch(f"private/official/maple-hill/{BUILDS[2]}/files.txt"))
        say("   A player sees it and its price. The files stay shut")

        title("Bought with practice money. The server asks the payment service itself before it opens anything")
        anna.ask("buy")
        session = next(iter(shop.sessions))
        assert not anna.ask("catalog")["games"]
        say("   Checkout open, not paid: still shut")

        def paid(note):
            for _ in range(2):  # they come more than once in real life too
                urllib.request.urlopen(urllib.request.Request(brand.service + "/library/payment", note[0], {"Stripe-Signature": note[1]}), timeout=9).close()
        paid(shop.pay(session))
        entry = anna.ask("catalog")["games"][0]
        anna.install(entry)
        ticket = lambda mode="solo": anna.ask("start", track="official", mode=mode, build=anna.entry["build"])["ticket"]
        one = ticket()
        said = [anna.play(ticket=one), anna.play(ticket=one), anna.play(), anna.play("-HostPrivate", ticket=ticket())]
        assert said[0] == "1.0, day 1" and all(each.startswith("refused") for each in said[1:]), said
        say(f"   Paid and installed. Played from the launcher: {said[0]}\n   The same ticket again, the program opened by hand, a ticket for playing alone used to host: all {said[1]}")

        title("Official 1.1. The save stays, and an old version doesn't start any more")
        old = ticket()
        run("official", made(3, "1.1", "official"), "--number", "1.1", "--build", BUILDS[3])
        assert anna.play(ticket=old).startswith("refused")
        anna.install(anna.ask("catalog")["games"][0])
        said = anna.play(ticket=ticket())
        assert said == "1.1, day 2", said
        say(f"   Played: {said}. Test and Official have a save each")

        title("A key for a friend, and what the owner can take back")

        def manage(action, **more):
            ask = urllib.request.Request(brand.service + "/library/access", json.dumps({"action": action, "game": "maple-hill", **more}).encode(), {brand.header("Owner"): key})
            return json.loads(urllib.request.urlopen(ask, timeout=9).read())
        ben = Player(folder / "friend-pc", brand, "ben", port)
        ben.folder.mkdir()
        code = manage("issue", label="Ben", official=True)["code"]
        ben.ask("redeem", code=code)
        assert ben.ask("catalog")["games"] and anna.refused(lambda: anna.ask("redeem", code=code))
        manage("limit", person=next(one["person"] for one in manage("dashboard")["players"] if not one["paid"]), label="Ben", officialLimit=0, testLimit=0)
        assert not ben.ask("catalog")["games"]
        say("   The key worked once, for Ben. Blocked in Manage, and Ben's launcher is shut again")
        paid(shop.refund(session))
        assert not anna.ask("catalog")["games"] and anna.refused(ticket)
        assert (anna.folder / "saves/Saved/SaveGames/farm.json").is_file()
        say("   Money given back: Anna can't start it any more. Anna's save is still on that PC")

        if build:
            title("The players' launcher goes on the server. The owner's never does")
            run("release")
            with urllib.request.urlopen(brand.service + "/library/launcher.exe", timeout=20) as answer:
                assert answer.read(2) == b"MZ"

        title("What is left to do for this game")
        run("check")
        small.shutdown()
    say("\nThe whole way: all fine\nReal here: the commands, the server, the connection, keys, tickets, pieces, updates and saves. Pretended: the game, the money, and the finger on Install and Play.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(Path(sys.argv[1]).resolve(), "--build" in sys.argv[2:])
