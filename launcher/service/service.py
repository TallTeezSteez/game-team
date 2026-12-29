#!/usr/bin/env python3
"""The owner's own server for the launcher: private downloads, purchases, start tickets, and who may play. It never runs on a player's PC.

    python service.py check                     looks whether everything is set up
    python service.py serve [--port 8174]       this computer only, for building and trying out
    python service.py private                   the owner's own door, and one for invited friends if you want, on your private network only
    python service.py backup                    checked copies of who owns what and who may play

For players it runs behind HTTPS as a WSGI app that application() makes, see SERVER.md one folder up. That one refuses every owner's question, also with
the right key: the owner's page asks "private" instead, which nobody on the internet can reach. The settings come from the environment, so
no key is ever in a file here: LIBRARY_BRAND (the folder with brand.json), LIBRARY_ROOT, LIBRARY_OWNER_HASH, and for payments LIBRARY_PAYMENTS,
LIBRARY_STRIPE_KEY and LIBRARY_STRIPE_WEBHOOK. Payments are off until somebody sets them. LIBRARY_SALES=paused stops new purchases, and refunds, disputes
and payments that are on their way still arrive: once something was sold, use that and never LIBRARY_PAYMENTS=off. LIBRARY_ITCH_CLIENT lets players of games
that are sold on itch.io sign in there, see itch.py. "private" also reads LIBRARY_PRIVATE_BIND (this server's address
in your Tailscale or home network), LIBRARY_PRIVATE_NAME (its name there), LIBRARY_OWNER_PORT and LIBRARY_FRIENDS_PORT. Only Python's own library, nothing to install.
"""
import argparse
import hashlib
import ipaddress
import os
import re
import sqlite3
import ssl
import subprocess
import sys
import threading
import time
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]  # definition.py lies one folder up, or beside this one on a server that only got these files

import payments  # noqa: E402
from definition import brand_in  # noqa: E402
from itch import Itch  # noqa: E402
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


def refused(start):
    start("403 Forbidden", [("Cache-Control", "no-store"), ("Content-Length", "0")])
    return []


def players(service):
    """The door to the internet. It never listens to the owner's key, so a stolen one is worth nothing out there."""
    header = service.doors["/library/"].brand.environ("Owner")
    return lambda env, start: refused(start) if header in env else service(env, start)


def owners(service):
    """The owner's door, for a private network: their questions, downloads and starts, and nothing else."""
    header, doors = service.doors["/library/"].brand.environ("Owner"), ("/library/access", "/api/friends", "/api/manage")

    def run(env, start):
        path = env.get("PATH_INFO", "")
        right = env.get(header) and not env.get("HTTP_AUTHORIZATION") and (path in doors or path.startswith("/library/files/"))
        right = right or path.startswith("/library/start/") and header not in env  # their own games ask here too, with nothing but a ticket
        return service(env, start) if right else refused(start)
    return run


def configured(env=os.environ):
    """Payments stay off until every setting for them is there and they fit together."""
    brand, root, owner = brand_in(env["LIBRARY_BRAND"]), Path(env["LIBRARY_ROOT"]), env["LIBRARY_OWNER_HASH"]
    require(root.is_absolute() and root.is_dir() and re.fullmatch("[0-9a-f]{64}", owner))
    mode, key, signing = env.get("LIBRARY_PAYMENTS", "off"), env.get("LIBRARY_STRIPE_KEY", ""), env.get("LIBRARY_STRIPE_WEBHOOK", "")
    sales = env.get("LIBRARY_SALES", "on")
    require(mode in ("off", "practice", "stripe-test", "stripe-live") and sales in ("on", "paused"))
    if mode in ("off", "practice"):
        require(not key and not signing)
    else:  # a restricted key only: it can make and read checkouts and nothing else
        require(key.startswith("rk_test_" if mode == "stripe-test" else "rk_live_") and signing.startswith("whsec_"))
    if mode in ("practice", "stripe-test"):  # its own owners and its own packages. Nothing in there ever counts as real
        root = root / "practice"
        root.mkdir(mode=0o700, exist_ok=True)
    back = brand.service + "/library/thanks"
    provider = None if mode == "off" else payments.Practice(back) if mode == "practice" else payments.Stripe(key, signing, back)
    client = env.get("LIBRARY_ITCH_CLIENT", "")
    return Service(Library(root, brand, owner, provider, sales == "on", Itch(client) if client else None), People(root, brand, owner), env.get("LIBRARY_BEHIND_PROXY") == "1"), mode


def application():
    """Makes the app, once, when the server starts: waitress-serve --call service:application. A setting that is wrong stops it there."""
    service, mode = configured()
    require(mode != "practice")
    return players(service)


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


def local(app, port=0, host="127.0.0.1", tls=None):
    """A small server for this computer, or with tls for a private network. Several players at once, no log."""
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

    class Many(ThreadingMixIn, WSGIServer):
        daemon_threads = True
        slots = threading.BoundedSemaphore(12)

        def get_request(self):
            line, address = super().get_request()
            line.settimeout(30)
            return line, address

        def process_request(self, request, address):
            if not self.slots.acquire(blocking=False):
                return self.shutdown_request(request)
            try:
                super().process_request(request, address)
            except Exception:
                self.slots.release()
                raise

        def process_request_thread(self, request, address):
            try:
                if tls:
                    try:
                        request = tls.wrap_socket(request, server_side=True)
                    except (OSError, ValueError):  # not one of ours
                        return request.close()
                super().process_request_thread(request, address)
            finally:
                self.slots.release()

        def handle_error(self, request, address):
            if not isinstance(sys.exc_info()[1], OSError):  # somebody just hung up
                print("A question went wrong", flush=True)

    class Quiet(WSGIRequestHandler):
        def log_message(self, *_):
            pass

        def get_environ(self):
            return {name: value for name, value in super().get_environ().items() if not name.startswith("LIBRARY_")}

    return make_server(host, port, app, Many, Quiet)


