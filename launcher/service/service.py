#!/usr/bin/env python3
"""The owner's own server for the launcher: private downloads, purchases, start tickets, and who may play. It never runs on a player's PC.

    python service.py check                     looks whether everything is set up
    python service.py serve [--port 8174]       this computer only, for building and trying out
    python service.py backup                    checked copies of who owns what and who may play

For players it runs behind HTTPS as a WSGI app that application() makes, see SERVER.md one folder up. The settings come from the environment, so
no key is ever in a file here: LIBRARY_BRAND (the folder with brand.json), LIBRARY_ROOT, LIBRARY_OWNER_HASH, and for payments LIBRARY_PAYMENTS,
LIBRARY_STRIPE_KEY and LIBRARY_STRIPE_WEBHOOK. Payments are off until somebody sets them. Only Python's own library, nothing to install.
"""
import argparse
import os
import re
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]  # definition.py lies one folder up, or beside this one on a server that only got these files

import payments  # noqa: E402
from definition import brand_in  # noqa: E402
from library import Library  # noqa: E402
from payments import Refused, require  # noqa: E402
from people import People  # noqa: E402


class Service:
    """/library/ and /api/. The proxy in front keeps both. proxy: it also says who is asking, in the last word of X-Forwarded-For."""

    def __init__(self, library, people, proxy=False):
        self.doors, self.proxy = {"/library/": library, "/api/": people}, proxy

    def __call__(self, env, start):
        path = env.get("PATH_INFO", "")
        for prefix, app in self.doors.items():
            if path.startswith(prefix):
                env = {**env, "SCRIPT_NAME": prefix[:-1], "PATH_INFO": path[len(prefix) - 1:]}
                if self.proxy:
                    env["REMOTE_ADDR"] = env.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip() or env.get("REMOTE_ADDR", "")
                return app(env, start)
        start("404 Not Found", [("Cache-Control", "no-store"), ("Content-Length", "0")])
        return []


def configured(env=os.environ):
    """Payments stay off until every setting for them is there and they fit together."""
    brand, root, owner = brand_in(env["LIBRARY_BRAND"]), Path(env["LIBRARY_ROOT"]), env["LIBRARY_OWNER_HASH"]
    require(root.is_absolute() and root.is_dir() and re.fullmatch("[0-9a-f]{64}", owner))
    mode, key, signing = env.get("LIBRARY_PAYMENTS", "off"), env.get("LIBRARY_STRIPE_KEY", ""), env.get("LIBRARY_STRIPE_WEBHOOK", "")
    require(mode in ("off", "practice", "stripe-test", "stripe-live"))
    if mode in ("off", "practice"):
        require(not key and not signing)
    else:  # a restricted key only: it can make and read checkouts and nothing else
        require(key.startswith("rk_test_" if mode == "stripe-test" else "rk_live_") and signing.startswith("whsec_"))
    if mode in ("practice", "stripe-test"):  # its own owners and its own packages. Nothing in there ever counts as real
        root = root / "practice"
        root.mkdir(mode=0o700, exist_ok=True)
    back = brand.service + "/library/thanks"
    provider = None if mode == "off" else payments.Practice(back) if mode == "practice" else payments.Stripe(key, signing, back)
    return Service(Library(root, brand, owner, provider), People(root, brand, owner), env.get("LIBRARY_BEHIND_PROXY") == "1"), mode


def application():
    """Makes the app, once, when the server starts: waitress-serve --call service:application. A setting that is wrong stops it there."""
    service, mode = configured()
    require(mode != "practice")
    return service


def backup(root):
    """Both lists, each looked at after the copy. The folder "backups" belongs on another disk as well."""
    folder, done = root / "backups", []
    folder.mkdir(mode=0o700, exist_ok=True)
    for name in ("library", "people"):
        to, part = folder / f"{name}-{time.time_ns()}.sqlite", folder / f"{name}.part"
        part.unlink(missing_ok=True)
        with closing(sqlite3.connect(root / f"{name}.sqlite", timeout=8)) as db, closing(sqlite3.connect(part)) as copy:
            db.backup(copy)
            if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise OSError("The copy isn't right")
        os.replace(part, to)
        done.append(to)
    return done


def local(app, port=0):
    """A small server for this computer only. Several players at once, no log."""
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

    class Many(ThreadingMixIn, WSGIServer):
        daemon_threads = True

    class Quiet(WSGIRequestHandler):
        def log_message(self, *_):
            pass

        def get_environ(self):
            return {name: value for name, value in super().get_environ().items() if not name.startswith("LIBRARY_")}

    return make_server("127.0.0.1", port, app, Many, Quiet)


def main():
    ways = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ways.add_argument("action", choices=("check", "serve", "backup"))
    ways.add_argument("--port", type=int, default=8174)
    asked = ways.parse_args()
    if hasattr(os, "umask"):
        os.umask(0o077)
    try:
        service, mode = configured()
        library = service.doors["/library/"]
        print(f"{library.brand.name}: {len(library.shelf('official'))} Official, {len(library.shelf('test'))} Test. Payments: {mode}")
        if asked.action == "backup":
            print("Copied and checked:", *(one.name for one in backup(library.root)))
        if asked.action == "serve":
            if mode == "stripe-live":
                raise SystemExit("Real payments need the production setup in SERVER.md, never this small server")
            with local(service, asked.port) as small:
                print(f"Open on this computer only: http://127.0.0.1:{small.server_port}  Ctrl+C ends it")
                small.serve_forever()
    except KeyboardInterrupt:
        pass
    except (Refused, KeyError, ValueError, OSError, sqlite3.Error) as problem:
        said = f" {problem}" if isinstance(problem, ValueError) else ""
        raise SystemExit("Not set up yet. Check the settings, the private folder and the list of games." + said) from None


if __name__ == "__main__":
    main()
