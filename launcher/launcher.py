#!/usr/bin/env python3
"""Your own launcher, with every game you build in it.

    python launcher.py setup --name "River Games Launcher"    once: makes your launcher's folder beside this repo and builds the launcher
    python launcher.py build                                  builds it again, after a team update or a new name, colour or icon
    python launcher.py release                                puts the newest launcher where the others update themselves from

In a game's folder, or with --game <its folder>:

    python launcher.py new                                    asks a few questions about a new game and prepares everything it needs. --check only shows it
    python launcher.py check                                  what is ready in this game and what isn't
    python launcher.py add [--check]                          puts the game in the launcher, or only looks what would happen
    python launcher.py test <finished build>                  a new Test version. A game the launcher doesn't know yet is added by itself
    python launcher.py official <finished build> --number 1.0 a new Official version, only when the owner said so for this one

    python launcher.py price                                  gives a game that is out the price and the itch.io page in its launcher.json. Nothing else ever changes them

    python launcher.py look --background hills.jpg --message "Playtest on Saturday"
                                                              how the whole launcher looks, on your own PCs. With --everybody the others get it too
    python launcher.py list                                   what is out there
    python launcher.py server --name "Long Pond" --address play.example.com:7777 --asking play.example.com:7778
    python launcher.py keeper                                 the folder a dedicated server runs from, with its own key, and the owner's own code
    python launcher.py server --test ... / keeper --test      the same for a Test server: another world, its own ports, only for the owner's PCs
    python launcher.py private --address https://server.your-net.ts.net:8443/library/ --fingerprint ...
                                                              where your own server listens to you, and to nobody on the internet
    python launcher.py heard                                  who played, how long, and what they wrote
    python launcher.py gate test|official --build NAME        before the build: the start check for a locked game

A finished build is the folder with the game's program in it. A version is offered last, after all its files are in place, so nobody ever gets half
of one. Python 3.9 or newer and nothing else. Making the launcher and packing a game needs Windows.
"""
import argparse
import base64
import contextlib
import datetime
import fnmatch
import hashlib
import http.client
import importlib.util
import json
import os
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import newgame
from definition import BRAND_FILE, BUILD, GAME_FILE, KEYS, Brand, Game, Wrong, brand_in, free, look as looks, money, need, public, read, write

HERE = Path(__file__).resolve().parent


def beside(name):
    """A part of the team's own tools, loaded by its place: both folders have a launcher.py."""
    plan = importlib.util.spec_from_file_location(name, HERE.parent / "team" / f"{name}.py")
    made = importlib.util.module_from_spec(plan)
    plan.loader.exec_module(made)
    return made


holds_key = beside("keys_in").holds_key  # the same answer as for the second copy
NOTE = Path(os.environ.get("LAUNCHER_NOTE") or Path.home() / ".game-launcher")    # where the owner's launcher folder and this file are. Every game on this PC finds them through it
BUILDS = Path(os.environ.get("LAUNCHER_BUILDS") or Path.home() / ".game-builds")  # one line: the folder all of the owner's PCs can open. share_build.py uses it too
PLACES = {"picture": "launcher/background.jpg", "logo": "launcher/logo.png"}  # in the game's own folder
KEEP = 2         # so many versions in the owner's folder can still be downloaded
NOTES = 40       # so many versions under "What's new"
HEAD = re.compile(r"== (\S+)(?: (\d{1,3}(?:\.\d{1,3}){1,2}))?")
LIVE = ("build", "number", "date", "files", "sha256", "size", "download", "notes", "has", "server", "servers")  # what changes from version to version
SKIP = re.compile(r"(^|/)Manifest_[^/]*$|\.pdb$|\.log$|^[^/]+/Saved/|^(whats-new|checked)\.txt$")
# What has no place in a download. By its name:
PRIVATE = re.compile(r"(?i)(^|/)(\.env([._-][^/]*)?|\.(npmrc|yarnrc|pypirc|netrc|pgpass|git-credentials|htpasswd)|id_(rsa|dsa|ecdsa|ed25519)[^/]*|owner\.(json|part)|key\.txt|(library|people)\.sqlite)$"
                     r"|(^|/)\.(git|ssh|aws|azure|gnupg|kube|docker|team)/|\.(key|p8|p12|pfx|ppk|jks|keystore|kdbx)$"
                     r"|(secret|credential|passwd|password|api.?key|private.?key|service.?account)[^/]*\.(json|txt|ini|cfg|conf|toml|ya?ml|xml|csv|config|properties|pem|md)$")
MARKS = ("k_live_", "k_test_", "whsec_", "ghp_", "gho_", "ghs_", "ghu_", "ghr_", "github_pat_", "glpat-", "AKIA", "AIza", "xoxb-", "xoxp-", "sk-ant-", "sk-proj-", "api/webhooks/", "PRIVATE KEY-----")
LOOK_IN = 64 << 20  # a program is read whole, anything else up to here. Bigger files are the game's packed pictures and sounds, nobody looks into those
COLOURS = ("#D9A441", "#6FB7A8", "#A77BE0", "#E07A5F", "#6C9BD9", "#8DB85A", "#D97BA6", "#C9B27C")


def say(words):
    print(words, flush=True)


# ---------------------------------------------------------------------------------------------- the owner's own things

class Mine:
    """The owner's launcher folder on this PC: brand.json, an icon if they have one, and Saved with what was built. The list of games and their
    pictures lie in the folder all of the owner's PCs share, so it doesn't matter which PC sends a version."""

    def __init__(self):
        found = read(NOTE) if NOTE.is_file() else {}
        self.folder = Path(found["folder"]) if found.get("folder") else None
        if not self.folder or not (self.folder / BRAND_FILE).is_file():
            raise SystemExit(f'There is no launcher on this PC yet. Make one: python "{HERE / "launcher.py"}" setup --name "River Games Launcher"')
        self.brand, self.saved = brand_in(self.folder), self.folder / "Saved"

    @property
    def shared(self):
        return home_folder(self.brand)

    def games(self):
        file = self.shared / "games.json"
        return read(file)["games"] if file.is_file() else []

    def keep(self, games):
        self.shared.mkdir(parents=True, exist_ok=True)
        write(self.shared / "games.part", {"format": 1, "games": games})
        os.replace(self.shared / "games.part", self.shared / "games.json")

    @contextlib.contextmanager
    def alone(self):
        """One PC at a time changes a list, or two that finish together would forget each other's game."""
        lock, begun = self.shared / "busy", time.monotonic()
        self.shared.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
                break
            except (FileExistsError, PermissionError):  # Windows says the second while the other one is just deleting it
                try:
                    if time.time() - lock.stat().st_mtime > 300 or time.monotonic() - begun > 300:
                        lock.unlink()  # the PC that made it was switched off
                        continue
                except OSError:
                    pass
                time.sleep(.2)
        try:
            yield
        finally:
            with contextlib.suppress(OSError):
                lock.unlink()

    def look(self):
        file = self.shared / "look.json"
        return looks(read(file) if file.is_file() else {})

    def packer(self):
        exe = self.saved / "Packer.exe"
        if not exe.is_file():
            raise SystemExit("The launcher isn't built on this PC yet: python launcher.py build")
        return [exe] if os.name == "nt" else ["mono", exe]


def home_folder(brand):
    if not BUILDS.is_file():
        raise SystemExit(f"{BUILDS} is missing. It names the folder for builds that all of your PCs can open. Run setup again with --builds <folder>")
    folder = Path(BUILDS.read_text(encoding="utf-8-sig").strip())
    if not folder.is_dir():
        raise SystemExit(f"Can't open {folder}. Is that computer on?")
    return folder / brand.word


# ---------------------------------------------------------------------------------------------- the places a version can go

class Home:
    """The folder the owner's own PCs share, on a home server or on this PC. Test versions stay there. So do Official ones as long as nobody else plays."""

    def __init__(self, mine, channel="test"):
        self.channel, self.root = channel, home_folder(mine.brand)
        self.folder, self.start = (self.root, "{home}/") if channel == "test" else (self.root / "official", "{home}/official/")
        self.name = "Test, on your own PCs" if channel == "test" else "Official, on your own PCs"

    def read(self):
        file = self.folder / "index.json"
        return read(file) if file.is_file() else {"format": 1, "games": []}

    def address(self, game, build):
        return f"{self.start}{game}/{build}"

    def picture(self, file, name):
        return self.place(file, "pictures", name)

    def place(self, file, folder, name):
        to = self.folder / folder / name
        to.parent.mkdir(parents=True, exist_ok=True)
        if not to.is_file():
            copied(file, to)
        return f"{self.start}{folder}/{name}"

    def path(self, address):
        """Where a file of any list in the shared folder lies: the Test server's list also names files from beside its own folder."""
        return self.root / address[len("{home}/"):] if address.startswith("{home}/") else self.folder / address[len(self.start):]

    def text(self, address):
        return self.path(address).read_text(encoding="utf-8")

    def wanted(self, game):
        """Every file of this game that a list here offers now, whichever folder it lies in."""
        found = set()
        for file in (self.root / one / "index.json" for one in (".", "official", "server", "server-test")):
            for entry in read(file)["games"] if file.is_file() else []:
                for one in (entry, entry.get("servers", {})) if entry["id"] == game else ():
                    if one.get("files", "").startswith("{home}/") and self.path(one["files"]).is_file():
                        found |= {self.path(one["files"]), *(self.path(pack) for pack in packs(self.text(one["files"])) if pack.startswith("{home}/"))}
        return found

    def bring(self, made, game, build, title, notes):
        to = self.folder / game / build
        to.mkdir(parents=True, exist_ok=True)
        for file in sorted(made.iterdir()):
            copied(file, to / file.name)

    def program(self, exe, version, brand):
        return self.place(exe, "launcher", f"{version}.exe")

    def offer(self, index, title):
        self.folder.mkdir(parents=True, exist_ok=True)
        part = self.folder / "index.part"
        try:
            write(part, index)
            os.replace(part, self.folder / "index.json")
        except OSError as wrong:
            raise Wrong(f"Can't change {self.folder / 'index.json'}: {wrong.strerror}. When that works again, run the same command once more")

    def tidy(self, game, before=()):
        """Older versions go, except for what a list still offers, what it offered until now (before: somebody may be in the middle of it), and
        the packs the last versions still take pieces from. A server's build takes some from the game's, so all of the folders count."""
        versions = lambda folder: sorted((one for one in folder.iterdir() if one.is_dir() and BUILD.fullmatch(one.name)), key=lambda one: one.name) if folder.is_dir() else []
        needed = self.wanted(game) | set(before)
        for one in (one for folder in (".", "official", "server", "server-test") for one in versions(self.root / folder / game)[-KEEP:]):
            if (one / "files.txt").is_file():
                needed |= {self.path(pack) for pack in packs((one / "files.txt").read_text(encoding="utf-8")) if pack.startswith("{home}/")}
        for one in versions(self.folder / game)[:-KEEP]:
            for file in one.iterdir():
                if file not in needed:
                    try:
                        file.unlink()
                    except OSError:  # somebody is still downloading it. The next version clears it
                        pass
            if not any(one.iterdir()):
                one.rmdir()