def certificate(folder, name):
    """(what the private door shows, its fingerprint). Made here once. The owner's launcher takes this one and no other, so nobody has to vouch for it."""
    require(re.fullmatch(r"(?=.*[a-z])[a-z0-9-]+(\.[a-z0-9-]+)+", name))
    folder.mkdir(mode=0o700, exist_ok=True)
    shown, key = folder / "server.crt", folder / "server.key"
    if not shown.exists() and not key.exists():
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes", "-sha256", "-days", "1825", "-subj", "/CN=" + name[:64], "-addext", "subjectAltName=DNS:" + name,
                        "-addext", "extendedKeyUsage=serverAuth", "-keyout", str(key), "-out", str(shown)], check=True, capture_output=True, timeout=60)
    require(shown.is_file() and key.is_file() and not shown.is_symlink() and not key.is_symlink())
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(shown, key)
    return tls, hashlib.sha256(ssl.PEM_cert_to_DER_cert(shown.read_text())).hexdigest()


def private(service, env=os.environ, words=None):
    """The two private doors. Neither ever opens on an address the internet can reach."""
    host, name = ipaddress.ip_address(env["LIBRARY_PRIVATE_BIND"]), env["LIBRARY_PRIVATE_NAME"]
    require((host.is_private or host in ipaddress.ip_network("100.64.0.0/10")) and not host.is_unspecified)
    tls, shown = certificate(Path(env["LIBRARY_ROOT"]) / "private", name)
    ports = [(int(env.get("LIBRARY_OWNER_PORT") or 8443), owners(service), "owner"), *([(int(env["LIBRARY_FRIENDS_PORT"]), players(service), "friends")] if env.get("LIBRARY_FRIENDS_PORT") else [])]
    open_ = []
    try:
        for port, app, who in ports:
            open_.append(local(app, port, str(host), tls))
            threading.Thread(target=open_[-1].serve_forever, daemon=True).start()
            print(f"The {who} door is open: https://{name}:{open_[-1].server_port}/library/", flush=True)
        print(f"Its fingerprint, no secret: {shown}", flush=True)
        for line in words or sys.stdin:
            word = line.strip().lower()
            if word in ("stop", "quit", "exit"):
                return
            if word == "backup":
                print("Copied and checked:", *(one.name for one in backup(service.doors["/library/"].root)), flush=True)
            elif word:
                print("Words it knows: backup, stop", flush=True)
        threading.Event().wait()  # no keyboard, like in a container: it ends when that is stopped
    finally:
        for one in open_:
            one.shutdown()
            one.server_close()


def main():
    ways = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ways.add_argument("action", choices=("check", "serve", "private", "backup"))
    ways.add_argument("--port", type=int, default=8174)
    asked = ways.parse_args()
    if hasattr(os, "umask"):
        os.umask(0o077)
    try:
        service, mode = configured()
        library = service.doors["/library/"]
        print(f"{library.brand.name}: {len(library.shelf('official'))} Official, {len(library.shelf('test'))} Test. Payments: {mode}{'' if library.selling or not library.provider else ', and sales are paused'}")
        if not library.provider and library.sold():
            print("Careful: games were sold here, and with LIBRARY_PAYMENTS=off no refund or dispute arrives. To stop selling, put the payment settings back and set LIBRARY_SALES=paused")
        if library.itch:
            print("Sign in with itch.io: on, for " + (", ".join(library.numbers()) or "no game yet. A game needs its itch.io page in launcher.json"))
        elif library.unasked():
            print("Careful: " + ", ".join(library.unasked()) + " has a page on itch.io, but LIBRARY_ITCH_CLIENT is missing. Nobody can buy it or sign in for it until that is set")
        if library.itch and library.unasked():
            print("Careful: " + ", ".join(library.unasked()) + " has the same number on itch.io as another game, or its price is 0, so nobody is asked about it there")
        if not library.itch and library.linked():
            print("Careful: somebody plays because they own a game on itch.io, and without LIBRARY_ITCH_CLIENT nobody can ask there any more. A day later they are locked out")
        if asked.action == "backup":
            print("Copied and checked:", *(one.name for one in backup(library.root)))
        if asked.action == "private":
            private(service)
        if asked.action == "serve":
            if mode == "stripe-live":
                raise SystemExit("Real payments need the production setup in SERVER.md, never this small server")
            with local(service, asked.port) as small:
                print(f"Open on this computer only: http://127.0.0.1:{small.server_port}  Ctrl+C ends it")
                small.serve_forever()
    except KeyboardInterrupt:
        pass
    except (Refused, KeyError, ValueError, OSError, sqlite3.Error, subprocess.SubprocessError) as problem:
        said = f" {problem}" if isinstance(problem, ValueError) else ""
        raise SystemExit("Not set up yet. Check the settings, the private folder and the list of games." + said) from None


if __name__ == "__main__":
    main()
