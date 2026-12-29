"""Tries LauncherGate.cpp for real: compiles it into a small program that asks a small server here. Windows with g++. python gate_check.py <empty folder>"""
import hashlib
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KIT), str(KIT / "service")]
import library  # noqa: E402
import service  # noqa: E402
from definition import Brand  # noqa: E402

BUILD, NEXT = "20260101-120000-0123abc", "20260102-120000-0123abc"


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    root, game, mine = folder / "library", folder / "game", folder / "mine"
    (root / "official").mkdir(parents=True)
    (root / "official/index.json").write_text(json.dumps({"format": 1, "games": [{"id": "town", "name": "Town", "build": BUILD, "files": "x", "host": "-HostPrivate", "invite": "-JoinInvite", "join": "-JoinServer", "price": {"amount": 0, "currency": "usd"}}]}))
    (game / "Source/Town").mkdir(parents=True)
    (game / "launcher.json").write_text(json.dumps({"format": 1, "id": "town", "name": "Town", "module": "Town"}))
    app = service.Service(None, None)
    with service.local(app) as small:
        found = {"name": "River Games Launcher", "word": "River", "access": "locked", "service": f"http://127.0.0.1:{small.server_port}"}
        app.doors["/library/"] = store = library.Library(root, Brand(found), hashlib.sha256(b"owner").hexdigest())
        threading.Thread(target=small.serve_forever, daemon=True).start()
        env = {**os.environ, "LAUNCHER_NOTE": str(folder / "note"), "LAUNCHER_BUILDS": str(folder / "builds")}
        run = lambda *words: subprocess.run([sys.executable, str(KIT / "launcher.py"), *map(str, words)], cwd=game, env=env, check=True)
        (folder / "shared").mkdir()
        run("setup", "--name", found["name"], "--service", found["service"], "--access", "locked", "--folder", mine, "--builds", folder / "shared", "--no-build")
        for name in ("LauncherGate.h", "LauncherGate.cpp"):
            (game / "Source/Town" / name).write_bytes((KIT / "game" / name).read_bytes())
        (game / "Source/Town/main.cpp").write_text('#include "LauncherGate.h"\nint main() { return LauncherMayStart() ? 0 : 7; }\n')

        def built(name):
            exe = folder / f"{name}.exe"
            subprocess.run(["g++", "-std=c++17", "-Wall", "-Wno-unknown-pragmas", "main.cpp", "LauncherGate.cpp", "-static", "-lwinhttp", "-lshell32", "-o", str(exe)], cwd=game / "Source/Town", check=True)
            return exe

        def starts(exe, ticket=None, *words):
            return subprocess.run([str(exe), *words], env={**os.environ, **({"RIVER_LAUNCH": ticket} if ticket else {})}).returncode == 0

        def ticket(mode="solo"):
            with store.connect() as db:
                return store.ticket(db, "someone", "town", "official", BUILD, mode)

        assert starts(built("editor")), "without a version in it nothing is asked"
        run("gate", "official", "--build", BUILD)
        exe, one = built("right"), ticket()
        run("gate", "official", "--build", NEXT)
        other = built("other")
        assert not starts(exe) and not starts(exe, "0" * 64) and not starts(exe, "short"), "no start without a ticket from the launcher"
        assert not starts(other, one), "a ticket for one version starts no other"
        assert starts(exe, one) and not starts(exe, one), "each ticket counts once"
        for mode, word in (("host", "-HostPrivate"), ("invite", "-JoinInvite"), ("server", "-JoinServer")):
            assert not starts(exe, ticket(), word) and not starts(exe, ticket(mode)), "a ticket for one way to play opens no other"
            assert starts(exe, ticket(mode), "-Launcher=1", word), f"the way it was made for: {mode}"
        assert not starts(exe, ticket("host"), "-HostPrivate", "-JoinServer"), "two ways at once is none"
        small.shutdown()
        assert not starts(exe, ticket()), "without an answer the door stays shut"
    print("The start check: all fine")


main(Path(sys.argv[1]).resolve())