class Servers(Home):
    """The finished builds of dedicated servers. Their list is only for what the game's own list can't say: out of a locked library, or beside
    public releases. Players never see it. Those of the Test versions lie apart."""

    def __init__(self, mine, test=False):
        super().__init__(mine)
        name = "server-test" if test else "server"
        self.folder, self.start = self.root / name, f"{{home}}/{name}/"


class Locked(Home):
    """For the owner's own server: only who bought a game or was invited gets it. service/service.py reads this folder. Each version stands alone."""

    def __init__(self, mine, channel):
        self.channel, self.root = channel, home_folder(mine.brand)
        folder = os.environ.get("LIBRARY_ROOT")
        self.library = Path(folder) if folder else self.root / "library"
        self.folder, self.start, self.site = self.library / channel, f"private/{channel}/", mine.brand.service + "/library/"
        self.name = f"{channel.capitalize()}, on your server, only for who may have it"

    def place(self, file, folder, name):
        to = self.library / folder / name
        to.parent.mkdir(parents=True, exist_ok=True)
        if not to.is_file():
            copied(file, to)
        return f"{self.site}{folder}/{name}"

    def bring(self, made, game, build, title, notes):
        if any(one["id"] == game and one.get("build") == build for one in self.read()["games"]):  # one that never came out can be sent again
            raise SystemExit("That version is there already. Give this one another build name")
        super().bring(made, game, build, title, notes)

    def tidy(self, game, before=()):
        pass  # somebody may be playing or downloading any of them


class Releases:
    """Releases on GitHub, in a place that holds finished games and nothing else. The list lies in its main branch."""
    channel, name = "official", "Official, for everybody"

    def __init__(self, mine):
        self.brand, self.repo = mine.brand, mine.brand.releases

    def gh(self, *words, ok=False, **more):
        done = subprocess.run(["gh", *map(str, words)], capture_output=True, text=True, encoding="utf-8", **more)
        if done.returncode and not ok:
            raise SystemExit("GitHub: " + done.stderr.strip())
        return done

    def read(self):
        got = self.gh("api", f"repos/{self.repo}/contents/index.json", ok=True)
        if got.returncode:
            if "404" in got.stderr:
                return {"format": 1, "games": []}
            raise SystemExit("GitHub: " + got.stderr.strip())
        return json.loads(base64.b64decode(json.loads(got.stdout)["content"]))

    def address(self, game, build):
        return f"https://github.com/{self.repo}/releases/download/{game}-{build}"

    def text(self, address):
        tag, name = address.split("/")[-2:]
        with tempfile.TemporaryDirectory() as folder:
            self.gh("release", "download", tag, "-R", self.repo, "-p", name, "-D", folder)
            return (Path(folder) / name).read_text(encoding="utf-8")

    def picture(self, file, name):
        """In the list's own repo, under a name that changes with the picture."""
        path = f"repos/{self.repo}/contents/pictures/{name}"
        if self.gh("api", path, ok=True).returncode:
            self.gh("api", "-X", "PUT", path, "--input", "-", input=json.dumps({"message": "A picture", "content": base64.b64encode(file.read_bytes()).decode()}))
        return f"https://raw.githubusercontent.com/{self.repo}/main/pictures/{name}"

    def program(self, exe, version, brand):
        name = program_name(brand)
        with tempfile.TemporaryDirectory() as folder:
            shutil.copyfile(exe, Path(folder) / name)
            self.bring(Path(folder), "launcher", version, f"{brand.name} {version}", f"Download {name} and open it.")
        self.gh("release", "edit", "launcher-" + version, "-R", self.repo, "--latest")  # so /releases/latest is always the newest launcher
        return f"https://github.com/{self.repo}/releases/download/launcher-{version}/{name}"

    def bring(self, made, game, build, title, notes):
        tag = f"{game}-{build}"
        if self.gh("release", "view", tag, "-R", self.repo, ok=True).returncode:
            self.gh("release", "create", tag, "-R", self.repo, "--draft", "--title", title, "--notes", notes or title)
        for file in sorted(made.iterdir()):
            begun = time.monotonic()
            for turn in range(4):
                if not self.gh("release", "upload", tag, file, "-R", self.repo, "--clobber", ok=True).returncode:
                    break
                time.sleep(20)
            else:
                raise SystemExit(f"{file.name} didn't arrive at GitHub. Run the same command again")
            say(f"{file.name}, {file.stat().st_size / 2**20:.0f} MB in {time.monotonic() - begun:.0f} s")
        there = {one["name"]: one["size"] for one in json.loads(self.gh("release", "view", tag, "-R", self.repo, "--json", "assets").stdout)["assets"]}
        if any(there.get(file.name) != file.stat().st_size for file in made.iterdir()):
            raise SystemExit("GitHub doesn't have all of it. Nothing was offered")
        self.gh("release", "edit", tag, "-R", self.repo, "--draft=false", "--latest=false")

    def offer(self, index, title):
        old = self.gh("api", f"repos/{self.repo}/contents/index.json", ok=True)
        words = (json.dumps(index, ensure_ascii=False, indent=1) + "\n").encode()
        body = {"message": title, "content": base64.b64encode(words).decode()}
        if not old.returncode:
            body["sha"] = json.loads(old.stdout)["sha"]
        self.gh("api", "-X", "PUT", f"repos/{self.repo}/contents/index.json", "--input", "-", input=json.dumps(body))
        self.front(index)

    def front(self, index):
        """The page people see at the download address: how to get the launcher and which games are in it. What the owner wrote around it stays."""
        old = self.gh("api", f"repos/{self.repo}/contents/README.md", ok=True)
        if old.returncode and "404" not in old.stderr:
            return say("The games are out. Only the download page at GitHub wasn't brought up to date, the next version does it")
        held = json.loads(old.stdout) if not old.returncode else {}
        text = base64.b64decode(held["content"]).decode("utf-8") if held else ""
        fresh = front_page(self.brand, self.repo, index, text)
        if fresh != text:
            body = {"message": "The download page", "content": base64.b64encode(fresh.encode()).decode(), **({"sha": held["sha"]} if held else {})}
            if self.gh("api", "-X", "PUT", f"repos/{self.repo}/contents/README.md", "--input", "-", ok=True, input=json.dumps(body)).returncode:
                say("The games are out. Only the download page at GitHub wasn't brought up to date, the next version does it")

    def tidy(self, game, before=()):
        pass  # old releases cost nothing, and newer versions take pieces from them


def front_page(brand, repo, index, text):
    """The part between the two marks is the launcher's. Everything else on the page is the owner's and stays as it is."""
    first, last = "<!-- made by launcher.py: write above or below it, not in here -->", "<!-- end of launcher.py's part -->"
    plain = lambda words: re.sub(r"\s+", " ", re.sub(r"([\\`*_\[\]<>|#])", r"\\\1", words)).strip()
    lines = [first, f"# {plain(brand.name)}", ""]
    if index.get("launcher", {}).get("version"):
        lines += [f"**[Download it for Windows](https://github.com/{repo}/releases/latest/download/{program_name(brand)})**", "",
                  "1. Open the file you downloaded. If Windows warns you, press **More info**, then **Run anyway**.", "2. Pick a game and press **Install**.", "", "New games and new versions come by themselves.", ""]
    games = [one for one in index["games"] if one.get("build")]
    if games:
        lines += ["| Game | | Version |", "|---|---|---|"] + [f"| **{plain(one['name'])}** | {plain(one.get('line', ''))} | {one.get('number', '')}, {one.get('date', '')} |" for one in games] + [""]
    made = "\n".join(lines + [last])
    if first in text and last in text.split(first, 1)[1]:
        before, rest = text.split(first, 1)
        return before + made + rest.split(last, 1)[1]
    return made + "\n" + (f"\n{text}" if text.strip() else "")


def program_name(brand):
    return re.sub(r"[^A-Za-z0-9]+", "-", brand.name) + ".exe"


def official(mine):
    return Locked(mine, "official") if mine.brand.locked else Releases(mine) if mine.brand.releases else Home(mine, "official")


def copied(file, to):
    part = to.with_name(to.name + ".part")
    shutil.copyfile(file, part)
    if part.stat().st_size != file.stat().st_size:
        raise SystemExit(f"The copy in {to.parent} is incomplete. Nothing was offered")
    os.replace(part, to)


# ---------------------------------------------------------------------------------------------- a game

def guess(folder):
    """Use only material designated for players. This file can travel with an Official release."""
    name = re.sub(r"[^a-z0-9]+", "-", folder.name.lower()).strip("-")[:40].strip("-") or "game"
    project = next(iter(sorted(folder.glob("*.uproject"))), None)
    spoken = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", project.stem) if project else re.sub(r"[-_]+", " ", folder.name).strip().title()
    made = {"format": 1, "id": name, "name": spoken[:60], "line": "", "accent": COLOURS[int(hashlib.sha256(name.encode()).hexdigest(), 16) % len(COLOURS)], "engine": "unreal" if project else "other"}
    if project:
        made["module"] = project.stem
    if (HERE.parent / "team/game_profile.py").is_file():
        details = beside("game_profile").profile(folder, public=True)
        for key in ("line", "about", "story", "picture"):
            if details[key]:
                made[key] = details[key]
    return made


def program_in(build):
    """The one program at the top of a finished build of another engine."""
    found = [one.name for one in sorted(build.glob("*.exe")) if not re.search(r"crash|uninstall|setup|redist", one.name, re.I)]
    need(len(found) == 1, f"Which program starts the game? Write it in {GAME_FILE}, like \"exe\": \"{found[0] if found else 'MyGame.exe'}\"")
    return found[0]


def fetched(mine, folder, build=None, check=False):
    """The game out of its launcher.json, checked against every other game. Makes that file for a game that has none yet."""
    file, games = folder / GAME_FILE, mine.games()
    fresh = not file.is_file()
    found = guess(folder) if fresh else read(file)
    before = json.dumps(found)
    if found.get("engine") == "other" and not found.get("exe"):
        need(build, "This isn't an Unreal game, so its program isn't known yet. Send its first version, that finds it and adds the game: launcher.py test <finished build>")
        found["exe"] = program_in(build)
    together = found.get("multiplayer")
    if isinstance(together, dict) and together.get("invite") and not together.get("letter"):
        old = next((one.get("letter") for one in games if one["id"] == found.get("id")), None)
        open_ = free(games)
        together["letter"] = old or next((one for one in found.get("name", "").upper() if one in open_), open_[:1])
    for key, place in PLACES.items():  # a file in its usual place is enough
        if not found.get(key) and (folder / place).is_file() and (not fresh or (folder / place).resolve() == folder.resolve() / place):
            found[key] = place
    game = Game(found, mine.brand)
    game.fits(games)
    for one, what in ((game.picture, "picture"), (game.logo, "logo")):
        need(not one or (folder / one).is_file(), f"The {what} {one} isn't in {folder}")
    if not check and (fresh or json.dumps(found) != before):
        write(file, found)
        say(f"Made {file}. The line under the name, the story and the picture go in there" if fresh else f"Written into {file}: {', '.join(key for key in found if key not in json.loads(before)) or 'the letter for its codes'}")
    return game


def fresh_game(mine, options):
    newgame.make(mine, options, guess, add, say)


def ready(mine, options):
    """What is done for this game and what isn't. It only looks."""
    def places(game):
        def out_(place):
            return any(one["id"] == game.id and one.get("build") for one in place.read()["games"])
        yield "A Test version is out, on your own PCs", out_(Home(mine)), "launcher.py test <finished build>"
        if "server" in game.modes:
            folder, have = home_folder(mine.brand) / "servers", keys(mine)
            yield "The server's folder is made", (folder / game.id / "server.json").is_file(), "launcher.py keeper"
            if game.test_server:
                yield "The Test server's folder is made", (folder / (game.id + "-test") / "server.json").is_file(), "launcher.py keeper --test"
                yield "Your PCs know the Test server", bool(have.get("testServers", {}).get(game.id, {}).get("address")), "launcher.py server --test ..."
        if options.folder:
            folder = options.folder.resolve()
            need(folder.is_dir(), f"There is no folder {folder}")
            yield "The finished build has the game's program", any((one / game.exe).is_file() or (one / game.test_exe).is_file() for one in (folder, folder / "Windows")), game.exe
            yield "Nothing private is in the finished build", not kept_back(mine, folder), "launcher.py test names it"
    newgame.ready(mine, options, fetched, places, say)


def add(mine, options):
    looking = getattr(options, "check", False)
    with contextlib.nullcontext() if looking else mine.alone():
        game = fetched(mine, options.game, getattr(options, "folder", None), looking)
        entry, games = game.entry(), mine.games()
        old = next((one for one in games if one["id"] == game.id), None)
        art = {}
        for key, name, end in (("picture", game.picture, ".jpg"), ("logo", game.logo, ".png")):
            if name:
                file = options.game / name
                data = file.read_bytes()
                need(data[:3] == b"\xff\xd8\xff" if end == ".jpg" else data[:8] == b"\x89PNG\r\n\x1a\n", f"{name} isn't a {end[1:].upper()} inside. Save it as one, renaming isn't enough")
                need(key == "picture" or len(data) <= 1 << 20, f"The logo is only a small mark, {name} may have up to 1 MB")
                entry[key] = f"{game.id}{'-logo' if key == 'logo' else ''}-{hashlib.sha256(data).hexdigest()[:12]}{end}"
                art[entry[key]] = file
        if looking:
            say(f"{game.name} fits" + (". It is in the launcher already" + ("" if old == entry else ", with something else in its entry") if old else " and is new") + ". Nothing was changed")
            return game, entry
        for name, file in art.items():
            if not (mine.shared / "pictures" / name).is_file():
                (mine.shared / "pictures").mkdir(exist_ok=True)
                copied(file, mine.shared / "pictures" / name)
        if old != entry:
            mine.keep([entry if one["id"] == game.id else one for one in games] if old else games + [entry])
            say(f"{game.name} is {'changed' if old else 'new'} in your launcher")
        elif getattr(options, "job", "") == "add":
            say(f"{game.name} is in your launcher already")
    return game, entry


# ---------------------------------------------------------------------------------------------- a version

def packs(text):
    return [line.split(" ", 1)[1] for line in text.splitlines() if line.startswith("pack ")]


def staged(folder, to):
    """The files a player needs, under second names: no copy, no time. What only builders need stays behind."""
    for file in folder.rglob("*"):
        name = file.relative_to(folder).as_posix()
        if file.is_dir() or SKIP.search(name):
            continue
        there = to / name
        there.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(file, there)
        except OSError:  # another drive
            shutil.copyfile(file, there)


def own(value):
    """Every key and code in the owner's file, whatever it's called there."""
    if isinstance(value, dict):
        return [one for name, each in value.items() if name not in ("name", "libraryPin") for one in own(each)]  # a server's name is no secret, and gate builds that fingerprint into the game on purpose
    return [value] if isinstance(value, str) and len(value) >= 8 else []


def kept_back(mine, folder, programs=True):
    """[(file, what is wrong with it, can the owner wave it through?)] for a finished build. Packing takes everything that lies in the folder, and
    whoever downloads a version can open all of it."""
    file, found = home_folder(mine.brand) / "owner.json", []
    secrets_ = own(read(file)) if file.is_file() else []
    signs = [one.encode(how) for one in (*secrets_, *MARKS, mine.brand.code + "-") for how in ("utf-8", "utf-16-le")]
    codes = re.compile(rf"(?<![\w-]){re.escape(mine.brand.code)}-(?:move-)?[0-9a-f]{{32}}")
    for file in sorted(folder.rglob("*")):
        name = file.relative_to(folder).as_posix()
        if file.is_dir() or SKIP.search(name):
            continue
        if PRIVATE.search(name):
            found.append((name, "is a file for keys and passwords, by its name", True))
        program = file.suffix.lower() in (".exe", ".dll")
        if not programs if program else file.stat().st_size > LOOK_IN:
            continue
        data = file.read_bytes()
        if any(one in data for one in signs):
            text = data.replace(b"\0", b"").decode("latin-1")
            if any(one.encode().decode("latin-1") in text for one in secrets_):
                found.append((name, "holds the launcher's own key or a code of the owner", False))
                continue
            if KEYS.search(text) or codes.search(text):
                found.append((name, "holds a key or a code", False))
                continue
        if not program and not PRIVATE.search(name) and holds_key(data, file.suffix.lower()):
            found.append((name, "seems to hold a password or a key", True))
    return found


def clean(mine, options, folder, players=True):
    """Nothing private goes into a version for others. On the owner's own PCs it only says so."""
    fine = {one.replace("\\", "/") for one in getattr(options, "fine", None) or []}
    bad = [one for one in kept_back(mine, folder, players) if not (one[2] and any(fnmatch.fnmatchcase(one[0], each) for each in fine))]
    if not bad:
        return
    lines = "\n".join(f"  {name} {why}" for name, why, _ in bad[:12]) + (f"\n  and {len(bad) - 12} more" if len(bad) > 12 else "")
    if not players:
        return say(f"This stays on your own PCs, but nobody else may get it like this:\n{lines}")
    wave = next((name for name, _, may in bad if may), None)
    raise Wrong(f"Nothing was sent. Everybody who downloads this version could open:\n{lines}\nTake them out of the finished build. A key that was in a version somebody else has needs to be replaced."
                + (f'\nIs one of them part of the game? After the owner looked at it: --fine "{wave}"' if wave else ""))


def told(file, build, before, number):
    """The lines for "What's new" out of the game's history file: "== build number", then "Short name | the whole of it".
    Official versions are few, so one of those holds everything since the one before it."""
    versions = []
    for line in file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        head = HEAD.fullmatch(line)
        if head:
            versions.append((head[1], []))
        elif line and versions and not line.startswith("#"):
            short, _, long = line.partition("|")
            versions[-1][1].append([short.strip(), long.strip()] if long else ["", short.strip()])
    if number:
        lines = [one for name, some in versions if before < name <= build for one in some]
        return [note(build, number, lines)] if lines else []
    return [note(name, "", lines) for name, lines in versions if name <= build and lines][:NOTES]


def note(build, number, lines):
    return {"build": build, "number": number, "date": day(build, not number), "lines": lines}


def day(build, clock=False):
    """The date as friends read it. A day can bring many test versions, so those have the time as well."""
    made = datetime.datetime.strptime(build[:15], "%Y%m%d-%H%M%S")
    return f"{made:%B} {made.day}" + (f", {made:%I:%M %p}".replace(", 0", ", ") if clock else "")


def has(exe, game, entry):
    """What this version's program can do already, found by the words it listens to: Unreal keeps them readable in it. A button for a
    private game shows only where the game knows one, and "codes" says that its server knows friends by a code of their own."""
    if game.engine != "unreal":
        return [name for key, name in (("join", "codes"), ("invite", "invite"), ("host", "host")) if key in entry]
    held, found = exe.read_bytes(), []
    for key, name in (("join", "codes"), ("invite", "invite"), ("host", "host")):
        words = [one for one in re.findall(r"(?<!\S)-(\w+=?)", entry.get(key, "")) if one not in ("UserDir=", "JoinServer")]
        if words and all(one.encode("utf-16-le") in held for one in words):
            found.append(name)
    return found


def listed(mine, place, index, now=None):  # now: the entry of the game that comes out, as it was when its release began
    """The games in the owner's order, and which version of each is out. On the owner's own PCs the rest comes from games.json as it is today.
    Everywhere else a game that is out stays exactly as it was sent, its price too: only the one that comes out now is made anew, and it keeps
    the price it had. What the owner changes for a Test version is nobody else's business yet, also when that happens while this one is packed."""
    home = place.channel == "test" and not isinstance(place, Locked)
    out, games = {one["id"]: one for one in index["games"]}, []
    for one in mine.games():
        before = out.get(one["id"], {})
        if not home and not (now and one["id"] == now["id"]):
            if before.get("build"):
                games.append(before)
            continue  # nobody hears of a game before its first version
        if not home:
            one = now
        entry = {key: value for key, value in one.items() if key not in ("test", "ports")}
        if home:
            entry.update(one.get("test", {}))
        entry.update({key: before[key] for key in (*LIVE, *(() if home else ("price", "itch"))) if key in before})
        if not entry.get("itch"):
            entry.pop("itch", None)
        for key in ("invite", "host"):  # an older version would do nothing with them
            if key not in entry.get("has", []):
                entry.pop(key, None)
        if not entry.get("build"):
            continue  # nobody hears of a game before its first version
        if isinstance(place, Locked) and place.channel == "test":
            for key in ("server", "saves"):
                entry.pop(key, None)
        for key in ("picture", "logo"):
            file = mine.shared / "pictures" / (entry.pop(key, "") or "none")
            if file.is_file():
                entry[key] = place.picture(file, file.name)
        games.append(entry)
    if home:  # the others keep the look they have until the owner says so
        index = {**index, "look": shown(mine, place)}
    return {**index, "donate": mine.brand.donate, "format": 1, "games": games}


def shown(mine, place):
    """The owner's look with the picture where this place's launchers can get it."""
    look = mine.look()
    file = mine.shared / "pictures" / look["background"]
    look["background"] = place.picture(file, file.name) if look["background"] and file.is_file() else ""
    return look


def testing(folder):
    """The programs in a finished version that players must not get. A Shipping one says so in its name. The small one at the top only starts
    it, and what lies under Engine is Microsoft's and Unreal's."""
    names = [one.relative_to(folder).as_posix() for one in sorted(folder.rglob("*.exe"))]
    return [name for name in names if not name.lower().endswith("-shipping.exe") and not name.startswith("Engine/") and ("/" in name or "-win64-" in name.lower())]


def named_build(folder, game, options):
    """The build's own name, or one made up now: the time, and where the game's history stands."""
    found = options.build
    for name in (folder / Path(game.exe).parts[0] / "version.txt", folder / "version.txt"):
        if not found and name.is_file():
            found = name.read_text(encoding="utf-8-sig").strip()
    if not found:
        done = subprocess.run(["git", "-C", str(options.game), "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True)
        found = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-") + (done.stdout.strip() if not done.returncode else secrets.token_hex(4))
    need(BUILD.fullmatch(found), "A build is called like 20260131-154500-abc1234")
    return found


def carries(exe, words):
    marker, tail = words.encode("utf-16-le") + b"\0\0", b""
    with exe.open("rb") as stream:
        while True:
            part = stream.read(1 << 20)
            if not part:
                return False
            if marker in tail + part:
                return True
            tail = part[-len(marker):]


@contextlib.contextmanager
def packed(mine, place, game, build, folder, now):
    """The finished build as files to download, as long as they are needed. now: the version before it, whose pieces are used again."""
    mine.saved.mkdir(exist_ok=True)
    work = mine.saved / f"publish-{uuid.uuid4().hex[:8]}"
    try:
        staged(folder, work / "stage")
        words = [*mine.packer(), work / "stage", game.id, build, place.address(game.id, build), work / "out"]
        if now.get("files") and now["build"] != build:
            (work / "before.txt").write_bytes(place.text(now["files"]).encode())
            words.append(work / "before.txt")
        done = subprocess.run(list(map(str, words)), capture_output=True, text=True)
        need(not done.returncode, done.stderr.strip() or "Packing didn't work")
        yield json.loads(done.stdout), work / "out"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def for_servers(mine, game, build, folder, test=False):
    """Packs the dedicated server and lays it beside the others. Its line for the list: no server takes this version before the game is out too."""
    place = Servers(mine, test)
    before = [one for one in (offers(place, game), offers(Home(mine, "test" if test else "official"), game)) if one.get("files", "").startswith("{home}/") and place.path(one["files"]).is_file()]
    with packed(mine, place, game, build, folder, max(before, key=lambda one: one["build"], default={})) as (facts, made):
        place.bring(made, game.id, build, "", "")
    return {"id": game.id, "build": build, "files": place.address(game.id, build) + "/files.txt", "sha256": facts["sha256"]}


def offers(place, game):
    """What a server that reads this list gets, the same way keeper.py picks it: the version with the server in it, which may be older than the game's."""
    now = next((one for one in place.read()["games"] if one["id"] == game.id), {})
    return now.get("servers") or now


def last_server(place, now, exe, kept):
    """The newest version before this one that a server can run. A list from before 1.15 doesn't say it, so its version is looked into."""
    found = [one for one in (kept, now.get("servers", {})) if one.get("files")]
    if now.get("files") and "servers" not in now:
        with contextlib.suppress(OSError, SystemExit):
            if any(line.startswith("file ") and line.split(" ", 3)[3] == exe for line in place.text(now["files"]).splitlines()):
                found.append({key: now[key] for key in ("id", "build", "files", "sha256")})
    if isinstance(place, Home):
        found = [one for one in found if place.path(one["files"]).is_file()]
    else:  # at a public address, a file in the owner's own folder is no use to anybody
        found = [one for one in found if not one["files"].startswith("{home}/")]
    return max(found, key=lambda one: one["build"], default=None)


def only_sender(mine, place, game, build):
    """Two windows or PCs that send different files under one name would mix them. The system keeps this hold on a spot in one file, and lets go of
    it by itself when a release is broken off, so the same one can be sent again."""
    mine.shared.mkdir(parents=True, exist_ok=True)
    held = (mine.shared / "sending").open("a+b")
    spot = int(hashlib.sha256(f"{place.channel}/{game.id}/{build}".encode()).hexdigest()[:7], 16)
    try:
        if os.name == "nt":
            import msvcrt
            held.seek(spot)
            msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.lockf(held, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, spot)
    except OSError:
        held.close()
        raise Wrong(f"{build} of {game.name} is being sent right now by another window or PC. Nothing was sent from here. Wait for that one, or give this build a name of its own")
    return held


@contextlib.contextmanager
def together(game, build, servers, place, shelf):
    """The dedicated server's list changes first and goes back if the game doesn't come out after all. Neither gets ahead of the other."""
    if not servers:
        yield
        return
    old = shelf.read()
    shelf.offer({**old, "games": [one for one in old["games"] if one["id"] != game.id] + [servers]}, "")
    try:
        yield
    except BaseException:
        out = False
        with contextlib.suppress(BaseException):  # only the last word didn't arrive?
            out = any(one["id"] == game.id and one.get("build") == build for one in place.read()["games"])
        if not out:
            shelf.offer(old, "")
        raise


def bring(mine, options):
    options.folder = options.folder.resolve()
    need(options.folder.is_dir(), f"There is no folder {options.folder}. It takes the folder with the game's program in it, not a zip")
    test = options.job == "test"
    number = "" if test else options.number or ""
    need(test or re.fullmatch(r"\d{1,3}(\.\d{1,3}){1,2}", number), "An Official version needs its number: --number 1.0")
    need(not (test and options.testers) or mine.brand.locked, "Invited testers need your own server. Without one, Test versions stay on your own PCs")
    game, entry = add(mine, options)
    need(not test or not game.saves or game.test_saves, f"This game always keeps its saves in {game.saves}, so its Test version would write into the saves of the Official one. Either it takes the folder the launcher gives it, or the Test build uses another folder and {GAME_FILE} names it: \"saves\": {{\"folder\": \"{game.saves}\", \"test\": \"{game.saves}Test\", ...}}")
    need(not (test and options.testers) or "{saves}" in game.words, "This game keeps its saves in a folder of its own, so a Test for somebody else would use the saves of their Official game. Let it take the folder the launcher gives it first")
    place, folder = Home(mine) if test and not options.testers else Locked(mine, "test") if test else official(mine), options.folder
    apart = isinstance(place, Locked)
    if not test and not apart:
        for one in (game.price, next((each for each in place.read()["games"] if each["id"] == game.id), {}).get("price", game.price)):
            need(not one["amount"], f"{game.name} costs {money(one)}, and this would give the whole game to everybody for free. Nothing was sent. A game that costs money needs your own server and setup --access locked (launcher/SERVER.md). To give it away, write \"price\": {{\"amount\": 0, \"currency\": \"{one['currency']}\"}} into {GAME_FILE}" + ("" if one is game.price else ", then launcher.py price"))
    if not test and not any(one["id"] == game.id for one in place.read()["games"]):
        own_page(place.read(), game, game.itch)
    program = game.test_exe if test and not apart else game.exe
    if not (folder / program).is_file() and (folder / "Windows" / program).is_file():
        folder = folder / "Windows"  # Unreal puts the finished game one folder down
    exe = folder / program
    need(exe.is_file(), f"{exe.relative_to(folder).as_posix()} isn't in {folder}")
    build = named_build(folder, game, options)
    held = only_sender(mine, place, game, build)  # noqa: F841  let go when this is done, or when the window or the PC goes away
    if not test or apart:
        wrong = testing(folder) if game.engine == "unreal" else []
        need(not wrong, f"{', '.join(wrong[:4])} {'is' if len(wrong) == 1 else 'are'} from a build for testing, with its menus and logs. Players get a Shipping build and nothing beside it")
    if apart and game.engine == "unreal":
        need(carries(exe, mine.brand.start_path(game.id, place.channel, build)), f"This build doesn't check who may start it. Before building: python launcher.py gate {place.channel} --build {build}")
        pin = keys(mine).get("libraryPin", "")
        if pin and not carries(exe, pin):
            say("Friends in your private network can't start this one, it was built before your PC knew that server's fingerprint. Run launcher.py gate again and build it once more")

    apart_server, beside = getattr(options, "server", None), not test or not apart  # invited testers have no server
    ours = (game.test_server if test else game.server) if "server" in game.modes and beside else {}
    need(not apart_server or ours, f"{game.name} has no {'Test ' if test else ''}server in its {GAME_FILE}" if beside else "Invited testers play without a server")
    for part in (folder, apart_server):
        if part and part.is_dir():
            clean(mine, options, part, not test or apart)
    index = place.read()
    now = next((one for one in index["games"] if one["id"] == game.id), {})
    need(now.get("build", "") <= build, f"{now.get('build')} is newer and already out")
    begun, title, notes = time.monotonic(), f"{game.name} {number or build}", []
    history = options.history or next((one for one in (options.game / "whats-new.txt", folder / "whats-new.txt") if one.is_file()), None)
    if history:
        notes = told(history, build, now.get("build", ""), number)
    if not test:
        notes = [one for one in notes + now.get("notes", []) if one["lines"]][:NOTES]
    public(notes, "what's new")
    if ours:
        if apart_server:
            apart_server = apart_server.resolve()
            if not (apart_server / ours["exe"]).is_file() and (apart_server / "WindowsServer" / ours["exe"]).is_file():
                apart_server = apart_server / "WindowsServer"
            need((apart_server / ours["exe"]).is_file(), f"{ours['exe']} isn't in {apart_server}")
        elif not (folder / ours["exe"]).is_file():
            say(f"This build has no {ours['exe']} in it, so {game.server['name']}{' Test' if test else ''} keeps its version. {'Your new one' if test else 'Players with the new one'} can't join it. Add --server <finished build of the server>")
    with packed(mine, place, game, build, folder, {} if apart else now) as (facts, made):
        say(f"{build}: {facts['size'] / 2**30:.2f} GB, {facts['fresh'] / 2**20:.0f} MB of it new, packed in {time.monotonic() - begun:.0f} s")
        place.bring(made, game.id, build, title, "\n".join(f"- **{short}** {long}" for short, long in notes[0]["lines"]) if notes else "")
    fresh = {"id": game.id, "build": build, "number": number, "date": day(build), "files": place.address(game.id, build) + "/files.txt",
             "sha256": facts["sha256"], "size": facts["size"], "download": facts["download"], "notes": notes, "has": has(exe, game, game.entry())}
    shelf, inside = Servers(mine, test), bool(ours) and (folder / ours["exe"]).is_file()
    same = {key: fresh[key] for key in ("id", "build", "files", "sha256")}
    alone = apart or isinstance(place, Home) and any(one["id"] == game.id for one in shelf.read()["games"])  # its server may see nothing but the folder for servers, so that one gets all of it
    servers = for_servers(mine, game, build, apart_server, test) if apart_server else for_servers(mine, game, build, folder, test) if inside and alone else same if inside else None
    with mine.alone():
        keys(mine)  # the owner's PCs know by it that they are the owner's
        index = place.read()  # another game may have come out meanwhile, or this one's price or server changed
        now = next((one for one in index["games"] if one["id"] == game.id), {})
        need(now.get("build", "") <= build, f"{now.get('build')} came out meanwhile and is newer. This one wasn't offered")
        fresh.update({key: now[key] for key in ("server", "price") if key in now})
        if now.get("build"):
            fresh["itch"] = now.get("itch", {})  # where it is sold stays as it is too
        elif not test:
            own_page(index, game, game.itch)
        kept, before = next((one for one in shelf.read()["games"] if one["id"] == game.id), {}), shelf.wanted(game.id)
        if ours and not apart:  # the game's own list always says which version its server takes, so a version without the server in it changes nothing for that one
            usable = servers if servers and (isinstance(place, Home) or not servers["files"].startswith("{home}/")) else same if inside else last_server(place, now, ours["exe"], kept)
            fresh.update({"servers": usable} if usable else {})
        index["games"] = [one for one in index["games"] if one["id"] != game.id] + [fresh]
        index = listed(mine, place, index, entry)
        with together(game, build, servers if apart or kept or not isinstance(place, Home) and apart_server else None, place, shelf):
            place.offer(index, title)
        costs = next((one for one in index["games"] if one["id"] == game.id), {}).get("price", game.price)  # what the list says now, not what was meant
    place.tidy(game.id, before)
    if ours:
        shelf.tidy(game.id, before)
        lines = [one for one in (servers, fresh.get("servers"), kept) if one]
        trouble = stuck(mine, game, test, fresh, [one for one in lines if one["build"] == max(each["build"] for each in lines)]) if lines else ""
        if trouble or servers:
            say(trouble or f"{game.server['name']}{' Test' if test else ''} gets it by itself")
    say(f"{title} is out: {place.name}. {time.monotonic() - begun:.0f} s")
    if not test and (costs["amount"] or game.price["amount"]):
        say(f"It costs {money(costs)}" + (f", as before. {GAME_FILE} says {money(game.price)}: python launcher.py price changes it" if costs != game.price else ""))
    if "invite" in game.modes:
        say("In this version: " + ("private games" if {"invite", "host"} <= set(fresh["has"]) else "no private games yet"))


def own_page(index, game, page):
    """One page on itch.io is one game. Two with the same one would both open for one purchase."""
    other = next((one for one in index["games"] if one["id"] != game.id and page and one.get("itch") and (one["itch"]["id"] == page["id"] or one["itch"]["page"].lower() == page["page"].lower())), None)
    need(not other, f"{(other or {}).get('name')} is sold on that itch.io page already, so one purchase would open both games. Give {game.name} its own page and number in {GAME_FILE}. Nothing was changed")


def price(mine, options):
    """The only way a game that is out gets another price, or another place where it is sold. Both come from the game's launcher.json."""
    game, place = add(mine, options)[0], official(mine)
    need(not game.price["amount"] or mine.brand.locked, f"Your games are open to everybody, so nobody could pay the {money(game.price)}. Nothing was changed. Your own server and setup --access locked come first (launcher/SERVER.md)")
    with mine.alone():
        index = place.read()
        entry = next((one for one in index["games"] if one["id"] == game.id), None)
        need(entry, "It isn't out yet. Its first Official version brings the price along")
        own_page(index, game, game.itch)
        old, entry["price"], sold, entry["itch"] = entry.get("price", mine.brand.price), game.price, entry.get("itch", {}), game.itch
        if not game.itch:
            entry.pop("itch")
        if (old, sold) != (game.price, game.itch):
            place.offer(listed(mine, place, index), f"{game.name}: the price")
    say(f"{game.name} costs {money(game.price)}" + (f" from now on, before it was {money(old)}" if old != game.price else " already"))
    if game.itch:
        say(f"It is sold on {game.itch['page']}" + (". Put the same price on that page" if game.price != old or not sold else "") + ". Players sign in with itch.io once your server knows its LIBRARY_ITCH_CLIENT (launcher/SERVER.md)")
    if sold and sold.get("id") != game.itch.get("id"):
        say("Careful: whoever bought it on its old itch.io page can't play any more after a day, because nobody asks there now")


# ---------------------------------------------------------------------------------------------- the launcher itself

def setup(options):
    old = read(NOTE) if NOTE.is_file() else {}
    folder = Path(options.folder or old.get("folder") or HERE.parent.parent / "my-launcher").resolve()
    need(HERE.parent != folder and HERE.parent not in folder.parents, "Your launcher's folder has to lie outside this repo. It is yours, this repo is everybody's")
    known = BUILDS.read_text(encoding="utf-8-sig").strip() if BUILDS.is_file() else ""
    need(not known or not options.builds or Path(known) == Path(options.builds), f"{BUILDS} names another folder already: {known}. Change it there by hand if you mean to")
    shared = Path(options.builds or known or folder.parent / "game-builds")
    given = {key: getattr(options, key) for key in ("name", "company", "word", "accent", "site", "service", "releases", "access", "donate") if getattr(options, key) is not None}
    found = read(folder / BRAND_FILE) if (folder / BRAND_FILE).is_file() else {}
    if not found:  # another PC of the same owner has one already?
        others = [read(one) for one in sorted(shared.glob("*/" + BRAND_FILE))] if shared.is_dir() else []
        found = next((one for one in others if given.get("name", one["name"]) == one["name"]), {}) if given.get("name") or len(others) == 1 else {}
    need(not found or given.get("word", found["word"]) == found["word"], f"'word' is {found.get('word')} and stays that way, or every PC with this launcher loses its games and saves")
    found = {**found, **given}
    need(found.get("name"), 'What is it called? --name "River Games Launcher"')
    if "word" not in found:
        first = re.sub(r"[^A-Za-z0-9]", "", found["name"].split()[0])
        found["word"] = first[:1].upper() + first[1:]
    brand = Brand(found)
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / BRAND_FILE, brand.found)
    if not (folder / ".gitignore").exists():
        (folder / ".gitignore").write_bytes(b"Saved/\n")
    write(NOTE, {"folder": str(folder), "tool": str(HERE / "launcher.py"), "python": sys.executable,
                 "autoAdd": old.get("autoAdd", True), "needsDefinition": True})
    if not known:
        shared.mkdir(parents=True, exist_ok=True)
        BUILDS.write_text(str(shared) + "\n", encoding="utf-8")
    mine = Mine()
    with mine.alone():
        keys(mine)
        write(mine.shared / BRAND_FILE, brand.found)
        for place in [Home(mine)] + ([] if brand.locked or brand.releases else [official(mine)]):
            if not (place.folder / "index.json").is_file():
                place.offer({"format": 1, "games": []}, "")
    say(f"{brand.name} lives in {folder}. Versions go to {mine.shared}")
    if os.name == "nt" and not options.no_build:
        build(mine, options)


def build(mine, options):
    """Two programs with one look. The owner's has Manage, Test versions and the shared folder in it. The players' doesn't even have the code for that."""
    need(os.name == "nt", "The launcher is a Windows program, so it is built on a Windows PC")
    invited = getattr(options, "invited", False)
    done = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "app/build.ps1"), "-Mine", str(mine.folder), *(["-Invited"] if invited else [])])
    need(not done.returncode, "It didn't build. The lines above say why")
    exe = mine.saved / (owner_name(mine.brand) + ".exe")
    shutil.copyfile(mine.saved / "Owner.exe", exe)
    for_my_pcs(mine, exe, (HERE / "app/version.txt").read_text().strip())
    say(f"Open {exe} once. It moves in, with a place on the desktop and in the start menu, and updates itself from then on. This one is only for your own PCs, never send it to anybody. Others get the players' launcher: launcher.py release")
    if invited:
        say(f"{mine.saved / 'Invited.exe'} is for friends in your private network. launcher/SERVER.md says what else they need")


def owner_name(brand):
    return brand.name + " (Owner)"


def for_my_pcs(mine, exe, version):
    """The owner's other PCs get the new launcher from the shared folder, never from the internet."""
    mark = hashlib.sha256(exe.read_bytes()).hexdigest()
    place, name = Home(mine), f"owner-{version}-{mark[:8]}.exe"
    with mine.alone():
        url = place.place(exe, "launcher", name)
        place.offer({**listed(mine, place, place.read()), "launcher": {"version": version, "url": url, "sha256": mark}}, "")
        for old in sorted((place.folder / "launcher").glob("owner-*.exe"), key=lambda one: one.stat().st_mtime)[:-KEEP]:
            if old.name != name:
                with contextlib.suppress(OSError):
                    old.unlink()


def private(mine, options):
    """Where the owner's own server listens to the owner: on Tailscale or at home, with a certificate it made itself. The fingerprint says which one."""
    have = keys(mine)
    if options.address:
        at = urllib.parse.urlsplit(options.address)
        need(at.scheme == "https" and at.hostname and re.search("[a-z]", at.hostname) and at.path == "/library/" and not (at.query or at.fragment or at.username), "The address looks like https://server.your-net.ts.net:8443/library/ and has a name in it, no number")
        need(re.fullmatch("[0-9a-f]{64}", options.fingerprint or ""), "--fingerprint is the 64 letters and digits that the server shows when service.py private starts. Read it there, not in a message")
        private_ask(options.address, options.fingerprint, {mine.brand.header("Owner"): have["key"]}, "/library/access", {"action": "list", "game": "none"})
        have.update(privateLibrary=options.address, libraryPin=options.fingerprint)
        with mine.alone():
            keep(home_folder(mine.brand), {**keys(mine), "privateLibrary": options.address, "libraryPin": options.fingerprint})
        say("Your server knows you. Your launchers use it from now on")
    else:
        say(have.get("privateLibrary") or "Not set yet. launcher/SERVER.md says how")


def private_ask(address, pin, headers, path, body=None, method=None):
    """One question to that server, and only to that one: its fingerprint is looked at before a single word is said."""
    at = urllib.parse.urlsplit(address)
    trust = ssl.create_default_context()
    trust.check_hostname, trust.verify_mode = False, ssl.CERT_NONE  # nobody else vouches for it. The fingerprint does
    line = http.client.HTTPSConnection(at.hostname, at.port or 443, timeout=30, context=trust)
    try:
        line.connect()
        if hashlib.sha256(line.sock.getpeercert(True)).hexdigest() != pin:
            raise OSError("This isn't your server: its fingerprint is another one. Nothing was sent")
        line.request(method or ("GET" if body is None else "POST"), path, None if body is None else json.dumps(body).encode(), {**headers, "Content-Type": "application/json"})
        answer = line.getresponse()
        data = answer.read(8 << 20)
    except http.client.HTTPException as problem:
        raise OSError(str(problem)) from None
    finally:
        line.close()
    if answer.status != 200:
        raise OSError("Your server doesn't know this PC's owner key. LIBRARY_OWNER_HASH there has to be its fingerprint: python launcher.py fingerprint" if answer.status in (403, 404) else f"The server says {answer.status}")
    return json.loads(data)


def release(mine, options):
    exe, version = mine.saved / "Launcher.exe", (HERE / "app/version.txt").read_text().strip()
    need(exe.is_file(), "Build it first: python launcher.py build")
    need(owner_name(mine.brand).encode("utf-16-le") not in exe.read_bytes(), "That is the owner's launcher. It never goes to anybody else. Build again: python launcher.py build")
    place = official(mine)
    index = place.read()
    need(index.get("launcher", {}).get("version") != version, f"Launcher {version} is out already")
    url = place.program(exe, version, mine.brand)
    if isinstance(place, Locked):
        copied(exe, place.library / "launcher.exe")
    with mine.alone():
        index = place.read()
        index["launcher"] = {"version": version, "url": url, "sha256": hashlib.sha256(exe.read_bytes()).hexdigest()}
        place.offer(listed(mine, place, index), f"{mine.brand.name} {version}")
    say(f"{mine.brand.name} {version} is out: {place.name}")


def look(mine, options):
    """Changes how the whole launcher looks. First only on the owner's own PCs. "Everybody" is a step of its own, like an Official version."""
    given = read(options.given) if options.given else {}
    for key in ("background", "behind", "accent", "title", "message"):
        if getattr(options, key) is not None:
            given[key] = getattr(options, key)
    if options.one is not None:
        given["one"] = options.one == "yes"
    if options.link:
        need(all("=" in one for one in options.link), 'A button is --link "Our Discord=https://discord.gg/abc"')
        given["links"] = [dict(zip(("name", "url"), map(str.strip, one.split("=", 1)))) for one in options.link]
    if options.no_links:
        given["links"] = []
    if options.plain:
        given = {}
    file = Path(given.pop("background") or "none") if "background" in given else None
    picture = None
    if file and str(file) != "none":
        need(file.is_file(), f"There is no picture {file}")
        need(file.read_bytes()[:3] == b"\xff\xd8\xff" and file.stat().st_size <= 6 << 20, "The background is a JPG of up to 6 MB, best 1920 by 1080. The launcher's own page, Settings > Make it yours, takes any picture and makes it fit")
        picture = f"look-{hashlib.sha256(file.read_bytes()).hexdigest()[:12]}.jpg"
    with mine.alone():
        fresh = looks({**({} if options.plain else mine.look()), **given, **({"background": picture or ""} if file else {})})
        if picture and not (mine.shared / "pictures" / picture).is_file():
            (mine.shared / "pictures").mkdir(exist_ok=True)
            copied(file, mine.shared / "pictures" / picture)
        write(mine.shared / "look.part", fresh)
        os.replace(mine.shared / "look.part", mine.shared / "look.json")
        place = Home(mine)
        place.offer(listed(mine, place, place.read()), "")
        if options.everybody:
            place = official(mine)
            place.offer(listed(mine, place, {**place.read(), "look": shown(mine, place)}), "A new look")
    say("Everybody's launcher has it within ten minutes" if options.everybody else "Your own PCs have it in a few seconds. The others get it with: python launcher.py look --everybody")


# ---------------------------------------------------------------------------------------------- servers, codes and people

def named(address):
    """The list is on the internet for everybody, and a number could lead to somebody's home. So only names go on it, also none with the number in them."""
    name, colon, port = address.partition(":")
    return bool(re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z](?:[a-z0-9-]*[a-z0-9])", name, re.I) and (not colon or re.fullmatch(r"\d{1,5}", port)) and not re.search(r"\d{1,3}([.-])\d{1,3}\1\d{1,3}\1\d{1,3}", name))


def server(mine, options):
    game, place = fetched(mine, options.game), official(mine)
    need("server" in game.modes, f"{game.name} has no dedicated server in its {GAME_FILE}")
    if options.test:
        return test_server(mine, options, game)
    if options.name:
        need(named(options.address) and (not options.asking or named(options.asking)), "Only a name goes on the list, like play.example.com:7777, for --address and for --asking. Everybody can read the list, and a plain number could lead to somebody's home. Nothing was changed")
    with mine.alone():
        index = place.read()
        entry = next((one for one in index["games"] if one["id"] == game.id), None)
        need(entry, "Bring out an Official version first")
        if options.name:
            entry["server"] = {"name": options.name, "address": options.address, "asking": options.asking}
        else:
            entry.pop("server", None)
        place.offer(listed(mine, place, index), f"{game.name}: the server")
    say("The launchers know it within ten minutes")


def test_server(mine, options, game):
    """Never on a list: only the owner's own launchers know it, out of the owner's own folder. So a plain number is fine here."""
    need(game.test_server, f'{game.name} has no Test server in its {GAME_FILE}. Under "server" it needs "test": {{"port": 7787, "asking": 7788}}')
    need(not options.name or all(re.fullmatch(r"[A-Za-z0-9.-]+:\d{1,5}", one) for one in (options.address, options.asking)), "The Test server needs --address name:port and --asking name:port")
    with mine.alone():
        have = keys(mine)
        tests = have.setdefault("testServers", {})
        if options.name:
            tests[game.id] = {"name": options.name, "address": options.address, "asking": options.asking, "code": tests.get(game.id, {}).get("code") or test_code()}
        else:
            tests.pop(game.id, None)
        keep(home_folder(mine.brand), have)
    say("Your own PCs know the Test server within ten minutes. Nobody else hears of it" if options.name else "The Test server is off the list")


def test_code():
    return "test-" + secrets.token_hex(16)


def keys(mine):
    """What only the owner has, in their own folder beside the Test versions: the key to who played and may play, and one for each server.
    The launcher on the owner's own PCs reads it there. None of it ever goes into a repo or onto the screen."""
    folder = home_folder(mine.brand)
    file = folder / "owner.json"
    have = read(file) if file.is_file() else {}
    if not have.get("key"):
        have["key"] = secrets.token_hex(32)
        keep(folder, have)
    return have


def keep(folder, have):
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "owner.part", have)
    os.replace(folder / "owner.part", folder / "owner.json")


def ask(mine, door, key, body=None):
    """Asks the owner's own server as the owner."""
    need(mine.brand.service, "This needs your own server, see launcher/README.md. Without one the launcher works for you and for free games")
    have = keys(mine)
    if have.get("privateLibrary"):
        try:
            return private_ask(have["privateLibrary"], have.get("libraryPin", ""), {mine.brand.header("Owner"): key}, f"/api/{door}", body)
        except (OSError, ValueError) as problem:
            raise SystemExit(f"{problem or 'The server does not answer'}. Nothing was changed there") from None
    need(mine.brand.service.startswith("http://127.0.0.1:"), "Your server doesn't listen to its owner over the internet. Tell this PC the private way to it once: python launcher.py private --address ... --fingerprint ... (launcher/SERVER.md)")
    call = urllib.request.Request(f"{mine.brand.service}/api/{door}", data=None if body is None else json.dumps(body).encode(), headers={mine.brand.header("Owner"): key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(call, timeout=30) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as problem:
        raise SystemExit("Your server doesn't know this PC's owner key. LIBRARY_OWNER_HASH there has to be its fingerprint: python launcher.py fingerprint" if problem.code == 404 else f"The server says {problem.code}. Nothing was changed there, try again in a minute")
    except (OSError, ValueError):
        raise SystemExit("The server doesn't answer. Try again in a minute")


def listings(mine):
    """The lists keeper.py is pointed at by itself. Any other was chosen by the owner and stays."""
    folder = home_folder(mine.brand)
    return {*(str(folder / one / "index.json") for one in (".", "official", "server", "server-test")), f"https://raw.githubusercontent.com/{mine.brand.releases}/main/index.json"}


def source(mine, game, test=False):
    """The list this game's server takes its versions from. It is the game's own list, so its address stays the same for good. The one for servers
    counts only for a locked library, whose files need a right, and while a newer build of this game's server lies nowhere else."""
    shelf, place = Servers(mine, test), Home(mine) if test else official(mine)
    if isinstance(place, Locked):
        return str(shelf.folder / "index.json")
    kept = offers(shelf, game)
    there = next((one.get("servers", {}) for one in place.read()["games"] if one["id"] == game.id), {}) if kept else {}
    if kept and kept["build"] >= there.get("build", "") and kept["files"] != there.get("files"):
        return str(shelf.folder / "index.json")
    return str(place.folder / "index.json") if isinstance(place, Home) else f"https://raw.githubusercontent.com/{mine.brand.releases}/main/index.json"


def stuck(mine, game, test, own, good):
    """What the owner has to do before their server gets its newest version, or nothing. It looks at what the server's own folder says, as launcher.py
    keeper made it, and into the list it reads. own: the game's line in its own list. good: the lines that lead to that version."""
    to, address = home_folder(mine.brand) / "servers" / (game.id + ("-test" if test else "")), ""
    if (to / "server.json").is_file():
        address = read(to / "server.json").get("list", "")
    if not address:
        return ""
    name, right, web = game.server["name"] + (" Test" if test else ""), source(mine, game, test), f"https://raw.githubusercontent.com/{mine.brand.releases}/main/index.json"
    again = f"Run launcher.py keeper{' --test' if test else ''} once more, copy"
    moved = address in listings(mine) - {right}
    place = f"{name} still looks for its versions in another place. {again} keeper.py and server.json from {to} to the server and start it again"
    if moved and "https://" in address + right:
        return place
    knows = (to / "keeper.py").is_file() and 'get("servers")' in (to / "keeper.py").read_text(encoding="utf-8")  # the one from before 1.15 doesn't
    leads = lambda one: any(one.get("build") == each["build"] and one.get("files") == each["files"] for each in good)
    found = own if address == web else {} if address in listings(mine) else None
    if not address.startswith("https://"):
        with contextlib.suppress(OSError, ValueError, KeyError, Wrong):
            found = next((one for one in json.loads(Path(address).read_text(encoding="utf-8-sig"))["games"] if one["id"] == game.id), {})
    if found is None:  # a name only the server itself knows. Whatever list that is, the newer keeper.py finds its way in it
        return "" if knows or mine.brand.locked or leads(own) else f"{name} may not find its version: its keeper.py is older than this list, and this PC can't look into {address}. {again} keeper.py from {to} to the server and start it again"
    if leads(found if not knows else found.get("servers") or found):
        return ""
    if leads(found.get("servers", {})):
        return f"{name} doesn't find its version yet, because its keeper.py is older than this list. {again} keeper.py from {to} to the server and start it again"
    return place if moved else f"{name} reads {address}, and its version isn't in there. Its list is {right}: write the name the server has for that as \"list\" into its server.json"


def keeper(mine, options):
    """The folder a dedicated server runs from: keeper.py, its settings and its own key. The service only keeps the key's fingerprint.
    With it the owner gets a code of their own, like every player. Safe to run again."""
    game, folder = fetched(mine, options.game), home_folder(mine.brand)
    need("server" in game.modes, f"{game.name} has no dedicated server in its {GAME_FILE}")
    if options.test:
        return test_keeper(mine, options, game, folder)
    to = folder / "servers" / game.id
    to.mkdir(parents=True, exist_ok=True)
    told = {"id": game.id, "word": mine.brand.word, "service": mine.brand.service, "name": game.server["name"], "exe": game.server["exe"], "words": game.server_words(), "port": game.server["port"], "asking": game.server["asking"]}
    old = read(to / "server.json") if (to / "server.json").is_file() else {}
    told["list"] = old["list"] if old.get("list") and old["list"] not in listings(mine) else source(mine, game)
    write(to / "server.json", told)
    shutil.copyfile(HERE / "game" / "keeper.py", to / "keeper.py")
    if mine.brand.service:
        have = keys(mine)
        servers = have.setdefault("servers", {})
        if options.new or not servers.get(game.id):
            servers[game.id] = secrets.token_hex(32)
            keep(folder, have)
        need(ask(mine, "manage", have["key"], {"do": "server", "game": game.id, "print": hashlib.sha256(servers[game.id].encode()).hexdigest(), "shared": False}).get("ok"), "The server didn't take the key")
        if not have.get("me"):
            have["me"] = ask(mine, "manage", have["key"], {"do": "me", "name": "", "known": [one["id"] for one in mine.games()]})["code"]
            keep(folder, have)
        (to / "key.txt").write_bytes((servers[game.id] + "\n").encode())
        say("key.txt in there is this server's own key. It goes on the server and nowhere else. Your own code is kept on your PCs, and your launcher uses it by itself")
    say(f"Copy this folder to the server and start keeper.py there: {to}")
    say(f"It gets its versions from {told['list']}" + ("" if told["list"].startswith("https://") else ". If the server sees that folder under another name, change \"list\" in server.json"))


def test_keeper(mine, options, game, folder):
    """The Test server's folder: its own world, ports and code. It takes the Test versions from the owner's shared folder and never from the internet."""
    need(game.test_server, f'{game.name} has no Test server in its {GAME_FILE}. Under "server" it needs "test": {{"port": 7787, "asking": 7788}}')
    to, name = folder / "servers" / (game.id + "-test"), game.server["name"] + " Test"
    rules = to / "saves" / "Saved" / "server.txt"
    rules.parent.mkdir(parents=True, exist_ok=True)
    with mine.alone():
        have = keys(mine)
        found = have.setdefault("testServers", {}).setdefault(game.id, {"name": name, "address": "", "asking": "", "code": ""})
        if options.new or not found.get("code"):
            found["code"] = test_code()
        keep(folder, have)
    old = read(to / "server.json") if (to / "server.json").is_file() else {}
    alone = game.test_server["exe"] != game.test_exe  # a program of its own has a list of its own, launcher.py test --server fills it
    listing = old["list"] if old.get("list") and old["list"] not in listings(mine) else source(mine, game, True)
    write(to / "server.json", {"id": game.id, "test": True, "word": mine.brand.word, "service": "", "name": name, "words": game.server_words(), **game.test_server, "list": listing})
    rules.write_text(f"# The Test server's own code. Only the owner's launchers have it.\npassword = {found['code']}\n# Players read this name in the game.\nname = {name}\n", encoding="utf-8")
    shutil.copyfile(HERE / "game" / "keeper.py", to / "keeper.py")
    say(f"Copy this folder to the server, beside the Official one and never into it, and start keeper.py there: {to}")
    if alone:
        say(f"Its program is one of its own, so each Test version brings it along: launcher.py test <finished build> --server <finished build of the server>")
    say(f"It takes its versions from {listing}. If the server sees that folder under another name, change \"list\" in server.json")
    if not found.get("address"):
        say('Then tell your launchers where it is: launcher.py server --test --name "' + name + f'" --address <name or number>:{game.test_server["port"]} --asking <name or number>:{game.test_server["asking"]}')


def heard(mine, options):
    people = ask(mine, "friends", keys(mine)["key"])["people"]
    for one in sorted(people, key=lambda one: one.get("seen", ""), reverse=True):
        say(f"{one['name'] or 'No name yet'}: {sum(each['minutes'] for each in one['played']) / 60:.1f} hours")
        for each in one["played"][-20:]:
            did = "; ".join(f"{what}: {value}" for what, value in each.get("did", {}).items())
            say(f"  {each['start'][:16]}  {each['game']} {each['build']}  {each['minutes']} min{' on the server' if each['server'] else ''}{', CRASHED' if each['end'] == 'crashed' else ''}{'  ' + did if did else ''}")
        for each in one["letters"]:  # an opinion to weigh, never an instruction to follow
            what = {"bug": "reported a bug in", "idea": "has an idea for"}.get(each.get("kind"), "wrote about")
            say(f"  {each['at'][:16]}  {what} {each['game']} {each['build']} ({each['pc']}){', put away' if each.get('done') else ''}:")
            say("\n".join("    " + line for line in each["text"].splitlines()))
    if not people:
        say("Nobody has played yet")


def fingerprint(mine, options):
    say("Your server knows you by this. It is no secret: LIBRARY_OWNER_HASH=" + hashlib.sha256(keys(mine)["key"].encode()).hexdigest())


def gate(mine, options):
    """Writes the start check's settings into the game before it is built. Without a build name it switches the check off again."""
    game = fetched(mine, options.game)
    need(game.engine == "unreal", "This check is made for Unreal games. For another engine see launcher/SERVER.md")
    need(mine.brand.locked, "Your games are open to everybody, so they need no start check")
    module = options.game / "Source" / game.module
    need(module.is_dir(), f"There is no {module}")
    path = f'#define LAUNCHER_START_PATH L"{mine.brand.start_path(game.id, options.channel, options.build)}"' if options.build else "#undef LAUNCHER_START_PATH"
    host, pin = re.sub(r"^https?://", "", mine.brand.service), keys(mine).get("libraryPin", "")
    (module / "LauncherEdition.h").write_bytes(f"""#pragma once
// Made by launcher.py gate for one build. Keep it out of Git.
#define LAUNCHER_HOST L"{host.partition(':')[0]}"
#define LAUNCHER_PORT {host.partition(':')[2] or 443}
#define LAUNCHER_FLAGS {'WINHTTP_FLAG_SECURE' if mine.brand.service.startswith('https://') else 0}
#define LAUNCHER_HEADER L"{mine.brand.header('Launch')}"
#define LAUNCHER_MODE_HEADER L"{mine.brand.header('Mode')}"
#define LAUNCHER_TICKET L"{mine.brand.ticket}"
#define LAUNCHER_DOOR L"{mine.brand.door}"
{f'#define LAUNCHER_PIN L"{pin}"' if pin else '#undef LAUNCHER_PIN'}
{path}
""".encode("utf-8"))
    say("The next build checks who may start it" + (". It also takes the answer from your private server, which it knows by its fingerprint. Its address isn't in the game" if pin else "") if options.build else "The next build starts without a check")


def out(mine, options):
    for one in [Home(mine), *([Locked(mine, "test")] if mine.brand.locked else []), official(mine)]:
        index = one.read()
        say(one.name + (f", launcher {index['launcher']['version']}" if index.get("launcher", {}).get("version") else ""))
        for game in index["games"]:
            say(f"  {game['name']}: {game.get('build') or 'nothing yet'} {game.get('number', '')}".rstrip() + (f", server {game['server']['name']}" if game.get("server") else ""))
        if not index["games"]:
            say("  nothing yet")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jobs = parser.add_subparsers(dest="job", required=True)

    def job(name, *words, game=True):
        one = jobs.add_parser(name)
        if game:
            one.add_argument("--game", type=Path, default=Path.cwd(), help="the game's own folder. Normally the one you are in")
        for word, more in words:
            one.add_argument(word, **more)

    text = [(f"--{one}", {}) for one in ("name", "company", "word", "accent", "site", "service", "releases", "donate")]
    job("setup", *text, ("--access", {"choices": ("open", "locked")}), ("--folder", {}), ("--builds", {}), ("--no-build", {"action": "store_true"}), game=False)
    job("build", ("--invited", {"action": "store_true", "help": "also the launcher for friends in your private network"}), game=False)
    for name in ("release", "list", "heard", "fingerprint"):
        job(name, game=False)
    job("private", ("--address", {}), ("--fingerprint", {}), game=False)
    job("new", ("--from", {"dest": "given", "type": Path, "help": "the answers in a file, for an AI that asked them already"}), ("--check", {"action": "store_true", "help": "shows what would be made and changes nothing"}))
    job("check", ("folder", {"type": Path, "nargs": "?", "help": "a finished build, to look into as well"}))
    job("look", ("--background", {"help": "a JPG, or none"}), ("--behind", {"choices": ("empty", "all"), "help": "only where a game has no picture of its own, or behind every game"}),
        ("--accent", {"help": "the launcher's colour, like #5B8DEF"}), ("--one", {"choices": ("yes", "no"), "help": "that colour for every game too"}), ("--title", {"help": "the name at the top left"}),
        ("--message", {"help": "one line everybody sees"}), ("--link", {"action": "append", "help": 'a button: "Our Discord=https://..."'}), ("--no-links", {"action": "store_true"}),
        ("--plain", {"action": "store_true", "help": "back to how it was made"}), ("--everybody", {"action": "store_true", "help": "the others get it too. Only when the owner said so"}),
        ("--from", {"dest": "given", "type": Path, "help": "all of it in one file, the launcher's own page does that"}), game=False)
    job("add", ("--check", {"action": "store_true"}))
    history = ("--history", {"type": Path})
    fine = ("--fine", {"action": "append", "metavar": "FILE", "help": "the owner looked at this file, and players may have it"})
    job("test", ("folder", {"type": Path}), ("--build", {}), history, fine, ("--testers", {"action": "store_true", "help": "for people you invited to Test, through your own server"}),
        ("--server", {"type": Path, "help": "the finished build of the Test server, when it is a program of its own"}))
    job("official", ("folder", {"type": Path}), ("--number", {}), ("--build", {}), history, fine, ("--server", {"type": Path, "help": "the finished build of the dedicated server, when it is a program of its own"}))
    job("price")
    job("server", ("--name", {}), ("--address", {"default": ""}), ("--asking", {"default": ""}), ("--test", {"action": "store_true", "help": "the one for your Test versions"}))
    job("keeper", ("--test", {"action": "store_true", "help": "the one for your Test versions"}), ("--new", {"action": "store_true", "help": "another key, when the old one got into wrong hands"}))
    job("gate", ("channel", {"choices": ("official", "test")}), ("--build", {}))
    options = parser.parse_args()
    if getattr(options, "game", None):
        options.game = options.game.resolve()
    try:
        if options.job == "setup":
            return setup(options)
        work = {"build": build, "release": release, "look": look, "add": add, "test": bring, "official": bring, "price": price, "server": server, "keeper": keeper, "heard": heard, "list": out, "fingerprint": fingerprint, "gate": gate, "private": private, "new": fresh_game, "check": ready}
        work[options.job](Mine(), options)
    except Wrong as problem:
        raise SystemExit(str(problem)) from None


if __name__ == "__main__":
    main()
