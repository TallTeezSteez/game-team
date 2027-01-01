"""The launcher's own command, the server behind it and playing together. No internet, no money, nothing of this PC's own launcher."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
import urllib.error
import urllib.parse
import urllib.request
import wsgiref.simple_server
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "launcher"
sys.path[:0] = [str(KIT), str(KIT / "service"), str(KIT / "game")]

import itch  # noqa: E402
import keeper  # noqa: E402
import library  # noqa: E402
import people  # noqa: E402
import service  # noqa: E402
import together  # noqa: E402
from definition import Brand, Game, Wrong, money, price, priced  # noqa: E402

BUILD, NEXT = "20260101-120000-0123abc", "20260102-120000-0123abc"
OWNER = "a" * 64
BRAND = {"name": "River Games Launcher", "word": "River", "service": "https://games.example.com", "access": "locked", "price": {"amount": 500, "currency": "usd"}}


def command():
    """launcher/launcher.py. The team/ folder has a launcher.py of its own."""
    plan = importlib.util.spec_from_file_location("the_launcher", KIT / "launcher.py")
    made = importlib.util.module_from_spec(plan)
    plan.loader.exec_module(made)
    return made


PACKER = '''import hashlib, json, sys
from pathlib import Path
stage, game, build, base, out = map(str, sys.argv[1:6])
files = sorted(one for one in Path(stage).rglob("*") if one.is_file())
Path(out).mkdir()
data = b"".join(one.read_bytes() for one in files)
(Path(out) / "pack-1.bin").write_bytes(data)
packs = [f"{base}/pack-1.bin"] + ([line[5:] for line in open(sys.argv[6]).read().splitlines() if line.startswith("pack ")][:1] if len(sys.argv) > 6 and Path(stage, "again.txt").exists() else [])
text = f"river 1\\ngame {game}\\nbuild {build}\\n" + "".join(f"pack {one}\\n" for one in packs) + "".join(f"file {one.stat().st_size} - {one.relative_to(stage).as_posix()}\\n" for one in files) + "end\\n"
(Path(out) / "files.txt").write_bytes(text.encode())
print(json.dumps({"sha256": hashlib.sha256(text.encode()).hexdigest(), "size": len(data), "download": len(data), "fresh": len(data)}))
'''
WEB = """import json, shutil, launcher
from pathlib import Path
root = Path({})
class Web(launcher.Releases):
    def read(self):
        return json.loads((root / "index.json").read_text(encoding="utf-8")) if (root / "index.json").is_file() else {{"format": 1, "games": []}}
    def text(self, address):
        return (root / "/".join(address.split("/")[-2:])).read_text(encoding="utf-8")
    def bring(self, made, game, build, title, notes):
        shutil.copytree(made, root / (game + "-" + build), dirs_exist_ok=True)
    def offer(self, index, title):
        (root / "index.json").write_text(json.dumps(index), encoding="utf-8")
launcher.Releases = Web
"""
CPP = r'''#include "LauncherLink.h"
#include <cstdio>
#include <iostream>
using namespace LauncherLink;
int main(int, char** In)
{
    const std::string Do = In[1];
    if (Do == "write")
    {
        Invite One; One.Letter = In[2][0];
        for (int At = 0; At < 4; ++At) One.Address[size_t(At)] = uint8_t(std::stoi(In[3 + At]));
        One.Port = uint16_t(std::stoi(In[7]));
        for (size_t At = 0; At < 5; ++At) One.Secret[At] = uint8_t(std::stoi(std::string(In[8]).substr(At * 2, 2), nullptr, 16));
        std::cout << Write(One);
    }
    if (Do == "read")
    {
        const Invite One = Read(In[2], In[3][0]);
        if (!One.Wrong.empty()) { std::cout << One.Wrong; return 0; }
        std::printf("%d.%d.%d.%d|%d|", One.Address[0], One.Address[1], One.Address[2], One.Address[3], One.Port);
        for (const uint8_t Part : One.Secret) std::printf("%02x", Part);
    }
    if (Do == "take") std::cout << Take(In[2]);
    if (Do == "answer") std::cout << Answer("town", In[2], "20260101-120000-0123abc", 7777, 2, 8, true, "Long|Pond");
}
'''


class OldKeeper(keeper.Server):
    """How the keeper.py of 1.14.1 finds a version. Servers that were set up with it go on running it until somebody copies a newer one there."""
    def newer(self):
        now = next((one for one in json.loads(keeper.fetch(self.index))["games"] if one["id"] == self.id and one.get("files")), None)
        old = self.current()
        return now if now and not (old and old.build == now["build"] and (self.root / "game" / self.game["exe"]).is_file()) else None

    def at_home(self, address):
        if not address.startswith("{home}/"):
            return address
        near = Path(self.index).parent
        return next((str(there / address[7:]) for there in (near, near.parent) if (there / address[7:]).is_file()), str(near / address[7:]))


class Command(unittest.TestCase):
    """What the owner or their AI types."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.env = {**os.environ, "LAUNCHER_NOTE": str(self.root / "note"), "LAUNCHER_BUILDS": str(self.root / "builds")}
        self.mine, self.home = self.root / "mine", self.root / "shared" / "River"
        (self.root / "shared").mkdir()
        self.web = None

    def typed(self, *words):
        """What a person types, as Python code that uses the made-up packer."""
        return (WEB.format(repr(str(self.web))) if self.web else "") + f"import launcher, sys; launcher.Mine.packer = lambda self: [sys.executable, {str(self.root / 'packer.py')!r}]; sys.argv[1:] = {list(map(str, words))!r}; launcher.main()"

    def run_(self, *words, game=None, wrong=None):
        done = subprocess.run([sys.executable, "-c", self.typed(*words)], cwd=game or self.root, env={**self.env, "PYTHONPATH": str(KIT)}, capture_output=True, text=True, encoding="utf-8")
        if wrong:
            self.assertNotEqual(0, done.returncode, done.stdout)
            self.assertIn(wrong, done.stderr)
            self.assertNotIn("Traceback", done.stderr)
        else:
            self.assertEqual(0, done.returncode, done.stderr)
        return done.stdout

    def setup_(self, *more):
        (self.root / "packer.py").write_text(PACKER)
        return self.run_("setup", "--name", "River Games Launcher", "--folder", self.mine, "--builds", self.root / "shared", "--no-build", *more)

    def game(self, name, **found):
        folder = self.root / name
        (folder / "done").mkdir(parents=True)
        (folder / "done" / f"{name.replace(' ', '')}.exe").write_bytes(name.encode() * 50)
        if found:
            (folder / "launcher.json").write_text(json.dumps({"format": 1, "engine": "other", "exe": f"{name.replace(' ', '')}.exe", "name": name, "id": name.lower().replace(" ", "-"), **found}))
        return folder

    def listed(self, channel="test"):
        return json.loads((self.home / ("index.json" if channel == "test" else "official/index.json")).read_text(encoding="utf-8"))["games"]

    def test_every_new_game_shows_up_by_itself(self):
        self.setup_()
        first, second, third = (self.game(one) for one in ("River Town", "Sky Farm", "Deep Mine"))
        for folder in (first, second, third):
            self.run_("test", "done", game=folder)
        self.assertEqual(["river-town", "sky-farm", "deep-mine"], [one["id"] for one in self.listed()])
        self.assertTrue(all((self.home / one["files"][len("{home}/"):]).is_file() for one in self.listed()))
        before = self.listed()[0]["build"]
        self.run_("test", "done", "--build", "20990101-120000-0123abc", game=first)
        self.assertNotEqual(before, self.listed()[0]["build"])
        self.assertEqual(3, len(self.listed()))
        self.assertTrue(json.loads((self.home / "owner.json").read_text())["key"])
        self.assertNotIn(json.loads((self.home / "owner.json").read_text())["key"], self.run_("list"))

    def test_only_launcher_material_goes_into_a_new_games_public_description(self):
        self.setup_()
        game = self.game("River Town")
        (game / "README.md").write_text("# About\nUnpublished notes.")
        (game / "STORY.md").write_text("Working draft.")
        art = game / "launcher"
        art.mkdir()
        (art / "story.md").write_text("A ferry drifts past.")
        (art / "background.png").write_bytes(b"png")
        (art / "title-screen.jpg").write_bytes(b"\xff\xd8\xff")
        self.run_("official", "done", "--number", "1.0", game=game)
        file = game / "launcher.json"
        fields = json.loads(file.read_text())
        self.assertEqual("launcher/title-screen.jpg", fields["picture"])
        self.assertEqual(["A ferry drifts past."], fields["story"])
        self.assertEqual("A ferry drifts past.", self.listed("official")[0]["about"])
        self.assertNotIn("Working draft", file.read_text())
        fields["story"], fields["line"] = [], ""
        file.write_text(json.dumps(fields))
        self.run_("add", game=game)
        self.assertEqual(fields, json.loads(file.read_text()))

    def test_test_never_becomes_official_by_itself(self):
        self.setup_()
        folder = self.game("River Town")
        self.run_("test", "done", game=folder)
        self.assertEqual([], self.listed("official"))
        self.run_("official", "done", game=folder, wrong="needs its number")
        self.assertEqual([], self.listed("official"))
        self.run_("official", "done", "--number", "1.0", game=folder)
        self.assertEqual("1.0", self.listed("official")[0]["number"])

    def test_looking_changes_nothing(self):
        self.setup_()
        folder = self.game("River Town")
        self.run_("add", "--check", game=folder, wrong="Send its first version")
        (folder / "RiverTown.uproject").write_text("{}")
        self.assertIn("is new", self.run_("add", "--check", game=folder))
        self.assertFalse((folder / "launcher.json").exists() or (self.home / "games.json").exists())

    def test_the_owners_look(self):
        """First on the owner's own PCs, for everybody only as a step of its own, and a new version never brings it along by accident."""
        self.setup_()
        folder = self.game("River Town")
        self.run_("official", "done", "--number", "1.0", game=folder)
        look = lambda channel="test": json.loads((self.home / ("index.json" if channel == "test" else "official/index.json")).read_text(encoding="utf-8")).get("look")
        picture = self.root / "hills.jpg"
        picture.write_bytes(b"\xff\xd8\xff" + b"hills" * 50)
        self.run_("look", "--background", picture, "--accent", "#8DB85A", "--message", "Playtest on Saturday", "--link", "Our Discord=https://example.com/chat")
        self.assertEqual(("#8DB85A", "Playtest on Saturday", [{"name": "Our Discord", "url": "https://example.com/chat"}]), tuple(look()[one] for one in ("accent", "message", "links")))
        self.assertEqual(picture.read_bytes(), (self.home / look()["background"][len("{home}/"):]).read_bytes())
        self.run_("official", "done", "--number", "1.1", "--build", "20990101-120000-0123abc", game=folder)
        self.assertIsNone(look("official"))
        self.run_("look", "--everybody")
        self.assertEqual("Playtest on Saturday", look("official")["message"])
        self.assertTrue((self.home / look("official")["background"][len("{home}/"):]).is_file())
        self.run_("look", "--message", "Only for me")
        self.run_("official", "done", "--number", "1.2", "--build", "20990102-120000-0123abc", game=folder)
        self.run_("test", "done", "--build", "20990103-120000-0123abc", game=folder)
        self.assertEqual(("Only for me", "Playtest on Saturday"), (look()["message"], look("official")["message"]))
        (self.root / "page.json").write_text(json.dumps({"background": "none", "behind": "all", "accent": "", "one": True, "title": "Lake", "message": "", "links": []}))
        self.run_("look", "--from", self.root / "page.json")
        self.assertEqual({"background": "", "behind": "all", "accent": "", "one": True, "title": "Lake", "message": "", "links": []}, look())
        for words, wrong in ((("--link", "Run=file:///C:/x.exe"), "https://"), (("--accent", "blue"), "looks like"), (("--message", "x" * 121), "up to 120"), (("--background", folder / "launcher.json"), "is a JPG")):
            self.run_("look", *words, wrong=wrong)
        self.assertEqual("Lake", look()["title"])
        self.run_("look", "--plain")
        self.assertEqual("", look()["title"])

    def test_the_download_page(self):
        """It says what is there now, and keeps what the owner wrote around it."""
        launcher = command()
        brand = Brand(BRAND)
        index = {"launcher": {"version": "1.3.0"}, "games": [{"id": "town", "name": "River | Town", "line": "A [small] town", "build": BUILD, "number": "1.0", "date": "January 1"}, {"id": "soon", "name": "Not out yet"}]}
        page = launcher.front_page(brand, "you/games", index, "My own words\n")
        self.assertIn("https://github.com/you/games/releases/latest/download/River-Games-Launcher.exe", page)
        self.assertIn("River \\| Town", page)
        self.assertNotIn("Not out yet", page)
        self.assertTrue(page.endswith("My own words\n"))
        index["games"][0]["number"] = "1.1"
        again = launcher.front_page(brand, "you/games", index, "Above\n" + page)
        self.assertTrue(again.startswith("Above\n") and again.endswith("My own words\n") and "1.1" in again and "1.0," not in again)
        self.assertEqual(again, launcher.front_page(brand, "you/games", index, again))

    def test_a_new_game_goes_the_whole_way(self):
        """Prepared, packed, installed, updated, bought, started and taken away again: the same thing an owner can watch."""
        done = subprocess.run([sys.executable, str(KIT / "tests/demo.py"), str(self.root / "demo")], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn("The whole way: all fine", done.stdout)

    def prepared(self, name="Sky Farm", **answers):
        folder = self.root / name
        (folder / "Source" / name.replace(" ", "")).mkdir(parents=True)
        (folder / f"{name.replace(' ', '')}.uproject").write_text("{}")
        (self.root / "answers.json").write_text(json.dumps(answers))
        return folder

    def test_new_keeps_the_story_and_respects_explicit_answers(self):
        self.setup_()
        folder = self.prepared(line="Pick a cloud.")
        (folder / "launcher").mkdir()
        (folder / "launcher/story.md").write_text("An island drifts into view.")
        self.run_("new", "--from", self.root / "answers.json", game=folder)
        fields = json.loads((folder / "launcher.json").read_text())
        self.assertEqual(["An island drifts into view."], fields["story"])
        self.assertEqual("Pick a cloud.", fields["line"])
        self.assertEqual("An island drifts into view.", fields["about"])

    def test_a_new_game_is_prepared_out_of_a_few_answers(self):
        self.setup_("--service", "https://games.example.com", "--access", "locked")
        folder = self.prepared(play="server", most="12", reach="internet", price="4.99")
        (folder / ".gitignore").write_text("Saved/")
        before = sorted(folder.rglob("*"))
        self.assertIn("Nothing was changed", self.run_("new", "--from", self.root / "answers.json", "--check", game=folder))
        self.assertEqual(before, sorted(folder.rglob("*")), "looking changes nothing")
        (folder / "whats-new.txt").write_text("mine")
        self.assertIn("is there, stays:  whats-new.txt", self.run_("new", "--from", self.root / "answers.json", game=folder))
        self.assertEqual("mine", (folder / "whats-new.txt").read_text())
        found = json.loads((folder / "launcher.json").read_text(encoding="utf-8"))
        self.assertEqual(({"server": True, "host": True, "invite": True, "most": 12, "reach": ["internet"], "letter": "S"}, {"amount": 499, "currency": "usd"}), (found["multiplayer"], found["price"]))
        self.assertEqual((7777, 7778, {"port": 7779, "asking": 7780}), tuple(found["server"][one] for one in ("port", "asking", "test")))
        self.assertEqual({"LauncherLink.h", "LauncherGate.h", "LauncherGate.cpp"}, {one.name for one in (folder / "Source/SkyFarm").iterdir()})
        self.assertEqual("Saved/\nLauncherEdition.h\n", (folder / ".gitignore").read_text())
        words = (folder / "launcher/CHECKLIST.md").read_text(encoding="utf-8")
        self.assertTrue(all(one in words for one in ("-JoinServer", "-LauncherServer", "keeper --test", "LauncherMayStart", "4.99 USD", "Nothing is sold by that", "--server <folder of the server's finished build>")))
        self.run_("new", "--from", self.root / "answers.json", game=folder, wrong="has a launcher.json already")

        second = self.prepared("Sun Mill", play="server", most="4", reach="home", test_server="no", server="Long Pond")
        self.run_("new", "--from", self.root / "answers.json", game=second)
        other = json.loads((second / "launcher.json").read_text(encoding="utf-8"))
        self.assertEqual((7787, 7788, "U", "Long Pond"), (other["server"]["port"], other["server"]["asking"], other["multiplayer"]["letter"], other["server"]["name"]), "never the ports and the letter of another game")
        self.assertNotIn("test", other["server"])

    def test_a_solo_game_is_asked_and_told_less(self):
        self.setup_()
        folder = self.prepared("Deep Mine")
        done = subprocess.run([sys.executable, "-c", self.typed("new")], input="\n\nDown there.\n\n\nsolo\n\n\n", cwd=folder, env={**self.env, "PYTHONPATH": str(KIT)}, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertEqual(8, done.stdout.count("> "), done.stdout)
        self.assertEqual([], list((folder / "Source/DeepMine").iterdir()))
        words = (folder / "launcher/CHECKLIST.md").read_text(encoding="utf-8")
        self.assertFalse(any(one in words for one in ("-HostPrivate", "keeper", "LauncherMayStart", "Selling")), words)
        for wrong, why in (({"play": "many"}, "solo, friends or server"), ({"price": "a lot"}, "The price is free"), ({"most": "4"}, "doesn't fit a game that is played solo"), ({"colour": "x"}, "Nobody asked for colour"), ({"id": "deep-mine"}, "already")):
            (self.root / "answers.json").write_text(json.dumps(wrong))
            other = self.root / f"Wrong {next(iter(wrong))}"
            (other / "Source").mkdir(parents=True)
            self.run_("new", "--from", self.root / "answers.json", game=other, wrong=why)
            self.assertFalse((other / "launcher.json").exists())

    def test_what_is_still_open_for_a_game(self):
        self.setup_()
        folder = self.prepared(play="friends", line="Up there.", about="Farm the clouds.")
        self.run_("new", "--from", self.root / "answers.json", game=folder)
        said = self.run_("check", game=folder)
        self.assertTrue(all(one in said for one in ("✓ About this game", "○ Background", "○ What's new has a version in it", "○ A Test version is out")), said)
        self.assertIn("? The game listens to -HostPrivate", said)
        (folder / "Source/SkyFarm/Start.cpp").write_text('FParse::Param(Line, TEXT("HostPrivate"));')
        said = self.run_("check", game=folder)
        self.assertIn("✓ The game listens to -HostPrivate", said)
        self.assertIn("○ The game listens to -JoinInvite", said)
        (folder / "launcher/background.jpg").write_bytes(b"\xff\xd8\xff" + b"x" * 99)
        (folder / "launcher/logo.png").write_bytes(b"\xff\xd8\xff")
        self.run_("add", game=folder, wrong="isn't a PNG inside")
        (folder / "launcher/logo.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 99)
        self.run_("add", game=folder)
        entry = json.loads((self.home / "games.json").read_text(encoding="utf-8"))["games"][0]
        self.assertTrue(all((self.home / "pictures" / entry[one]).is_file() for one in ("picture", "logo")))
        self.assertEqual("Farm the clouds.", entry["about"])

    def test_the_test_server_is_another_world(self):
        self.setup_()
        folder = self.prepared(play="server", server="Long Pond")
        self.run_("new", "--from", self.root / "answers.json", game=folder)
        self.run_("keeper", game=folder)
        said = self.run_("keeper", "--test", game=folder)
        self.run_("server", "--test", "--name", "Long Pond Test", "--address", "mill:7779", "--asking", "mill:7780", game=folder)
        both = [json.loads((self.home / "servers" / one / "server.json").read_text(encoding="utf-8")) for one in ("sky-farm", "sky-farm-test")]
        self.assertEqual(([7777, 7778], [7779, 7780]), tuple([one["port"], one["asking"]] for one in both))
        self.assertEqual((None, True), tuple(one.get("test") for one in both))
        self.assertEqual((str(self.home / "official/index.json"), str(self.home / "index.json")), tuple(one["list"] for one in both))
        held = json.loads((self.home / "owner.json").read_text())["testServers"]["sky-farm"]
        rules = (self.home / "servers/sky-farm-test/saves/Saved/server.txt").read_text(encoding="utf-8")
        self.assertIn("password = " + held["code"], rules)
        self.assertRegex(held["code"], "^test-[0-9a-f]{32}$")
        self.assertNotIn(held["code"], said + self.run_("list"))
        self.assertFalse((self.home / "servers/sky-farm/saves").exists(), "and nothing of it in the Official one")
        everything = "".join(one.read_text(encoding="utf-8") for one in (self.home / "index.json", self.home / "official/index.json"))
        self.assertFalse(any(one in everything for one in (held["code"], "mill:7779", "7779")), "no list knows it")
        self.run_("keeper", "--test", "--new", game=folder)
        self.assertNotEqual(held["code"], json.loads((self.home / "owner.json").read_text())["testServers"]["sky-farm"]["code"])

    def test_the_owners_launcher_never_goes_out(self):
        self.setup_()
        (self.mine / "Saved").mkdir(exist_ok=True)
        exe = self.mine / "Saved/Launcher.exe"
        exe.write_bytes(b"MZ" + "River Games Launcher (Owner)".encode("utf-16-le"))
        self.run_("release", wrong="never goes to anybody else")
        exe.write_bytes(b"MZ" + "River Games Launcher".encode("utf-16-le"))
        self.run_("release")
        out = json.loads((self.home / "official/index.json").read_text(encoding="utf-8"))["launcher"]
        self.assertEqual(hashlib.sha256(exe.read_bytes()).hexdigest(), out["sha256"])
        self.run_("private", "--address", "https://203.0.113.7:8443/library/", "--fingerprint", "0" * 64, wrong="has a name in it")

    def test_plain_answers(self):
        self.run_("list", wrong="There is no launcher on this PC yet")
        self.setup_()
        self.run_("setup", "--word", "Lake", "--no-build", wrong="stays that way")
        folder = self.game("River Town")
        self.run_("test", "nothing-here", game=folder, wrong="There is no folder")
        self.run_("test", "done", "--build", NEXT, game=folder)
        self.run_("test", "done", "--build", BUILD, game=folder, wrong="is newer and already out")
        self.run_("test", "done", "--testers", game=folder, wrong="need your own server")
        self.run_("setup", "--folder", KIT / "mine", "--no-build", wrong="outside this repo")

    def test_letters_and_ports_never_clash(self):
        self.setup_()
        both = {"host": True, "invite": True, "server": True, "most": 8, "reach": ["home"]}
        server = {"exe": "Server.exe", "name": "Long Pond", "port": 7777, "asking": 7778}
        self.run_("test", "done", game=self.game("River Town", multiplayer=both, server=server))
        self.run_("test", "done", game=self.game("River Boat", multiplayer=both, server=server), wrong="belongs to the server of River Town")
        self.run_("test", "done", game=self.game("River Bank", multiplayer={"host": True, "invite": True, "most": 2, "reach": ["home"]}))
        self.assertEqual(2, len({one["letter"] for one in self.listed()}))

    def test_every_pc_of_the_owner_can_send(self):
        """The second PC finds the launcher in the shared folder, and neither forgets the other's games."""
        self.setup_()
        self.run_("test", "done", game=self.game("River Town"))
        self.env.update(LAUNCHER_NOTE=str(self.root / "note-2"), LAUNCHER_BUILDS=str(self.root / "builds-2"))
        self.run_("setup", "--folder", self.root / "mine-2", "--builds", self.root / "shared", "--no-build")
        self.assertEqual((self.mine / "brand.json").read_text(), (self.root / "mine-2/brand.json").read_text())
        folders = [self.game(one) for one in ("Sky Farm", "Deep Mine", "Long Road")]
        threads = [threading.Thread(target=self.run_, args=("test", "done"), kwargs={"game": one}) for one in folders]
        for one in threads:
            one.start()
        for one in threads:
            one.join()
        self.assertEqual(["deep-mine", "long-road", "river-town", "sky-farm"], sorted(one["id"] for one in self.listed()))
        self.assertFalse((self.home / "busy").exists())

    def test_a_server_that_is_a_program_of_its_own(self):
        self.setup_()
        folder = self.game("River Town", multiplayer={"server": True, "most": 8, "reach": ["internet"]}, server={"exe": "Server.exe", "name": "Long Pond", "port": 7777, "asking": 7778})
        self.assertIn("keeps its version", self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder))
        (folder / "server").mkdir()
        self.run_("official", "done", "--number", "1.1", "--build", NEXT, "--server", "server", game=folder, wrong="Server.exe isn't in")
        (folder / "server/Server.exe").write_bytes(b"server")
        self.run_("official", "done", "--number", "1.1", "--build", NEXT, "--server", "server", game=folder)
        self.assertEqual({"id": "river-town", "build": NEXT, "files": "{home}/server/river-town/" + NEXT + "/files.txt"}, {key: value for key, value in self.listed("official")[0]["servers"].items() if key != "sha256"})
        self.run_("keeper", game=folder)
        told = json.loads((self.home / "servers/river-town/server.json").read_text())
        self.assertEqual((str(self.home / "official/index.json"), ["--saves={saves}", "--port={port}", "--asking={asking}"]), (told["list"], told["words"]))
        self.assertFalse((self.home / "servers/river-town/key.txt").exists())

    def world(self, kind):
        """An empty place to publish from. home: the owner's own PCs. public: releases at a pretend GitHub. locked: a real server of the owner's, on this PC."""
        for old in ("shared", "mine", "web", "River Town", "Hill Town"):
            shutil.rmtree(self.root / old, ignore_errors=True)
        (self.root / "shared").mkdir()
        self.web = self.root / "web" if kind == "public" else None
        if kind != "locked":
            return self.setup_(*(["--releases", "you/games"] if kind == "public" else []))
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            port = free.getsockname()[1]
        self.setup_("--service", f"http://127.0.0.1:{port}", "--access", "locked")
        brand, owner = Brand(json.loads((self.home / "brand.json").read_text(encoding="utf-8"))), hashlib.sha256(json.loads((self.home / "owner.json").read_text())["key"].encode()).hexdigest()
        root = self.home / "library"
        root.mkdir(exist_ok=True)
        app = service.Service(library.Library(root, brand, owner, service.payments.Practice()), people.People(root, brand, owner))
        quiet = type("Quiet", (wsgiref.simple_server.WSGIRequestHandler,), {"log_message": lambda *_: None})
        running = wsgiref.simple_server.make_server("127.0.0.1", port, app, handler_class=quiet)
        threading.Thread(target=running.serve_forever, daemon=True).start()
        self.addCleanup(running.server_close)
        self.addCleanup(running.shutdown)

    def town(self, name, exe, port, test=True):
        own = {"exe": exe, "name": "Pond", "port": port, "asking": port + 1, **({"test": {"port": port + 2, "asking": port + 3}} if test else {})}
        return self.game(name, server=own, multiplayer={"server": True, "most": 8, "reach": ["internet"]})

    def send(self, folder, day, *more, test=False):
        return self.run_("test" if test else "official", "done", "--build", f"202601{day:02}-120000-0123abc", *(() if test else ("--number", f"1.{day}")), *more, game=folder)

    def keep(self, folder, test=False):
        self.run_("keeper", *(["--test"] if test else []), game=folder)

    def told(self, folder, test=False):
        return self.home / "servers" / (folder.name.lower().replace(" ", "-") + ("-test" if test else "")) / "server.json"

    def installs(self, folder, test=False, far=False, kind=keeper.Server, between=lambda: None):
        """The day of the version a brand-new server really installs, with keeper.py itself. far: a server that can't see the owner's folder.
        between: what happens after it read the list and before it gets the files."""
        told = json.loads(self.told(folder, test).read_text(encoding="utf-8"))
        def fetch(address, first=0, count=0):
            if address.startswith("https://"):
                return (self.web / re.sub(r"^https://(raw\.githubusercontent\.com/you/games/main|github\.com/you/games/releases/download)/", "", address)).read_bytes()
            self.assertFalse(far, address)
            return Path(address).read_bytes()
        with tempfile.TemporaryDirectory() as temp, unittest.mock.patch.object(keeper, "fetch", fetch), unittest.mock.patch.object(keeper, "say", lambda _: None):
            one = kind(told, Path(temp))
            one.prepare(one.newer())
            self.assertTrue((Path(temp) / "next" / told["exe"]).is_file())
            made = keeper.Version((Path(temp) / "next.txt").read_text(encoding="utf-8"))
            between()
            for pack in made.packs:
                fetch(one.at_home(pack))
            return int(made.build[6:8])

    KINDS = (("home", True), ("home", False), ("public", False), ("locked", False))

    def test_a_server_keeps_its_last_version_until_there_is_a_new_one(self):
        """First it comes inside the game, then the game goes on alone, then the server gets finished builds of its own, then it comes inside again."""
        for kind, test in self.KINDS:
            with self.subTest(kind=kind, test=test):
                self.world(kind)
                folder = self.town("River Town", "Server.exe", 7700)
                inside, day = folder / "done/Server.exe", lambda **more: self.installs(folder, test, **more)
                self.keep(folder, test)
                first = json.loads(self.told(folder, test).read_text())["list"]
                inside.write_bytes(b"server")
                self.send(folder, 1, test=test)
                self.assertEqual(1, day())
                inside.unlink()
                for one in range(2, 6):
                    said = self.send(folder, one, test=test)
                    self.assertIn("keeps its version", said)
                    self.assertNotIn("once more", said)
                    self.assertEqual(1, day(far=kind == "public"), "the game goes on alone, and the server is still there")
                self.keep(folder, test)
                self.assertEqual((1, first), (day(), json.loads(self.told(folder, test).read_text())["list"]))
                if kind == "home":
                    place = self.home / ("" if test else "official") / "river-town"
                    self.assertEqual(["20260101", "20260104", "20260105"], sorted(one.name[:8] for one in place.iterdir()), "what nobody needs is gone")
                (folder / "server").mkdir()
                (folder / "server/Server.exe").write_bytes(b"newer server")
                self.assertEqual(kind == "public", "once more" in self.send(folder, 6, "--server", "server", test=test), "only a public list can't name a file in the owner's folder")
                self.keep(folder, test)
                self.assertEqual(6, day())
                self.send(folder, 7, test=test)
                self.send(folder, 8, test=test)
                self.keep(folder, test)
                self.assertEqual(6, day())
                inside.write_bytes(b"server again")
                self.assertEqual(kind == "public", "once more" in self.send(folder, 9, test=test))
                self.assertEqual(9, day())
                self.keep(folder, test)
                self.assertEqual((9, first), (day(far=kind == "public"), json.loads(self.told(folder, test).read_text())["list"]), "back at the address it began with")
                if kind == "public":
                    self.assertNotIn("{home}", (self.web / "index.json").read_text(encoding="utf-8"))

    def test_a_server_from_before_1_15_is_told_apart(self):
        """The keeper.py of 1.14.1 doesn't know the word "servers" in a list. As long as the owner's copy is that one, publishing says what to do."""
        for kind in ("home", "public"):
            with self.subTest(kind=kind):
                self.world(kind)
                folder = self.town("River Town", "Server.exe", 7700)
                (folder / "server").mkdir()
                for one in ("done", "server"):
                    (folder / one / "Server.exe").write_bytes(b"server")
                self.keep(folder)
                file = self.told(folder).with_name("keeper.py")
                file.write_text("# as 1.14.1 made it\n", encoding="utf-8")
                self.assertIn("gets it by itself", self.send(folder, 1))
                self.assertEqual(1, self.installs(folder, kind=OldKeeper), "the server inside the game is no trouble")
                (folder / "done/Server.exe").unlink()
                told = self.told(folder).read_text(encoding="utf-8")
                for day, more in ((2, ()), (3, ("--server", "server"))):
                    said = self.send(folder, day, *more)
                    self.assertIn("once more, copy keeper.py", said)
                    self.assertNotIn("gets it by itself", said)
                    with self.assertRaisesRegex(ValueError, "no server in it"):
                        self.installs(folder, kind=OldKeeper)
                    if kind == "home":
                        self.told(folder).write_text(json.dumps({**json.loads(told), "list": "/mnt/games/official/index.json"}))  # the server sees the folder under a name of its own
                        self.assertIn("copy keeper.py from", self.send(folder, day, *more))
                        self.told(folder).write_text(told, encoding="utf-8")
                self.keep(folder)
                self.assertEqual(3, self.installs(folder))
                self.assertIn("gets it by itself", self.send(folder, 4, "--server", "server"))
                self.assertEqual(4, self.installs(folder))

    def test_the_name_of_a_folder_says_nothing_about_its_list(self):
        """The owner's server knows the shared folder under names of its own. An old keeper.py is told apart by what is in the list, not by what it's called."""
        def alias(name, of):
            name.parent.mkdir(exist_ok=True)
            if os.name == "nt":
                __import__("_winapi").CreateJunction(str(of), str(name))
                self.addCleanup(os.rmdir, name)
            else:
                name.symlink_to(of, target_is_directory=True)
        self.world("home")
        folder = self.town("River Town", "Server.exe", 7700)
        (folder / "server").mkdir()
        for one in ("done", "server"):
            (folder / one / "Server.exe").write_bytes(b"server")
        self.keep(folder)
        file = self.told(folder)
        reads = lambda where: file.write_text(json.dumps({**json.loads(file.read_text(encoding="utf-8")), "list": str(where)}), encoding="utf-8")
        file.with_name("keeper.py").write_text("# as 1.14.1 made it\n", encoding="utf-8")
        self.send(folder, 1)
        (folder / "done/Server.exe").unlink()
        # the game's own list, in a folder called server
        for name in ("server", "official"):
            alias(self.root / "mnt" / name, self.home / "official")
        reads(self.root / "mnt/server/index.json")
        said = self.send(folder, 2, "--server", "server")
        self.assertIn("doesn't find its version yet", said)
        self.assertNotIn("by itself", said)
        with self.assertRaisesRegex(ValueError, "no server in it"):
            self.installs(folder, kind=OldKeeper)
        # the list for servers, as 1.14.1 filled it, under another name
        held = self.listed("official")[0]["servers"]
        (self.home / "server/index.json").write_text(json.dumps({"format": 1, "games": [held]}))
        alias(self.root / "far/dedicated", self.home / "server")
        alias(self.root / "far/server", self.home / "server")
        reads(self.root / "far/dedicated/index.json")
        self.assertIn("gets it by itself", self.send(folder, 3, "--server", "server"))
        self.assertEqual(3, self.installs(folder, kind=OldKeeper))
        (folder / "done/Server.exe").write_bytes(b"server")
        self.assertIn("gets it by itself", self.send(folder, 4))
        (folder / "done/Server.exe").unlink()
        self.assertNotIn("once more", self.send(folder, 5))
        self.assertEqual(4, self.installs(folder, kind=OldKeeper), "it goes on without any change")
        # names only the server knows, whatever they are called: nobody can look, so it doesn't promise anything
        for where in ("/nowhere/server/index.json", "/nowhere/dedicated/index.json", "Z:\\server\\index.json", "https://games.example.org/index.json"):
            reads(where)
            said = self.send(folder, 6, "--server", "server")
            self.assertIn("may not find its version", said)
            self.assertNotIn("by itself", said)
        # with the keeper.py of today all of them are fine
        self.keep(folder)
        for where in (self.root / "mnt/server/index.json", self.root / "far/dedicated/index.json", "/nowhere/server/index.json"):
            reads(where)
            self.assertIn("gets it by itself", self.send(folder, 7, "--server", "server"))
        reads(self.root / "mnt/server/index.json")
        self.assertEqual(7, self.installs(folder))
        # a list of the owner's own that doesn't have this game
        (self.root / "mine.json").write_text('{"format": 1, "games": []}')
        reads(self.root / "mine.json")
        self.assertIn("its version isn't in there", self.send(folder, 8, "--server", "server"))

    def test_a_server_in_the_middle_of_a_download_gets_all_of_it(self):
        """The next release comes while it is still downloading. Later on the files go."""
        for test in (True, False):
            with self.subTest(test=test):
                self.world("home")
                folder = self.town("River Town", "Server.exe", 7700)
                self.keep(folder, test)
                first = self.home / ("" if test else "official") / "river-town/20260101-120000-0123abc"
                (folder / "server").mkdir()
                inside, beside, again = folder / "done/Server.exe", folder / "server/Server.exe", folder / "server/again.txt"
                inside.write_bytes(b"server")
                beside.write_bytes(b"server")
                self.send(folder, 1, test=test)
                inside.unlink()
                for day in (2, 3, 4):
                    self.send(folder, day, test=test)
                again.write_text("takes pieces from the version before it")
                self.assertEqual(1, self.installs(folder, test, between=lambda: self.send(folder, 5, "--server", "server", test=test)))
                again.unlink()
                self.assertEqual(5, self.installs(folder, test, between=lambda: self.send(folder, 6, "--server", "server", test=test)), "it takes pieces from the first version of the game")
                self.assertTrue(first.exists())
                for day in (7, 8):
                    self.send(folder, day, "--server", "server", test=test)
                self.assertFalse(first.exists(), "nobody needs it any more")
                self.assertEqual(8, self.installs(folder, test))

    def test_a_list_from_before_1_15_still_finds_its_server(self):
        """Such a list doesn't say which version has the server in it, and one with a build of its own stood only in the list for servers."""
        for kind in ("home", "public"):
            for apart in (False, True):
                with self.subTest(kind=kind, apart=apart):
                    self.world(kind)
                    folder = self.town("River Town", "Server.exe", 7700)
                    (folder / "server").mkdir()
                    (folder / "server/Server.exe").write_bytes(b"server")
                    if not apart:
                        (folder / "done/Server.exe").write_bytes(b"server")
                    self.send(folder, 1, *(["--server", "server"] if apart else []))
                    (folder / "done/Server.exe").unlink(missing_ok=True)
                    file = (self.web or self.home / "official") / "index.json"
                    held = json.loads(file.read_text(encoding="utf-8"))
                    servers = held["games"][0].pop("servers", None)
                    file.write_text(json.dumps(held))
                    if apart and kind == "home":
                        (self.home / "server/index.json").write_text(json.dumps({"format": 1, "games": [servers]}))
                    self.keep(folder)
                    self.assertEqual(1, self.installs(folder))
                    self.send(folder, 2)
                    self.assertEqual(1, self.installs(folder))
                    self.keep(folder)
                    self.assertEqual(1, self.installs(folder, far=kind == "public" and not apart))

    def test_one_games_server_never_depends_on_another_game(self):
        """River Town's server is the game itself, Hill Town's a program of its own. Whatever happens to one, the other finds its versions."""
        for kind, test in self.KINDS:
            with self.subTest(kind=kind, test=test):
                self.world(kind)
                river, hill = self.town("River Town", "RiverTown.exe", 7700), self.town("Hill Town", "Server.exe", 7800)
                days = lambda: (self.installs(river, test, far=kind == "public"), self.installs(hill, test))
                (hill / "done/Server.exe").write_bytes(b"server")
                self.send(river, 1, test=test)
                self.keep(river, test)
                first = json.loads(self.told(river, test).read_text())["list"]
                self.send(hill, 1, test=test)
                self.keep(hill, test)
                self.keep(river, test)
                self.assertEqual((1, 1), days())
                self.assertNotIn("once more", self.send(river, 2, test=test))
                self.assertEqual((2, 1), days())
                (hill / "server").mkdir()
                (hill / "server/Server.exe").write_bytes(b"newer server")
                self.send(hill, 2, "--server", "server", test=test)
                self.keep(hill, test)
                self.keep(river, test)
                self.assertEqual((2, 2), days())
                self.assertEqual(first, json.loads(self.told(river, test).read_text())["list"])
                # a server.json that already points at the wrong place: publishing says so, and keeper puts it right. An address of the owner's own stays
                file = self.told(river, test)
                held = json.loads(file.read_text())
                file.write_text(json.dumps({**held, "list": str(self.home / ("index.json" if kind == "locked" else "server/index.json"))}))
                self.assertIn("once more", self.send(river, 3, test=test))
                self.keep(river, test)
                self.assertEqual((3, 2), days())
                file.write_text(json.dumps({**held, "list": "/mnt/games/index.json"}))
                self.assertNotIn("once more", self.send(river, 4, test=test))
                self.keep(river, test)
                self.assertEqual("/mnt/games/index.json", json.loads(file.read_text())["list"])

    def test_a_build_for_a_private_network_can_come_out(self):
        """gate builds the private server's fingerprint into it. That is no key, and everything else in the owner's file still stops it."""
        self.setup_("--service", "https://games.example.com", "--access", "locked")
        folder, exe = self.game("River Town"), "RiverTown/Binaries/Win64/RiverTown-Win64-Shipping.exe"
        (folder / "launcher.json").write_text(json.dumps({"format": 1, "id": "river-town", "name": "River Town", "module": "RiverTown"}))
        (folder / "done" / exe).parent.mkdir(parents=True)
        (folder / "done/RiverTown.exe").unlink()
        self.run_("fingerprint")
        file, pin = self.home / "owner.json", "5" * 64
        held = {**json.loads(file.read_text()), "libraryPin": pin, "privateLibrary": "https://server.example.ts.net:8443/library/"}
        file.write_text(json.dumps(held))
        built = lambda build, *more: (folder / "done" / exe).write_bytes(b"MZ" + b"\0\0".join(one.encode("utf-16-le") for one in (Brand(BRAND).start_path("river-town", "official", build), pin, *more, "")))
        for key in (held["key"], held["privateLibrary"]):
            built(BUILD, key)
            self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder, wrong="own key or a code of the owner")
        built(BUILD)
        self.assertIn("is out", self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder))

    def test_a_locked_library_lies_apart(self):
        self.setup_("--service", "https://games.example.com", "--access", "locked")
        folder = self.game("River Town", price={"amount": 500, "currency": "usd"}, test_exe="Testing.exe")
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder)
        self.run_("test", "done", "--testers", "--build", BUILD, game=folder)
        shelf = self.home / "library"
        self.assertEqual("private/official/river-town/" + BUILD + "/files.txt", json.loads((shelf / "official/index.json").read_text())["games"][0]["files"])
        self.assertEqual("RiverTown.exe", json.loads((shelf / "test/index.json").read_text())["games"][0]["exe"])
        self.run_("official", "done", "--number", "1.1", "--build", BUILD, game=folder, wrong="another build name")
        self.assertIn("LIBRARY_OWNER_HASH=", self.run_("fingerprint"))

    def test_a_price_changes_only_when_somebody_says_so(self):
        """A Test build, a new look, a new launcher, another game or a new version: what is out keeps its price and how it starts."""
        self.setup_("--service", "https://games.example.com", "--access", "locked")
        there = lambda: json.loads((self.home / "library/official/index.json").read_text(encoding="utf-8"))["games"]
        folder = self.game("River Town", price={"amount": 500, "currency": "usd"})
        self.assertIn("5.00 USD", self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder))
        first = there()[0]
        told = {**json.loads((folder / "launcher.json").read_text()), "price": {"amount": 0, "currency": "usd"}, "words": '--saves "{saves}" --new', "line": "Not for everybody yet"}
        (folder / "launcher.json").write_text(json.dumps(told))
        self.run_("test", "done", "--build", BUILD, game=folder)
        self.assertEqual({"amount": 0, "currency": "usd"}, self.listed()[0]["price"])
        self.run_("look", "--message", "Hello", "--everybody")
        self.assertEqual([first], there())
        self.run_("official", "done", "--number", "0.1", "--build", BUILD, game=self.game("Sky Farm"))
        self.assertEqual(first, there()[0])
        self.assertIn("launcher.py price changes it", self.run_("official", "done", "--number", "1.1", "--build", NEXT, game=folder))
        self.assertEqual((500, "Not for everybody yet"), (there()[0]["price"]["amount"], there()[0]["line"]))
        self.assertIn("before it was 5.00 USD", self.run_("price", game=folder))
        self.assertEqual((0, NEXT), (there()[0]["price"]["amount"], there()[0]["build"]))

    def test_where_a_game_is_sold_changes_only_when_somebody_says_so(self):
        self.setup_("--service", "https://games.example.com", "--access", "locked")
        there = lambda: json.loads((self.home / "library/official/index.json").read_text(encoding="utf-8"))["games"][0]
        page, five = {"page": "https://river.itch.io/river-town", "id": 7}, {"amount": 500, "currency": "usd"}
        folder = self.game("River Town", price=five)
        tell = lambda **more: (folder / "launcher.json").write_text(json.dumps({**{key: value for key, value in json.loads((folder / "launcher.json").read_text()).items() if key != "itch"}, **more}))
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder)
        tell(itch=page)
        self.run_("official", "done", "--number", "1.1", "--build", NEXT, game=folder)
        self.assertNotIn("itch", there())
        self.assertIn("sold on https://river.itch.io/river-town", self.run_("price", game=folder))
        self.assertEqual((page, five, NEXT), (there()["itch"], there()["price"], there()["build"]))
        tell()
        self.run_("official", "done", "--number", "1.2", "--build", "20260401-181500-0123abc", game=folder)
        self.assertEqual(page, there()["itch"])
        self.assertIn("Careful", self.run_("price", game=folder))
        self.assertNotIn("itch", there())
        first = self.game("Sky Farm", price=five, itch=page)
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=first)
        self.assertEqual(page, next(one for one in json.loads((self.home / "library/official/index.json").read_text(encoding="utf-8"))["games"] if one["id"] == "sky-farm")["itch"])
        third = self.game("Third Game", price=five)
        plain = json.loads((third / "launcher.json").read_text())
        for same in (page, {**page, "id": 8}, {**page, "page": "https://river.itch.io/other"}):  # copied from the other game
            tell(itch=same)
            self.run_("price", game=folder, wrong="one purchase would open both")
            (third / "launcher.json").write_text(json.dumps({**plain, "itch": same}))
            self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=third, wrong="one purchase would open both")
        self.assertNotIn("itch", there())
        tell(itch={"page": "https://river.itch.io/river-town-2", "id": 8})
        self.run_("price", game=folder)

    def test_a_game_with_a_price_is_never_given_away(self):
        """While the games are open to everybody nobody could pay, so it doesn't go out at all."""
        self.setup_()
        folder, file = self.game("River Town", price={"amount": 500, "currency": "usd"}), self.home / "official/index.json"
        told = json.loads((folder / "launcher.json").read_text())
        price = lambda amount: (folder / "launcher.json").write_text(json.dumps({**told, "price": {"amount": amount, "currency": "usd"}}))
        self.run_("test", "done", "--build", BUILD, game=folder)
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder, wrong="costs 5.00 USD, and this would give the whole game to everybody for free")
        self.assertFalse(file.exists() and self.listed("official") or (self.home / "official/river-town").exists())
        price(0)
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder)
        price(500)
        self.run_("price", game=folder, wrong="nobody could pay the 5.00 USD")
        price(0)
        old = json.loads(file.read_text())  # one that came out before there was this rule
        old["games"][0]["price"] = {"amount": 500, "currency": "usd"}
        file.write_text(json.dumps(old))
        self.run_("official", "done", "--number", "1.1", "--build", NEXT, game=folder, wrong="then launcher.py price")
        self.assertIn("before it was 5.00 USD", self.run_("price", game=folder))
        self.run_("official", "done", "--number", "1.1", "--build", NEXT, game=folder)

    def test_a_test_version_never_shares_its_saves(self):
        self.setup_()
        folder = self.game("River Town", words="--quick", saves={"folder": "RiverTown", "parts": ["*.sav"]})
        self.run_("test", "done", "--build", BUILD, game=folder, wrong="would write into the saves of the Official one")
        self.assertFalse((self.home / "index.json").exists() and self.listed())
        told = json.loads((folder / "launcher.json").read_text())
        for name, wrong in (("rivertown", "another one than 'folder'"), ("RiverTownTest", None)):
            (folder / "launcher.json").write_text(json.dumps({**told, "saves": {**told["saves"], "test": name}}))
            self.run_("test", "done", "--build", BUILD, game=folder, wrong=wrong)
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder)
        self.assertEqual(("RiverTown", "RiverTownTest"), (self.listed("official")[0]["saves"], self.listed()[0]["saves"]))

    def test_a_test_server_that_is_a_program_of_its_own(self):
        self.setup_()
        folder = self.game("River Town", multiplayer={"server": True, "most": 8, "reach": ["internet"]}, server={"exe": "Server.exe", "name": "Long Pond", "port": 7777, "asking": 7778, "test": {"port": 7779, "asking": 7780}})
        self.assertIn("Long Pond Test keeps its version", self.run_("test", "done", "--build", BUILD, game=folder))
        self.assertIn("--server", self.run_("keeper", "--test", game=folder))
        told = json.loads((self.home / "servers/river-town-test/server.json").read_text())
        self.assertEqual(str(self.home / "index.json"), told["list"])
        (folder / "server/WindowsServer").mkdir(parents=True)
        (folder / "server/WindowsServer/Server.exe").write_bytes(b"server")
        self.assertIn("Long Pond Test gets it by itself", self.run_("test", "done", "--build", NEXT, "--server", "server", game=folder))
        there = lambda: self.listed()[0]["servers"]
        self.assertEqual((NEXT, "{home}/server-test/river-town/" + NEXT + "/files.txt"), (there()["build"], there()["files"]))
        self.assertIn("Server.exe", (self.home / "server-test/river-town" / NEXT / "files.txt").read_text())
        self.assertFalse((self.home / "server").exists(), "the Official server hears nothing of it")
        (folder / "done/Server.exe").write_bytes(b"server")
        self.run_("test", "done", "--build", "20260103-120000-0123abc", game=folder)
        self.assertEqual("{home}/river-town/20260103-120000-0123abc/files.txt", there()["files"], "it came along inside the game")

    def test_a_test_version_in_the_middle_of_a_release_changes_nothing_in_it(self):
        """The first Official version is being packed, and another window sends a Test version that is free, with another line and other start words."""
        for more in (("--service", "https://games.example.com", "--access", "locked"), ()):
            with self.subTest(more=more):
                shutil.rmtree(self.root / "shared")
                (self.root / "shared").mkdir()
                for old in ("mine", "River Town"):
                    shutil.rmtree(self.root / old, ignore_errors=True)
                self.setup_(*more)
                cost, other = (500, 0) if more else (0, 500)  # a game with a price needs the locked library
                folder = self.game("River Town", price={"amount": cost, "currency": "usd"}, line="For everybody")
                told = {**json.loads((folder / "launcher.json").read_text()), "price": {"amount": other, "currency": "usd"}, "line": "Only a test", "words": '--saves "{saves}" --trying'}
                note = self.root / "shared" / "begun"
                (self.root / "packer.py").write_text(f"""import pathlib, subprocess, sys
if not pathlib.Path({str(note)!r}).exists():
    pathlib.Path({str(note)!r}).touch()
    pathlib.Path({str(folder / 'launcher.json')!r}).write_text({json.dumps(told)!r})
    code = {self.typed('test', 'done', '--build', NEXT)!r}
    subprocess.run([sys.executable, "-c", code], cwd={str(folder)!r}, check=True, stdout=subprocess.DEVNULL)
""" + PACKER)
                self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder)
                self.assertTrue(note.exists())
                there = json.loads((self.home / ("library/official" if more else "official") / "index.json").read_text(encoding="utf-8"))["games"][0]
                self.assertEqual((cost, "For everybody", '--saves "{saves}"'), (there["price"]["amount"], there["line"], there["play"]))
                self.assertEqual((other, "Only a test"), (self.listed()[0]["price"]["amount"], self.listed()[0]["line"]))

    def test_an_older_version_never_replaces_a_newer_one_that_came_out_meanwhile(self):
        self.setup_()
        folder, note = self.game("River Town"), self.root / "shared" / "begun"
        (self.root / "packer.py").write_text(f"""import pathlib, subprocess, sys
if not pathlib.Path({str(note)!r}).exists():
    pathlib.Path({str(note)!r}).touch()
    code = {self.typed('official', 'done', '--number', '1.1', '--build', NEXT)!r}
    subprocess.run([sys.executable, "-c", code], cwd={str(folder)!r}, check=True, stdout=subprocess.DEVNULL)
""" + PACKER)
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder, wrong="came out meanwhile")
        self.assertEqual("1.1", self.listed("official")[0]["number"])

    def test_the_dedicated_server_stays_with_the_newer_version_too(self):
        """1.0 is being packed, first the game and then its server, and 1.1 comes out in the middle of either."""
        self.setup_()
        folder = self.game("River Town", multiplayer={"server": True, "most": 8, "reach": ["internet"]}, server={"exe": "Server.exe", "name": "Long Pond", "port": 7777, "asking": 7778})
        (folder / "server").mkdir()
        (folder / "server/Server.exe").write_bytes(b"server")
        for turn, (old, new, number) in enumerate(((BUILD, NEXT, 1), ("20260103-120000-0123abc", "20260104-120000-0123abc", 3)), 1):
            count = self.root / "shared" / f"packed-{number}"
            (self.root / "packer.py").write_text(f"""import pathlib, subprocess, sys
count = pathlib.Path({str(count)!r})
count.write_text(count.read_text() + "x" if count.exists() else "x")
if len(count.read_text()) == {turn}:
    code = {self.typed("official", "done", "--number", f"1.{number}", "--build", new, "--server", "server")!r}
    subprocess.run([sys.executable, "-c", code], cwd={str(folder)!r}, check=True, stdout=subprocess.DEVNULL)
""" + PACKER)
            self.run_("official", "done", "--number", f"1.{number - 1}", "--build", old, "--server", "server", game=folder, wrong="came out meanwhile")
            servers = [one["servers"] for one in self.listed("official")]
            self.assertEqual((new, new), (self.listed("official")[0]["build"], servers[0]["build"]))

    def test_two_releases_with_one_name_never_mix(self):
        """Another window sends other files as the same version while the first is being packed. It is turned away, and the first is whole."""
        for more in ((), ("--service", "https://games.example.com", "--access", "locked")):
            with self.subTest(more=more):
                shutil.rmtree(self.root / "shared")
                (self.root / "shared").mkdir()
                for old in ("mine", "River Town", "said"):
                    shutil.rmtree(self.root / old, ignore_errors=True)
                self.setup_(*more)
                folder, said = self.game("River Town"), self.root / "shared" / "said"
                (self.root / "packer.py").write_text(f"""import pathlib, subprocess, sys
said = pathlib.Path({str(said)!r})
if not said.exists():
    said.touch()
    code = {self.typed("official", "done", "--number", "1.0", "--build", BUILD)!r}
    said.write_text(subprocess.run([sys.executable, "-c", code], cwd={str(folder)!r}, capture_output=True, text=True).stderr)
""" + PACKER)
                self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder)
                self.assertIn("is being sent right now by another window", said.read_text())
                self.assertNotIn("Traceback", said.read_text())
                place = self.home / ("library/official" if more else "official")
                entry = json.loads((place / "index.json").read_text(encoding="utf-8"))["games"][0]
                self.assertEqual(entry["sha256"], hashlib.sha256((place / "river-town" / BUILD / "files.txt").read_bytes()).hexdigest())

    def test_an_interrupted_release_leaves_game_and_server_together_and_can_be_sent_again(self):
        """The list for the servers, then the game's own, can't be written. A folder with the name of its first draft stands in the way."""
        for more in ((), ("--service", "https://games.example.com", "--access", "locked")):
            with self.subTest(more=more):
                shutil.rmtree(self.root / "shared")
                (self.root / "shared").mkdir()
                for old in ("mine", "River Town"):
                    shutil.rmtree(self.root / old, ignore_errors=True)
                self.setup_(*more)
                folder = self.game("River Town", multiplayer={"server": True, "most": 8, "reach": ["internet"]}, server={"exe": "Server.exe", "name": "Long Pond", "port": 7777, "asking": 7778})
                (folder / "server").mkdir()
                (folder / "server/Server.exe").write_bytes(b"server")
                lists = [self.home / "server", self.home / "library/official"] if more else [self.home / "official"]
                out = lambda: [json.loads((one / "index.json").read_text(encoding="utf-8"))["games"][0]["build"] for one in lists]
                send = lambda number, build, **wrong: self.run_("official", "done", "--number", number, "--build", build, "--server", "server", game=folder, **wrong)
                send("1.0", BUILD)
                for place in lists:
                    (place / "index.part").mkdir()
                    send("1.1", NEXT, wrong="run the same command once more")
                    self.assertEqual([BUILD] * len(lists), out())
                    (place / "index.part").rmdir()
                send("1.1", NEXT)
                self.assertEqual([NEXT] * len(lists), out())
                if not more:
                    self.assertEqual(NEXT, self.listed("official")[0]["servers"]["build"])

    def test_nothing_private_goes_into_a_version(self):
        self.setup_()
        folder = self.game("River Town")
        done, own = folder / "done", json.loads((self.home / "owner.json").read_text())["key"]
        send = lambda *more, **wrong: self.run_("official", "done", "--number", "1.0", "--build", BUILD, *more, game=folder, **wrong)
        key = "rk_" + "live_" + "a1b2c3d4e5f6"
        for name, text in ((".env", "A=1"), ("owner.json", '{"key": "made-up", "code": "made-up"}'), ("Data/.env.live", "A=1"), (".git/config", "[core]"), ("settings.json", '{"api_key": 12345}'), ("server.ini", "Password=swordfish"), ("a.ini", "password=$ecret"), ("b.ini", "API_KEY=123"), ("Data/c.dat", "token: 7"), ("d.cfg", "url=https://sam:$ecret@host/x"),
                           ("readme.txt", "Stripe: " + key), ("Data/level.dat", "x" + own), ("play.js", 'const apiKey = "abc12345x"'), ("tool.py", 'API_KEY: str = "DemoCredentialsAbc123"'), ("start.ps1", 'tool.exe --password "TestOnly_Example123!"'), ("e.json", '{"password": "\\"Swordfish"}'), ("codes.csv", "riv-" + "0a" * 16), ("a.pem", "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBg\n")):
            file = done / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text)
            said = subprocess.run([sys.executable, str(KIT / "launcher.py"), "official", "done", "--number", "1.0", "--build", BUILD], cwd=folder, env=self.env, capture_output=True, text=True, encoding="utf-8").stderr
            self.assertIn(name, said)
            self.assertIn("Nothing was sent", said)
            self.assertNotIn(own, said)
            file.unlink()
        for how in ("utf-16", "utf-16-le", "utf-16-be", "utf-8-sig"):
            (done / "client.ini").write_bytes("[Client]\r\nPassword=Swordfish\r\n".encode(how))
            send(wrong="client.ini seems to hold a password")
        (done / "client.ini").unlink()
        (done / "RiverTown.exe").write_bytes(b"MZ\0" + own.encode("utf-16-le"))  # as a program for Windows keeps its words
        send(wrong="RiverTown.exe holds the launcher's own key")
        (done / "RiverTown.exe").write_bytes(b"MZ")
        self.assertEqual([], self.listed("official"))
        self.assertFalse((self.home / "official/river-town").exists())
        # What a game may well have. And what only sounds like a secret goes along once the owner looked at it, a real key never
        for name, text in (("Data/keys.json", '{"key": "barn", "keyframes": 12}'), ("cacert.pem", "-----BEGIN CERTIFICATE-----\nMIID\n"), ("strings.json", '{"door": "Say the password: please"}'), ("lib.js", "input.password = value; token = next()")):
            (done / name).parent.mkdir(exist_ok=True)
            (done / name).write_text(text)
        (done / "story.json").write_text('{"password": "swordfish"}')
        (done / "note.txt").write_text(key)
        send("--fine", "story.json", "--fine", "note.txt", wrong="note.txt holds a key")
        (done / "note.txt").unlink()
        self.assertIn("nobody else may get it", self.run_("test", "done", "--build", BUILD, game=folder))
        send("--fine", "story.json", wrong="strings.json seems")
        send("--fine", "st*.json")
        self.assertEqual(1, len(self.listed("official")))

    def test_nothing_private_goes_into_a_server_or_whats_new(self):
        self.setup_()
        folder = self.game("River Town", multiplayer={"server": True, "most": 8, "reach": ["internet"]}, server={"exe": "Server.exe", "name": "Long Pond", "port": 7777, "asking": 7778})
        (folder / "server").mkdir()
        (folder / "server/Server.exe").write_bytes(b"server")
        (folder / "server/.env").write_text("A=1")
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, "--server", "server", game=folder, wrong=".env is a file for keys")
        (folder / "server/.env").unlink()
        (folder / "whats-new.txt").write_text(f"== {BUILD}\nNew | whsec_" + "a" * 20)
        self.run_("official", "done", "--number", "1.0", "--build", BUILD, "--server", "server", game=folder, wrong="what's new")
        self.assertEqual([], self.listed("official"))

    def test_only_a_name_goes_on_the_list(self):
        self.setup_()
        folder = self.game("River Town", multiplayer={"server": True, "most": 8, "reach": ["internet"]}, server={"exe": "S.exe", "name": "Long Pond", "port": 7777, "asking": 7778})
        self.run_("official", "done", "--number", "1.0", game=folder)
        self.run_("server", "--name", "Long Pond", "--address", "203.0.113.7:7777", game=folder, wrong="Only a name")
        self.run_("server", "--name", "Long Pond", "--address", "play.example.com:7777", "--asking", "play.example.com:7778", game=folder)
        self.run_("official", "done", "--number", "1.1", "--build", "20990101-120000-0123abc", game=folder)
        self.assertEqual("play.example.com:7777", self.listed("official")[0]["server"]["address"])


class Definitions(unittest.TestCase):
    def test_secrets_never_go_in_the_start_words(self):
        with self.assertRaises(Wrong):
            Game({"format": 1, "id": "official", "name": "A", "engine": "other", "exe": "a.exe"}, Brand(BRAND))
        game = lambda **more: Game({"format": 1, "id": "a", "name": "A", "engine": "other", "exe": "a.exe", **more}, Brand(BRAND))
        for words in ("-password=x", "--token={who}", "{code}", "--apiKey abc", "--api-key=abc", "--API_KEY abc", "--code 1234", "--password x", "--pwd=x", "-AccessCode=x", "/key:abc", "-ini:Engine:[A]:ClientSecret=x", "Map?Password=x",
                      "--auth abc", "-joinkey=x", "--passFile a", "--id rk_" + "test_abcdef12", "--host https://sam:pw1@host", "--host https://sam:$ecret@host", "--host https://sam:p{w@host", "--host https://sam:p#w@host", "--host https://sam:p/w@host", "--host https://sam@host", "--url=ftp://sam:p%41@host", "--to sam:pw@host", "--user " + "0a" * 16):
            for more in ({"words": f'--saves "{{saves}}" {words}'}, {"open": f'--slot "{{slot}}" {words}'},
                         {"multiplayer": {"server": True, "most": 8, "reach": ["home"]}, "server": {"exe": "s.exe", "name": "Pond", "port": 7777, "asking": 7778, "words": words.split(" ")}}):
                with self.assertRaises(Wrong, msg=(words, more)) as no:
                    game(**more)
                self.assertNotIn("abcdef12", str(no.exception))
        for words in ("-nosound", "-UserDir={saves}", "--keyboard=us", "-HostPrivate", "--difficulty=hard", "--KeyBindings a.json", "-ResX=1920 -windowed", "--monkeys 12", "/Game/Maps/Town?listen", "--home https://example.com:8080/a@b", "--to 127.0.0.1:7777"):
            game(words=f'--saves "{{saves}}" {words}', open=f'--slot "{{slot}}" {words}')
        for fine in ("https://example.com/@river", "Made for 2 @ home", "https://example.com:8080/a@b", "https://example.com/?from=a@b"):
            game(line=fine)
        for more in ({"line": "See https://sam:$ecret@example.com"}, {"story": ["https://sam:p<w@example.com/x"]}, {"line": "Try rk_" + "live_abcdef123456"}, {"story": ["https://sam:pw1@example.com"]}):
            with self.assertRaises(Wrong):
                game(**more)

    def test_every_currency_has_its_own_smallest_piece(self):
        for typed, currency, amount, words in (("4.99", "usd", 499, "4.99 USD"), ("$5", "usd", 500, "5.00 USD"), ("500", "jpy", 500, "500 JPY"), ("500", "isk", 50000, "500 ISK"), ("free", "jpy", 0, "free"), ("15000", "krw", 15000, "15000 KRW"), ("2000000", "vnd", 2000000, "2000000 VND")):
            found = priced(typed, currency)
            self.assertEqual(({"amount": amount, "currency": currency}, words), (found, money(found)))
        for typed, currency in (("4.99", "jpy"), ("4.99", "isk"), ("5", "kwd"), ("49", "jpy"), ("a lot", "usd"), ("4.999", "usd")):
            with self.assertRaises(Wrong, msg=(typed, currency)):
                priced(typed, currency)
        with self.assertRaises(Wrong):
            price({"amount": 499, "currency": "isk"})

    def test_brand(self):
        for wrong in ({"service": "https://203.0.113.7"}, {"service": "http://games.example.com"}, {"word": "river"}, {"name": "a/b"}, {"key": "x"}, {"service": "", "access": "locked"}):
            with self.assertRaises(Wrong, msg=wrong):
                Brand({**BRAND, **wrong})
        self.assertEqual("RIVER_LAUNCH", Brand(BRAND).ticket)


class Served(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.brand, owner = Brand(BRAND), hashlib.sha256(OWNER.encode()).hexdigest()
        self.shop = service.payments.Practice()
        self.library, self.people = library.Library(self.root, self.brand, owner, self.shop), people.People(self.root, self.brand, owner)
        self.people.least, self.people.clock = 0, lambda: 1800000000.0
        self.app = service.Service(self.library, self.people)
        for channel in ("official", "test"):
            self.release(channel, BUILD)
        self.anna, self.ben = "1" * 64, "2" * 64

    def release(self, channel, build):
        games = [{"id": one, "name": one, "build": build, "sha256": "x", "files": f"private/{channel}/{one}/{build}/files.txt", "price": {"amount": cost, "currency": "usd"}} for one, cost in (("town", 500), ("farm", 0))]
        games[0].update(join="-JoinServer", host="-HostPrivate", invite="-JoinInvite")  # the farm is for one player
        for one in games:
            folder = self.root / channel / one["id"] / build
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "files.txt").write_bytes(b"list")
            (folder / "pack-1.bin").write_bytes(b"0123456789")
        (self.root / channel / "index.json").write_text(json.dumps({"format": 1, "games": games}))

    def ask(self, path, body=None, method=None, who=None, query="", raw=None, **headers):
        data = raw if raw is not None else b"" if body is None else json.dumps(body).encode()
        env = {"PATH_INFO": path, "QUERY_STRING": query, "REQUEST_METHOD": method or ("GET" if body is None and raw is None else "POST"), "CONTENT_LENGTH": str(len(data)), "wsgi.input": io.BytesIO(data), "REMOTE_ADDR": "10.0.0.1"}
        if who == "owner":
            env["HTTP_X_RIVER_OWNER"] = OWNER
        elif who:
            env["HTTP_AUTHORIZATION"] = "Bearer " + who
        env.update(headers)
        said = []
        out = b"".join(self.app(env, lambda status, _: said.append(int(status[:3]))))
        return said[0], json.loads(out) if out[:1] in (b"{", b"[") else out

    def access(self, action, who=None, expected=200, **more):
        code, reply = self.ask("/library/access", {"action": action, "game": "town", **more}, who=who or self.anna)
        self.assertEqual(expected, code, action)
        return reply

    # ---- the library

    def test_nobody_gets_a_game_they_may_not_have(self):
        self.assertEqual(["farm"], [one["id"] for one in self.access("catalog")["games"]])
        self.assertEqual([], self.access("catalog")["tests"])
        self.access("start", expected=403, track="official", build=BUILD)
        for path in (f"/library/files/official/town/{BUILD}/files.txt", f"/library/files/test/farm/{BUILD}/files.txt", "/library/files/official/../library.sqlite", "/library/library.sqlite"):
            self.assertEqual(403, self.ask(path, who=self.anna)[0], path)
        self.assertEqual(b"list", self.ask(f"/library/files/official/farm/{BUILD}/files.txt", who=self.anna)[1])
        self.assertEqual((206, b"234"), self.ask(f"/library/files/official/farm/{BUILD}/pack-1.bin", who=self.anna, HTTP_RANGE="bytes=2-4"))

    def test_the_public_list_says_nothing_about_files(self):
        code, found = self.ask("/library/list.json")
        self.assertEqual((200, ["town", "farm"]), (code, [one["id"] for one in found["games"]]))
        self.assertFalse(any({"files", "sha256"} & set(one) for one in found["games"]))
        self.assertIn(b"River Games Launcher", self.ask("/library/thanks")[1])

    def test_each_right_stands_alone_and_ends_at_once(self):
        made = self.access("issue", "owner", label="Anna", test=True)
        self.access("redeem", code=made["code"])
        self.access("redeem", self.ben, expected=403, code=made["code"])
        self.assertEqual((["farm"], ["town"]), tuple([one["id"] for one in self.access("catalog")[each]] for each in ("games", "tests")))
        self.access("change", "owner", id=made["people"][0]["id"], official=True, test=False)
        self.assertEqual((["town", "farm"], []), tuple([one["id"] for one in self.access("catalog")[each]] for each in ("games", "tests")))
        self.access("remove", "owner", id=made["people"][0]["id"])
        self.access("play", expected=403, track="official", build=BUILD)
        self.access("issue", expected=403, label="Ben", test=True)

    def ticket(self, ticket, build=BUILD):
        return self.ask(f"/library/start/town/official/{build}", {}, HTTP_X_RIVER_LAUNCH=ticket)[0]

    def test_a_start_counts_once_and_only_for_this_version(self):
        self.access("redeem", code=self.access("issue", "owner", label="Anna", official=True)["code"])
        one = self.access("start", track="official", build=BUILD)["ticket"]
        self.assertEqual((403, 204, 403), (self.ticket(one, NEXT), self.ticket(one), self.ticket(one)))
        late = self.access("start", track="official", build=BUILD)["ticket"]
        self.library.clock = lambda: service.time.time() + 121
        self.assertEqual(403, self.ticket(late))
        del self.library.clock
        old = self.access("start", track="official", build=BUILD)["ticket"]
        self.release("official", NEXT)
        self.assertEqual(403, self.ticket(old))

    def test_a_right_can_be_for_some_ways_to_play_only(self):
        """And the game's own start check says which one it is about to do, so nobody gets in with another ticket."""
        self.access("dashboard", expected=403)
        made = self.access("issue", "owner", label="Anna", official=True, test=True, officialMask=8, testMask=2)
        self.assertEqual({"game": "town", "official": True, "test": True}, self.access("redeem", code=made["code"]))
        held = self.access("catalog")
        self.assertEqual((8, 2), tuple(next(one["accessMask"] for one in held[each] if one["id"] == "town") for each in ("games", "tests")))
        for track, mode in (("official", "host"), ("official", "solo"), ("test", "server"), ("test", "invite"), ("official", "everything")):
            self.access("start", expected=403, track=track, mode=mode, build=BUILD)
        one = self.access("start", track="official", mode="server", build=BUILD)["ticket"]
        start = lambda one, **more: self.ask(f"/library/start/town/official/{BUILD}", {}, HTTP_X_RIVER_LAUNCH=one, **more)[0]
        self.assertEqual((403, 403, 204), (start(one), start(one, HTTP_X_RIVER_MODE="solo"), start(one, HTTP_X_RIVER_MODE="server")))
        one, who = self.access("start", track="official", mode="server", build=BUILD)["ticket"], self.access("dashboard", "owner")["players"][0]["person"]
        self.access("limit", "owner", person=who, label="Anna", officialLimit=1, testLimit=7)
        self.assertEqual(403, start(one, HTTP_X_RIVER_MODE="server"), "switched off after the ticket was given")
        held = self.access("catalog")
        self.assertEqual((["farm"], ["town"]), tuple([one["id"] for one in held[each]] for each in ("games", "tests")))

    def test_the_owners_page_sees_everybody_and_blocks_and_gives(self):
        self.notify(self.shop.pay(self.access("buy")["url"].rpartition("/")[2]))
        page = self.access("dashboard", "owner")
        anna = page["players"][0]
        self.assertEqual((True, 15, 0, {"official": 15, "test": 7}, {"official": 1, "test": 1}), (anna["paid"], anna["officialMask"], anna["testMask"], page["supported"]["town"], page["supported"]["farm"]))
        self.assertNotIn(library.digest(self.anna), json.dumps(page), "the owner sees a number made from it")
        self.access("give", "owner", person=anna["person"], game="farm", label="Anna", test=True)
        self.assertEqual(2, len(self.access("dashboard", "owner")["players"]))
        self.access("give", "owner", expected=403, person="0" * 64, label="Nobody", test=True)
        self.access("limit", "owner", person=anna["person"], label="Anna", officialLimit=0, testLimit=0)
        held = self.access("catalog")
        self.assertEqual((["farm"], ["town"], []), ([one["id"] for one in held["games"]], held["paid"], held["buy"]), "blocked, still theirs, and not sold twice")
        self.access("limit", "owner", person=anna["person"], label="Anna", officialLimit=15, testLimit=0)
        self.assertIn("town", [one["id"] for one in self.access("catalog")["games"]])
        self.access("redeem", self.ben, code=self.access("issue", "owner", label="Ben", test=True)["code"])
        ben = next(one["person"] for one in self.access("dashboard", "owner")["players"] if one["label"] == "Ben")
        self.access("limit", "owner", person=ben, label="Ben", officialLimit=0, testLimit=0)
        self.assertEqual([], self.access("catalog", self.ben)["buy"])
        self.access("buy", self.ben, expected=403)

    def without(self, *ways):
        """A version for a while that can't do some of it."""
        file = self.root / "official/index.json"
        before, found = file.read_text(), json.loads(file.read_text())
        for one in ways:
            del found["games"][0][one]
        file.write_text(json.dumps(found))
        return lambda: file.write_text(before)

    def test_what_was_taken_away_stays_away(self):
        """Also when a version without it came out in between and the owner saved the page again."""
        self.notify(self.shop.pay(self.access("buy")["url"].rpartition("/")[2]))
        held = lambda: next((one["accessMask"] for one in self.access("catalog")["games"] if one["id"] == "town"), 0)
        anna = self.access("dashboard", "owner")["players"][0]["person"]
        limit = lambda mask: self.access("limit", "owner", person=anna, label="Anna", officialLimit=mask, testLimit=7)
        limit(1)
        back = self.without("join", "host", "invite")
        limit(1)
        self.assertEqual(1, held())
        limit(0)
        self.assertEqual(0, held())
        limit(1)
        back()
        self.assertEqual(1, held(), "only solo, as before")
        limit(0)
        limit(15)
        back = self.without("join")
        limit(5)
        back()
        self.assertEqual(5, held(), "what nobody saw when it was switched off stays off")
        limit(15)
        self.assertEqual(15, held())

    def test_the_same_for_a_free_copy(self):
        made = self.access("issue", "owner", label="Anna", official=True, officialMask=1)
        self.access("redeem", code=made["code"])
        held = lambda: next((one["accessMask"] for one in self.access("catalog")["games"] if one["id"] == "town"), 0)
        change = lambda **more: self.access("change", "owner", id=made["people"][0]["id"], test=False, **more)
        back = self.without("join", "host", "invite")
        change(official=True, officialMask=1)
        change(official=False)
        self.assertEqual(0, held())
        change(official=True, officialMask=1)
        back()
        self.assertEqual(1, held())

    def test_a_key_made_without_the_server_counts_once(self):
        code = "riv-" + "5" * 32
        told = dict(label="Anna", official=True, test=False, officialMask=15, fingerprint=library.digest(code))
        self.access("register", expected=403, **told)
        for _ in range(2):  # the first answer got lost
            self.assertTrue(self.access("register", "owner", **told)["registered"])
        rows = self.access("list", "owner")["people"]
        self.assertEqual(1, len(rows))
        self.access("redeem", code=code)
        self.access("remove", "owner", id=rows[0]["id"])
        self.access("register", "owner", **told)
        self.access("redeem", expected=403, code=code)

    def test_only_what_a_game_can_do_is_given(self):
        for game, mask in (("farm", 2), ("town", 0), ("town", 16), ("town", True), ("town", "15")):
            self.access("issue", "owner", expected=403, game=game, label="Anna", official=True, officialMask=mask)
        self.access("redeem", code=self.access("issue", "owner", game="farm", label="Anna", test=True, testMask=1)["code"])
        file = self.root / "test/index.json"
        file.write_text(file.read_text().replace('"id": "farm"', '"id": "farm", "host": "x", "invite": "x"'))
        self.assertEqual(7, next(one["accessMask"] for one in self.access("catalog")["tests"] if one["id"] == "farm"), "everything also means what comes later")

    def test_a_list_from_before_keeps_every_right(self):
        with library.closing(self.library.connect()) as db:
            db.execute("INSERT INTO passes VALUES('old','Anna','town',1,1,?,9,?)", ("x" * 64, library.digest(self.anna)))
        self.assertEqual([15, 7], [next(one["accessMask"] for one in self.access("catalog")[each] if one["id"] == "town") for each in ("games", "tests")])

    def real(self, build=NEXT):
        """As if money were real. Everything stays on this PC."""
        self.release("official", build)
        file, folder, base = self.root / "official/index.json", self.root / "official/town" / build, f"private/official/town/{build}"
        words = f"river 1\ngame town\nbuild {build}\npack {base}/pack-1.bin\nend\n".encode()
        (folder / "files.txt").write_bytes(words)
        found = json.loads(file.read_text())
        found["games"][0].update(sha256=hashlib.sha256(words).hexdigest(), download=10)
        file.write_text(json.dumps(found))
        self.shop.practice, self.shop.live = False, True
        return folder

    def test_nothing_is_sold_that_cant_be_downloaded(self):
        folder = self.real()
        self.assertEqual(["town"], self.access("catalog")["buy"])
        for name, data in (("files.txt", b"damaged"), ("pack-1.bin", b"short"), ("pack-1.bin", None)):
            good = (folder / name).read_bytes()
            (folder / name).unlink()
            if data:
                (folder / name).write_bytes(data)
            self.assertEqual([], self.access("catalog")["buy"])
            self.access("buy", expected=403)
            (folder / name).write_bytes(good)
        self.assertEqual({}, self.shop.sessions)
        self.assertTrue(self.access("buy")["url"])

    def test_test_money_never_counts_as_real(self):
        self.real()
        session = self.shop.sessions[self.access("buy")["url"].rpartition("/")[2]]
        self.shop.pay(session["id"])
        charge = session["payment_intent"]["latest_charge"]
        for about, key, value in ((session, "livemode", False), (charge, "livemode", False), (charge, "captured", False), (charge, "amount_captured", 499)):
            with unittest.mock.patch.dict(about, {key: value}):
                self.access("check", expected=403)
                self.assertEqual(["farm"], [one["id"] for one in self.access("catalog")["games"]])
        note = self.shop.note("checkout.session.completed", session)
        self.shop.live = False
        test = self.shop.note("checkout.session.completed", session)
        self.shop.live = True
        self.assertEqual(403, self.notify(test))
        self.assertEqual(204, self.notify(note))
        self.assertTrue(self.access("check")["play"])

    def test_two_doors(self):
        """The internet's never listens to the owner, and the owner's never to anybody else."""
        whole = self.app
        self.app = service.players(whole)
        self.access("list", "owner", expected=403)
        self.assertEqual((403, 403), (self.ask("/api/friends", who="owner")[0], self.ask("/library/list.json", who="owner")[0]))
        self.access("catalog")
        self.app = service.owners(whole)
        self.access("catalog", expected=403)
        self.assertEqual((403, 403), (self.ask("/library/list.json")[0], self.ask("/api/may", {"who": "1" * 32}, who="owner")[0]))
        made = self.access("issue", "owner", label="Anna", test=True)
        self.assertEqual(200, self.ask("/api/friends", who="owner")[0])
        self.access("limit", "owner", expected=403, person="0" * 64, label="x")
        with library.closing(self.library.connect()) as db:
            one = self.library.ticket(db, "owner", "town", "official", BUILD)
        self.assertEqual((204, 403), (self.ticket(one), self.ticket(one)), "the owner's own game asks here too")
        self.app = service.players(whole)
        self.assertTrue(self.access("redeem", code=made["code"])["test"])

    @unittest.skipUnless(shutil.which("openssl"), "needs openssl")
    def test_the_private_doors_for_real(self):
        said, ready, end = [], threading.Event(), threading.Event()

        def words():
            ready.set()
            end.wait(20)
            yield "backup"
            yield "stop"
        env = {"LIBRARY_PRIVATE_BIND": "127.0.0.1", "LIBRARY_PRIVATE_NAME": "server.example.ts.net", "LIBRARY_ROOT": str(self.root), "LIBRARY_OWNER_PORT": "18443", "LIBRARY_FRIENDS_PORT": "18444"}
        for wrong in ("0.0.0.0", "8.8.8.8"):
            with self.assertRaises(service.Refused):
                service.private(self.app, {**env, "LIBRARY_PRIVATE_BIND": wrong}, [])
        with unittest.mock.patch("builtins.print", lambda *some, **_: said.append(" ".join(map(str, some)))):
            run = threading.Thread(target=service.private, args=(self.app, env, words()))
            run.start()
            self.assertTrue(ready.wait(60))
            pin = said[2].rpartition(" ")[2]
            try:
                call = lambda port, pin, key: command().private_ask(f"https://127.0.0.1:{port}/library/", pin, {"X-River-Owner": key}, "/library/access", {"action": "list", "game": "town"})
                self.assertEqual({"people": []}, call(18443, pin, OWNER))
                for port, pin_, key in ((18444, pin, OWNER), (18443, pin, "b" * 64), (18443, "0" * 64, OWNER)):
                    with self.assertRaises(OSError):
                        call(port, pin_, key)
            finally:
                end.set()
                run.join(20)
        self.assertIn("Copied and checked", said[3])

    def notify(self, note):
        return self.ask("/library/payment", raw=note[0], HTTP_STRIPE_SIGNATURE=note[1])[0]

    def test_buying(self):
        self.shop.lose_answer = True
        self.access("buy", expected=503)
        url = self.access("buy")["url"]
        self.assertEqual((url, 1), (self.access("buy")["url"], len(self.shop.sessions)))
        session = url.rpartition("/")[2]
        self.assertFalse(self.access("check")["play"])
        self.assertEqual(403, self.notify(self.shop.note("checkout.session.completed", {}, signing="wrong")))
        note = self.shop.pay(session)
        self.assertEqual((204, 204), (self.notify(note), self.notify(note)))
        self.assertTrue(self.access("check")["play"])
        self.assertFalse(self.access("check", self.ben)["play"])
        self.access("play", expected=403, track="test", build=BUILD)
        code = self.access("backup")["code"]
        self.access("restore", self.ben, code=code)
        self.assertEqual((False, True), (self.access("check")["play"], self.access("check", self.ben)["play"]))
        self.access("restore", expected=403, code=code)
        self.assertEqual(204, self.notify(self.shop.refund(session)))
        self.assertFalse(self.access("check", self.ben)["play"])

    def cost(self, amount):
        file = self.root / "official/index.json"
        found = json.loads(file.read_text())
        found["games"][0]["price"]["amount"] = amount
        file.write_text(json.dumps(found))

    def test_a_checkout_has_todays_price(self):
        name = lambda url: url.rpartition("/")[2]
        old = name(self.access("buy")["url"])
        self.cost(100)
        fresh = name(self.access("buy")["url"])
        self.assertEqual(("expired", "open", 100), (self.shop.sessions[old]["status"], self.shop.sessions[fresh]["status"], self.shop.sessions[fresh]["amount_total"]))
        self.assertEqual(fresh, name(self.access("buy")["url"]))
        # An answer that got lost: the checkout it made has the old price, and nobody gets it
        self.cost(200)
        self.shop.lose_answer = True
        self.access("buy", expected=503)
        self.cost(300)
        last = name(self.access("buy")["url"])
        self.assertEqual([300], [one["amount_total"] for one in self.shop.sessions.values() if one["status"] == "open"])
        # Paid at the price they saw, just before it changed: that counts, and they aren't asked again
        note = self.shop.pay(last)
        self.cost(400)
        self.assertEqual({}, self.access("buy"))
        self.assertTrue(self.access("check")["play"])
        self.assertEqual(204, self.notify(note))

    def test_paused_sales(self):
        """Nobody can buy, and what was bought before can still be paid, given back and disputed."""
        one, two = (self.access("buy", who)["url"].rpartition("/")[2] for who in (self.anna, self.ben))
        self.notify(self.shop.pay(one))
        self.library.selling = False
        third = "c" * 64
        self.assertEqual([], self.access("catalog", third)["buy"])
        self.access("buy", third, expected=403)
        self.assertEqual(204, self.notify(self.shop.pay(two)))
        self.assertEqual([["town"], ["town"]], [self.access("catalog", who)["paid"] for who in (self.anna, self.ben)])
        self.assertEqual((204, 204), (self.notify(self.shop.refund(one)), self.notify(self.shop.dispute(two))))
        self.assertEqual([[], []], [self.access("catalog", who)["paid"] for who in (self.anna, self.ben)])

    def test_a_payment_counts_when_the_checkout_never_came_back(self):
        """The provider made it, the answer got lost, and somebody paid."""
        self.shop.lose_answer = True
        self.access("buy", expected=503)
        session = next(iter(self.shop.sessions))
        note = self.shop.pay(session)
        with unittest.mock.patch.dict(self.shop.sessions[session], amount_total=1):
            self.assertEqual(403, self.notify(note))
        self.assertEqual([], self.access("catalog")["paid"])
        self.assertEqual((204, 204), (self.notify(note), self.notify(note)))
        self.assertEqual(["town"], self.access("catalog")["paid"])
        self.assertEqual(403, self.notify(self.shop.note("checkout.session.completed", {**self.shop.sessions[session], "id": "cs_other"})))
        self.assertEqual({}, self.access("buy"), "theirs already")
        self.assertEqual(1, len(self.shop.sessions))

    def test_yen(self):
        """500 JPY are 500 at the checkout, not 50000: that currency has no smaller piece."""
        file = self.root / "official/index.json"
        found = json.loads(file.read_text())
        found["games"][0]["price"] = {"amount": 500, "currency": "jpy"}
        file.write_text(json.dumps(found))
        one = self.shop.sessions[self.access("buy")["url"].rpartition("/")[2]]
        self.assertEqual((500, "jpy"), (one["amount_total"], one["currency"]))

    def test_an_old_checkout_that_stays_open_is_not_handed_out(self):
        first = self.access("buy")["url"]
        self.cost(100)
        expire, self.shop.expire = self.shop.expire, lambda session: (_ for _ in ()).throw(OSError("no answer"))
        self.assertEqual({}, self.access("buy", expected=503))
        self.shop.expire = expire
        self.assertNotEqual(first, self.access("buy")["url"])

    def test_nobody_pays_for_a_game_that_is_free_by_now(self):
        session = self.access("buy")["url"].rpartition("/")[2]
        self.cost(0)
        self.assertTrue(self.access("check")["play"])
        self.assertEqual(("expired", {}), (self.shop.sessions[session]["status"], self.access("buy")))

    # ---- sold on itch.io

    def on_itch(self, **owns):
        """Both games have a page on itch.io, and a pretend itch.io says who owns what. {account: games}"""
        file, shop = self.root / "official/index.json", self
        found = json.loads(file.read_text())
        for number, one in enumerate(found["games"], 1):
            one.update(itch={"page": f"https://river.itch.io/{one['id']}", "id": number}, price={"amount": 500, "currency": "usd"})
        file.write_text(json.dumps(found))

        class Pretend(service.Itch):
            def ask(self, path, token=None, form=None):
                shop.asked.append(path)
                if shop.away or path in shop.silent:
                    raise (shop.away or itch.Unavailable)()
                if form:
                    if form["code"] not in owns:
                        raise itch.Rejected()
                    return {"access_token": form["code"] + "-token", "token_type": "bearer", "scope": "profile:me game:view:ownership"}
                who = token.split("-")[0]
                if path == "profile":
                    return {"user": {"id": sorted(owns).index(who) + 1}}
                number = int(path.split("/")[1])
                return {"game_id": number, "owns": ("town", "farm")[number - 1] in owns[who]}
        self.asked, self.away, self.silent, self.library.itch = [], None, [], Pretend("river")
        return owns

    def signs_in(self, account, who=None, **more):
        return self.access("itch-login", who, code=account, verifier="v" * 43, port=40000, **more)["itch"]

    def has(self, who=None, token=""):
        """What this PC may install. It tells the server the sign-in it kept, as the launcher does."""
        return [one["id"] for one in self.access("catalog", who, itchToken=token)["games"]]

    def test_who_owns_it_on_itch_plays_it(self):
        owns = self.on_itch(anna=["town"], ben=[])
        shown = self.access("catalog")
        self.assertEqual(([], [], ["town", "farm"], "river", ""), (shown["games"], shown["buy"], shown["itch"]["buy"], shown["itch"]["client"], shown["itch"]["status"]))
        self.assertEqual("https://river.itch.io/town", shown["itch"]["pages"]["town"])
        self.access("buy", expected=403)  # it is sold there, not here
        self.assertEqual("denied", self.signs_in("nobody")["status"])
        self.assertEqual({"status": "missing"}, self.signs_in("ben", self.ben))
        got = self.signs_in("anna")
        self.assertEqual(("linked", "anna-token"), (got["status"], got["token"]))
        self.assertEqual((["town"], [], []), (self.has(), self.has(self.ben), self.has(self.ben, "anna-token")), "a sign-in counts only on the PC it was made on")
        self.assertTrue(self.access("start", track="official", build=BUILD)["ticket"])
        self.access("start", game="farm", track="official", build=BUILD, expected=403)
        owns["anna"].append("farm")
        self.assertEqual(["town", "farm"], self.has(token="anna-token"), "a second game needs no second sign-in")
        self.assertNotIn("itch", self.access("catalog", "owner"))
        with library.closing(self.library.connect()) as db:
            self.assertNotIn("anna-token", str([tuple(one) for one in db.execute("SELECT * FROM itch_links")]))

    def test_a_no_from_itch_counts_at_once_and_silence_after_a_day(self):
        owns, now = self.on_itch(anna=["town"]), [1800000000.0]
        self.library.clock = lambda: now[0]
        self.signs_in("anna")
        self.asked.clear()
        self.assertEqual(["town"], self.has(token="anna-token"))
        self.assertEqual(["games/2/ownership"], self.asked, "what was looked at a moment ago isn't asked again")
        for away in (itch.Unavailable, itch.Rejected):
            now[0] += 3600
            self.away = away
            self.assertEqual(["town"], self.has(token="anna-token"), "itch.io being away locks nobody out")
        self.assertEqual("denied", self.access("catalog", itchToken="anna-token")["itch"]["status"])
        now[0] += 86400
        self.assertEqual([], self.has(token="anna-token"))
        self.away = None
        self.assertEqual(["town"], self.has(token="anna-token"))
        now[0] += 600
        owns["anna"].clear()
        self.assertEqual([], self.has(token="anna-token"), "taken back on itch.io")

    def test_one_itch_account_is_for_one_pc(self):
        self.on_itch(anna=["town"], ben=["farm"])
        self.signs_in("anna")
        self.assertEqual({"status": "move"}, self.signs_in("anna", self.ben))
        self.assertEqual((["town"], []), (self.has(), self.has(self.ben)))
        self.assertEqual("linked", self.signs_in("anna", self.ben, move=True)["status"])
        self.assertEqual(([], ["town"]), (self.has(token="anna-token"), self.has(self.ben, "anna-token")))
        self.assertEqual({"status": "different"}, self.signs_in("ben", self.ben))
        self.access("itch-logout", self.ben)
        self.assertEqual(("linked", ["farm"]), (self.signs_in("ben", self.ben)["status"], self.has(self.ben)))

    def mask(self, who=None, game="town"):
        """The ways to play it that are open on this PC. 0: not at all."""
        return next((one["accessMask"] for one in self.access("catalog", who)["games"] if one["id"] == game), 0)

    def limits(self, mask, who=None, game="town"):
        """The owner's page, for this PC."""
        self.access("limit", "owner", person=library.digest(library.digest(who or self.anna)), game=game, label="Limited", officialLimit=mask, testLimit=7)

    def shown(self, who, game="town"):
        """What the owner's page says is left on for this PC."""
        return next((one["officialLimit"] for one in self.access("dashboard", "owner")["players"] if (one["person"], one["game"]) == (library.digest(library.digest(who)), game)), None)

    def test_the_owners_limits_hold_for_itch_too(self):
        self.on_itch(anna=["town"], ben=["town"])
        self.signs_in("anna")
        player = next(one for one in self.access("dashboard", "owner")["players"] if one["itch"])
        self.assertEqual(("town", False, 15), (player["game"], player["paid"], player["officialMask"]))
        self.limits(0)
        self.assertEqual([], self.has(token="anna-token"))
        self.assertNotIn("town", self.access("catalog", itchToken="anna-token")["itch"]["buy"], "nobody pays for a game that stays shut")
        for out in (False, True):
            self.assertEqual("linked", self.signs_in("anna", self.ben, move=True)["status"])
            self.assertEqual((0, 0), (self.mask(self.ben), self.shown(self.ben)), "neither a move nor signing out is the way around it")
            self.assertNotIn("town", self.access("catalog", self.ben)["itch"]["buy"])
            self.access("itch-logout", self.ben)
        self.signs_in("anna", self.ben)
        self.limits(15, self.ben)
        self.assertEqual((15, 0), (self.mask(self.ben), self.mask()), "switched on again where Anna is now")
        self.assertEqual("linked", self.signs_in("ben")["status"])
        self.assertEqual(0, self.mask(), "and still off on the first PC, whoever comes there")

    def test_a_limit_on_one_game_leaves_the_others_open(self):
        """Hosting is off in one game. Whatever happens to that one, somebody who paid for another plays it on a new PC."""
        self.library.LIMITS = {**self.library.LIMITS, "itch-login": 99}
        for out in (False, True):
            for back in (False, True):
                with self.subTest(out=out, back=back):
                    owns = self.on_itch(anna=["town", "farm"], ben=["farm"])
                    self.signs_in("anna")
                    self.limits(13)
                    if back:
                        owns["anna"].remove("town")
                    if out:
                        self.access("itch-logout")
                    self.assertEqual("linked", self.signs_in("anna", self.ben, move=True)["status"])
                    self.assertEqual((0 if back else 13, 1), (self.mask(self.ben), self.mask(self.ben, "farm")))
                    self.assertEqual("linked", self.signs_in("ben")["status"], "the old PC is free for somebody else")
                    self.assertEqual(1, self.mask(game="farm"))
                    with library.closing(self.library.connect()) as db:
                        for table in ("limits", "itch_links", "itch_owned", "itch_held"):
                            db.execute("DELETE FROM " + table)

    def test_a_no_at_a_new_sign_in_counts_too(self):
        owns = self.on_itch(anna=["town"])
        self.signs_in("anna")
        ticket = self.access("start", track="official", build=BUILD)["ticket"]
        owns["anna"].clear()
        self.assertEqual({"status": "missing"}, self.signs_in("anna", self.ben), "given back, and noticed on another PC")
        self.assertEqual([], self.has())
        self.access("start", track="official", build=BUILD, expected=403)
        self.assertEqual(403, self.ask(f"/library/start/town/official/{BUILD}", {}, HTTP_X_RIVER_LAUNCH=ticket)[0], "nor with a ticket from just before")

    def test_a_question_without_an_answer_takes_nothing_away(self):
        """Neither from the game it is about nor from the others, also when somebody signs in again or moves."""
        self.on_itch(anna=["town", "farm"])
        self.signs_in("anna")
        for silent, who in (("town", None), ("farm", None), ("town", self.ben), ("farm", self.anna)):
            self.silent[:] = [f"games/{('town', 'farm').index(silent) + 1}/ownership"]
            self.assertEqual("linked", self.signs_in("anna", who, move=True)["status"])
            self.assertEqual(["town", "farm"], self.has(who))
        now = self.library.clock() + 3600
        self.library.clock = lambda: now
        self.asked.clear()
        self.assertEqual("unavailable", self.access("catalog", itchToken="anna-token")["itch"]["status"])
        self.assertEqual({"games/1/ownership", "games/2/ownership"}, set(self.asked), "the others are asked about all the same")
        self.away = itch.Unavailable
        self.assertEqual("unavailable", self.signs_in("anna")["status"])
        self.assertEqual(["town", "farm"], self.has())

    def test_a_limit_nobody_sees_just_now_moves_along(self):
        """Hosting was switched off, then a version came out that has none. Neither a move nor a sign-out loses that."""
        self.on_itch(anna=["town"])
        self.signs_in("anna")
        self.limits(13)
        back = self.without("host")
        self.signs_in("anna", self.ben, move=True)
        self.limits(self.shown(self.ben), self.ben)  # saved once more, as the page shows it
        self.access("itch-logout", self.ben)
        self.signs_in("anna")
        back()
        self.assertEqual(13, self.mask(), "still no hosting")

    def test_a_block_is_only_for_who_is_there_then(self):
        """Anna signed out, then Ben plays on the same PC and gets blocked. That isn't about Anna, and what was off for each of them stays theirs."""
        self.on_itch(anna=["town"], ben=["town"])
        self.signs_in("anna")
        self.limits(13)
        self.access("itch-logout")
        self.assertEqual("linked", self.signs_in("ben")["status"])
        self.limits(0)
        self.access("itch-logout")
        self.assertEqual("linked", self.signs_in("ben", self.ben)["status"])
        self.assertEqual(0, self.mask(self.ben), "Ben is blocked wherever he goes")
        self.access("itch-logout", self.ben)
        self.assertEqual("linked", self.signs_in("anna", self.ben)["status"])
        self.assertEqual(13, self.mask(self.ben), "and Anna still can't host")

    def test_the_owner_can_always_lift_it(self):
        """Also when the game isn't sold on itch.io any more: the block came along to the new way to buy it."""
        owns, file = self.on_itch(anna=["town"]), self.root / "official/index.json"
        self.signs_in("anna")
        self.limits(0)
        owns["anna"].clear()
        self.assertEqual({"status": "missing"}, self.signs_in("anna"))
        found = json.loads(file.read_text())
        del found["games"][0]["itch"]
        file.write_text(json.dumps(found))
        self.assertEqual(0, self.shown(self.anna))
        self.access("buy", expected=403)
        self.limits(15)
        self.assertEqual(15, self.shown(self.anna))
        self.assertTrue(self.access("buy")["url"])
        self.limits(13)
        with library.closing(self.library.connect()) as db:
            self.assertEqual([], db.execute("SELECT * FROM itch_held").fetchall(), "and a new limit there has nothing to do with itch.io")

    def test_saving_without_a_change_is_for_nobody_new(self):
        self.on_itch(anna=["town"], ben=["town"])
        self.signs_in("anna")
        self.limits(13)
        self.access("itch-logout")
        self.signs_in("ben")
        self.limits(self.shown(self.anna))  # only the name was changed
        self.limits(15)
        self.limits(13)
        self.limits(15)
        self.access("itch-logout")
        self.signs_in("ben", self.ben)
        self.assertEqual(15, self.mask(self.ben))
        self.access("itch-logout", self.ben)
        self.signs_in("anna", self.ben)
        self.assertEqual(13, self.mask(self.ben), "what was switched on for Ben wasn't for Anna")
        self.limits(13, self.ben)
        self.access("itch-logout", self.ben)
        self.signs_in("anna")
        self.limits(15, self.ben)
        self.assertEqual(13, self.mask(), "nor what changes on a PC she left long ago")

    def test_a_clock_that_was_ahead(self):
        """Put right, itch.io is asked again at once and not only when that day comes."""
        owns, now = self.on_itch(anna=["town"]), [1800000000 + 30 * 86400]
        self.library.clock = lambda: now[0]
        self.signs_in("anna")
        now[0] = 1800000000
        owns["anna"].clear()
        self.assertEqual([], self.has(token="anna-token"))

    def test_a_block_that_is_over(self):
        """Switched on again on the PC where Anna signed out: that counts for her too. Changing something for Ben there doesn't."""
        self.on_itch(anna=["town"], ben=["town"])
        self.signs_in("anna", self.ben)
        self.limits(0, self.ben)
        self.signs_in("anna", move=True)
        self.access("itch-logout")
        self.signs_in("ben")
        self.limits(13)
        self.limits(15)
        self.access("itch-logout")
        self.signs_in("anna")
        self.assertEqual((0, 0), (self.mask(), self.shown(self.anna)), "that was about Ben")
        self.limits(13)
        self.access("itch-logout")
        self.limits(15)
        with library.closing(self.library.connect()) as db:
            self.assertEqual([], db.execute("SELECT * FROM itch_held").fetchall(), "then nothing about it is kept")
        self.signs_in("anna", self.ben)
        self.limits(15, self.ben)
        self.assertEqual(15, self.mask(self.ben))

    def late(self, asks, meanwhile):
        """What itch.io says to the first question gets here only after all this."""
        look = self.library.itch.look

        def slow(*what):
            said = look(*what)
            self.library.itch.look = look
            meanwhile()
            return said
        self.library.itch.look = slow
        return asks()

    def test_an_old_answer_never_undoes_a_newer_one(self):
        """The first look is on its way while the game is given back and a second one hears about it."""
        for again in (lambda: self.has(token="anna-token"), lambda: self.signs_in("anna")):
            owns, now = self.on_itch(anna=["town", "farm"]), self.library.clock() + 3600
            self.signs_in("anna")
            self.library.clock = lambda now=now: now

            def meanwhile():
                owns["anna"].remove("town")
                self.assertEqual(["farm"], self.has(token="anna-token"))
            self.late(again, meanwhile)
            self.assertEqual(["farm"], self.has())
            self.access("itch-logout")

    def test_an_old_yes_at_the_first_sign_in(self):
        """Nobody is signed in yet when the newer sign-in hears that the game was given back."""
        for move in (False, True):
            owns = self.on_itch(anna=["town"])

            def meanwhile():
                owns["anna"].clear()
                self.assertEqual({"status": "missing"}, self.signs_in("anna", self.ben if move else None))
            self.assertEqual({"status": "missing"}, self.late(lambda: self.signs_in("anna"), meanwhile))
            self.assertEqual([], self.has())
            owns["anna"].append("town")
            self.assertEqual("linked", self.signs_in("anna")["status"], "bought again")
            self.assertEqual(["town"], self.has())
            self.access("itch-logout")

    def test_a_no_counts_wherever_the_account_went(self):
        """The old PC hears that a game was given back while the account moves, and the new one gets no answer about it."""
        owns, now = self.on_itch(anna=["town", "farm"]), self.library.clock() + 3600
        self.signs_in("anna")
        self.library.clock = lambda: now
        owns["anna"].remove("town")

        def meanwhile():
            self.silent[:] = ["games/1/ownership"]
            self.assertEqual("linked", self.signs_in("anna", self.ben, move=True)["status"])
            self.assertEqual(["town", "farm"], self.has(self.ben))
        self.assertEqual([], self.late(lambda: self.has(token="anna-token"), meanwhile))
        self.assertEqual(["farm"], self.has(self.ben))

    def test_every_question_counts_by_itself(self):
        """One look begins first, but asks about a game last. In between a second one was told yes, and then the game was given back."""
        owns, now = self.on_itch(anna=["town", "farm"]), self.library.clock() + 3600
        self.signs_in("anna")
        self.library.clock = lambda: now
        real = self.library.itch.owns

        def slow(token, number):
            self.library.itch.owns = real
            self.assertEqual(["town", "farm"], self.has(token="anna-token"))
            owns["anna"].clear()
            return real(token, number)
        self.library.itch.owns = slow
        self.assertEqual([], self.has(token="anna-token"), "both were asked about after they were given back")

    def test_a_yes_from_after_the_last_no_counts(self):
        """Bought while a look is on its way: the no from before doesn't take it away again."""
        owns = self.on_itch(anna=["farm"])
        self.signs_in("anna")

        def meanwhile():
            owns["anna"].append("town")
            self.assertEqual(["town", "farm"], self.has(token="anna-token"))
        self.late(lambda: self.has(token="anna-token"), meanwhile)
        self.assertEqual(["town", "farm"], self.has())

    def test_a_sign_in_whose_answer_got_lost(self):
        """The server knows the account, the PC doesn't. It says so, and Disconnect makes room for another account."""
        owns = self.on_itch(anna=["town"], ben=["town"])
        self.assertFalse(self.access("catalog")["itch"]["linked"])
        self.signs_in("anna")
        owns["anna"].clear()
        shown = self.access("catalog")["itch"]
        self.assertEqual((True, ""), (shown["linked"], shown["status"]))
        self.assertEqual(({"status": "missing"}, {"status": "different"}), (self.signs_in("anna"), self.signs_in("ben")))
        self.access("itch-logout")
        self.assertFalse(self.access("catalog")["itch"]["linked"])
        self.assertEqual(("linked", ["town"]), (self.signs_in("ben")["status"], self.has()))

    def test_nothing_is_kept_about_who_left(self):
        owns, now = self.on_itch(anna=["town"], ben=["farm"]), [1800000000]
        self.library.clock = lambda: now[0]
        self.signs_in("anna")
        self.access("itch-logout")
        self.signs_in("ben")
        now[0] += 86400
        self.assertEqual(["farm"], self.has(token="ben-token"))
        with library.closing(self.library.connect()) as db:
            who = {row[0] for one in ("itch_links", "itch_owned", "itch_held") for row in db.execute("SELECT account FROM " + one)}
        self.assertEqual({library.digest("itch:2")}, who)

    def test_one_purchase_never_opens_two_games(self):
        self.on_itch(anna=["town"])
        file = self.root / "official/index.json"
        found = json.loads(file.read_text())
        found["games"][1]["itch"]["id"] = 1
        file.write_text(json.dumps(found))
        self.assertEqual("linked", self.signs_in("anna")["status"])
        shown = self.access("catalog", itchToken="anna-token")
        self.assertEqual((["town"], ["town"], []), ([one["id"] for one in shown["games"]], list(shown["itch"]["pages"]), shown["buy"]))
        self.assertEqual(["farm"], self.library.unasked())

    def test_without_the_itch_setting_nothing_goes_back_to_stripe(self):
        self.on_itch(anna=["town"])
        self.library.itch = None
        self.assertEqual([], self.access("catalog")["buy"])
        self.access("buy", expected=403)
        self.assertEqual(["town", "farm"], self.library.unasked())

    def test_itch_is_off_until_somebody_sets_it_up(self):
        self.assertNotIn("itch", self.access("catalog", itchToken="anything"))
        self.access("itch-login", expected=403, code="a", verifier="v" * 43, port=40000)
        self.on_itch(anna=["town"])
        self.library.selling = False
        self.assertEqual([], self.access("catalog")["itch"]["buy"])
        self.assertEqual("linked", self.signs_in("anna")["status"], "who bought it before still gets in")
        self.library.selling, self.library.provider = True, None
        self.assertNotIn("itch", self.access("catalog"), "a version that can't be downloaded whole isn't offered")
        self.access("itch-login", "owner", expected=403, code="anna", verifier="v" * 43, port=40000)

    def test_how_itch_is_asked(self):
        """The real one, with a small pretend itch.io on this PC."""
        said, seen = {}, []

        def there(env, start):
            seen.append((env["PATH_INFO"], env.get("HTTP_AUTHORIZATION"), env["wsgi.input"].read(int(env.get("CONTENT_LENGTH") or 0)).decode()))
            status, body = said.get(env["PATH_INFO"], ("404 Not Found", {}))
            start(status, [("Content-Type", "application/json"), *([("Location", "/elsewhere")] if status.startswith("302") else [])])
            return [body if isinstance(body, bytes) else json.dumps(body).encode()]
        with service.local(there) as small:
            threading.Thread(target=small.serve_forever, daemon=True).start()
            self.addCleanup(small.shutdown)
            asks = service.Itch("river", f"http://127.0.0.1:{small.server_port}/")
            good = {"access_token": "t1", "token_type": "bearer", "scope": "game:view:ownership profile:me"}
            said.update({"/oauth/token": ("200 OK", good), "/profile": ("200 OK", {"user": {"id": 7}}), "/games/1/ownership": ("200 OK", {"game_id": 1, "owns": True})})
            self.assertEqual((hashlib.sha256(b"itch:7").hexdigest(), "t1"), asks.login("a+b", "v" * 43, 40000))
            self.assertEqual({"grant_type": ["authorization_code"], "client_id": ["river"], "redirect_uri": ["http://127.0.0.1:40000/callback"], "code": ["a+b"], "code_verifier": ["v" * 43]}, urllib.parse.parse_qs(seen[0][2]))
            self.assertEqual((None, "Bearer t1"), (seen[0][1], seen[1][1]))
            for more in ({"scope": "profile:me"}, {"scope": "profile:me game:view:ownership profile:owned"}, {"token_type": "mac"}, {"access_token": ""}):
                said["/oauth/token"] = ("200 OK", {**good, **more})
                self.assertRaises(itch.Rejected, asks.login, "a", "v" * 43, 40000)
            for code, verifier, port in (("", "v" * 43, 40000), ("a", "short", 40000), ("a", "v" * 43, 80), ("a", "v" * 43, True), (None, "v" * 43, 40000)):
                self.assertRaises(itch.Rejected, asks.login, code, verifier, port)
            count = (lambda: 7, lambda: 8)
            self.assertEqual(({"town": (True, 7)}, "linked"), asks.look("t1", {"town": 1}, *count))
            said["/games/2/ownership"] = ("200 OK", {"game_id": 2, "owns": False})
            self.assertEqual(({"farm": (False, 8)}, "linked"), asks.look("t1", {"farm": 2}, *count))
            said["/games/2/ownership"] = ("403 Forbidden", {})
            self.assertEqual(({"town": (True, 7)}, "unavailable"), asks.look("t1", {"farm": 2, "town": 1}, *count), "one wrong number hides nothing")
            for status, body in (("302 Found", {}), ("500 Oh", {}), ("200 OK", b"<html>"), ("200 OK", {"game_id": 2, "owns": True}), ("200 OK", {"game_id": 1, "owns": "yes"}), ("200 OK", {"errors": ["no"]})):
                said["/games/1/ownership"] = (status, body)
                self.assertEqual(({}, "unavailable"), asks.look("t1", {"town": 1}, *count), (status, body))
            self.assertNotIn("/elsewhere", [one[0] for one in seen])
            said["/games/1/ownership"] = ("401 Unauthorized", {})
            self.assertEqual(({}, "denied"), asks.look("t1", {"town": 1}, *count))

    def test_how_stripe_is_asked(self):
        """What goes to them for closing a checkout: a POST without a word in it, to the address of that checkout."""
        asked, real = [], service.payments.urllib.request.urlopen
        self.addCleanup(setattr, service.payments.urllib.request, "urlopen", real)
        service.payments.urllib.request.urlopen = lambda call, timeout: asked.append((call.get_method(), call.full_url, call.data)) or io.BytesIO(b"{}")
        shop = service.payments.Stripe("rk_" + "test_x", "whsec_x", "https://games.example.com")
        shop.expire("cs_test_1")
        shop.read("cs_test_1")
        self.assertEqual([("POST", shop.api + "/cs_test_1/expire", b""), ("GET", shop.api + "/cs_test_1?expand[]=payment_intent.latest_charge", None)], asked)

    def test_a_wrong_amount_unlocks_nothing(self):
        session = self.access("buy")["url"].rpartition("/")[2]
        self.notify(self.shop.pay(session, amount_total=100))
        self.access("check", expected=403)
        self.assertEqual([], self.access("catalog")["paid"])

    def test_guessing_ends(self):
        said = {self.ask("/library/access", {"action": "redeem", "code": "riv-" + "0" * 32}, who=self.anna)[0] for _ in range(12)}
        self.assertEqual({403, 429}, said)

    # ---- the people

    def manage(self, do, **more):
        code, reply = self.ask("/api/manage", {"do": do, **more}, who="owner")
        self.assertEqual(200, code)
        return reply

    def may(self, who, game="town"):
        return self.ask("/api/may", {"who": who})[1]["games"].get(game, True)

    def test_a_code_of_their_own(self):
        code = self.manage("invite", name="Anna", games=["town"], known=["town"])["code"]
        self.manage("rule", game="town", open=False)
        anna, ben = "a" * 32, "b" * 32
        self.assertEqual((False, {"right": False}), (self.may(anna), self.ask("/api/code", {"who": anna, "code": "wrong-one"})[1]))
        self.assertTrue(self.ask("/api/code", {"who": anna, "code": " " + code.upper().replace("-", " ")})[1]["right"])
        self.assertEqual((True, False), (self.may(anna), self.may(ben)))
        with open(self.root / "people.sqlite", "rb") as file:
            self.assertNotIn(code.encode(), file.read())
        one = self.manage("rule", game="town", open=False)["access"]["people"][0]
        self.assertFalse({"lock", "keys"} & set(one))
        self.manage("door", id=one["id"], game="town", say="out")
        self.manage("rule", game="town", open=True)
        self.assertEqual((False, True), (self.may(anna), self.may(ben)))
        fresh = self.manage("code", id=one["id"], known=["town"])["code"]
        self.assertFalse(self.ask("/api/code", {"who": anna, "code": code})[1]["right"])
        self.assertFalse(self.may(anna), "a new code doesn't let somebody back in who was taken out")
        self.assertTrue(self.ask("/api/code", {"who": anna, "code": fresh})[1]["right"])
        self.assertFalse(self.may(anna))

    def test_only_the_owner_and_the_server_see_the_list(self):
        self.assertEqual({404}, {self.ask("/api/friends")[0], self.ask("/api/manage", {"do": "rule", "game": "town", "open": False})[0], self.ask("/api/friends", HTTP_X_RIVER_OWNER="b" * 64)[0]})
        key = "c" * 64
        self.assertTrue(self.manage("server", game="town", print=hashlib.sha256(key.encode()).hexdigest(), shared=False)["ok"])
        code = self.manage("invite", name="Anna", games=["town"], known=["town"])["code"]
        said, guests = self.ask("/api/server", query="game=town", HTTP_X_RIVER_SERVER=key)
        self.assertEqual((200, [{"key": hashlib.sha256(f"town:{code}".encode()).hexdigest(), "name": "Anna"}]), (said, guests["in"]))
        self.assertEqual({404}, {self.ask("/api/server", query="game=town")[0], self.ask("/api/server", query="game=farm", HTTP_X_RIVER_SERVER=key)[0]})

    def test_what_players_send(self):
        who = "d" * 32
        round_ = {"game": "town", "build": BUILD, "start": "2027-01-01T10:00:00Z", "minutes": 30, "end": "closed", "did": {"Day": "14"}}
        for _ in range(2):  # the answer got lost, so it comes twice
            self.assertTrue(self.ask("/api/played", {"who": who, "name": "Dee", "played": round_})[1]["saved"])
        self.assertFalse(self.ask("/api/played", {"who": who, "played": {"game": "../x"}})[1]["saved"])
        self.assertTrue(self.ask("/api/feedback", {"who": who, "game": "town", "text": "It fell\u0000", "kind": "bug"})[1]["saved"])
        page = self.ask("/api/friends", who="owner")[1]["people"][0]
        self.assertEqual((1, 1, "It fell", "Dee"), (len(page["played"]), len(page["letters"]), page["letters"][0]["text"], page["name"]))
        self.assertTrue(self.manage("done", who=who, at=page["letters"][0]["at"])["ok"])
        self.assertTrue(self.ask("/api/played", {"who": who, "forget": True})[1]["saved"])
        self.assertEqual([], self.ask("/api/friends", who="owner")[1]["people"])

    def test_over_a_real_connection(self):
        with service.local(self.app) as small:
            threading.Thread(target=small.serve_forever, daemon=True).start()
            base = f"http://127.0.0.1:{small.server_port}"
            with urllib.request.urlopen(base + "/library/list.json", timeout=5) as answer:
                self.assertEqual(2, len(json.load(answer)["games"]))
            with self.assertRaises(urllib.error.HTTPError) as no:
                urllib.request.urlopen(base + "/api/friends", timeout=5)
            no.exception.close()
            self.assertEqual(404, no.exception.code)
            small.shutdown()

    def test_the_server_starts_as_the_page_says(self):
        """SERVER.md names a command for a WSGI server. What it points at has to answer, or everything is a 500."""
        words = re.search(r"`waitress-serve ([^`]+)`", (KIT / "SERVER.md").read_text(encoding="utf-8"))[1].split()
        self.assertIn("--call", words)  # so Waitress calls it once and serves what comes back
        module, name = words[-1].split(":")
        self.assertEqual("service", module)
        (self.root / "brand.json").write_text(json.dumps(BRAND))
        before = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(before)))
        os.environ.update(LIBRARY_BRAND=str(self.root), LIBRARY_ROOT=str(self.root), LIBRARY_OWNER_HASH="a" * 64)
        self.app = getattr(service, name)()
        self.assertEqual((200, 404), (self.ask("/library/list.json")[0], self.ask("/")[0]))

    def test_backup_and_settings(self):
        self.assertEqual(2, len(service.backup(self.root)))
        (self.root / "brand.json").write_text(json.dumps(BRAND))
        env = {"LIBRARY_BRAND": str(self.root), "LIBRARY_ROOT": str(self.root), "LIBRARY_OWNER_HASH": "a" * 64}
        self.assertEqual("off", service.configured(env)[1])
        for wrong in ({"LIBRARY_PAYMENTS": "stripe-live", "LIBRARY_STRIPE_KEY": "rk_test_1", "LIBRARY_STRIPE_WEBHOOK": "whsec_1"}, {"LIBRARY_STRIPE_KEY": "sk_live_1"}, {"LIBRARY_OWNER_HASH": ""}):
            with self.assertRaises(service.Refused):
                service.configured({**env, **wrong})
        live = {**env, "LIBRARY_PAYMENTS": "stripe-live", "LIBRARY_STRIPE_KEY": "rk_live_1", "LIBRARY_STRIPE_WEBHOOK": "whsec_1"}
        self.assertEqual([True, False], [service.configured({**live, **more})[0].doors["/library/"].selling for more in ({}, {"LIBRARY_SALES": "paused"})])
        with self.assertRaises(service.Refused):
            service.configured({**live, "LIBRARY_SALES": "stop"})
        self.assertIsNone(service.configured(env)[0].doors["/library/"].itch)
        self.assertEqual("river", service.configured({**env, "LIBRARY_ITCH_CLIENT": "river"})[0].doors["/library/"].itch.client)
        with self.assertRaises(ValueError):
            service.configured({**env, "LIBRARY_ITCH_CLIENT": "https://itch.io/x"})
        self.assertFalse(self.library.sold())
        with library.closing(self.library.connect()) as db:
            db.execute("INSERT INTO orders VALUES('one','x','town','cs_1','paid',500,'usd',0,1)")
        said = lambda env: subprocess.run([sys.executable, str(KIT / "service/service.py"), "check"], env={**os.environ, **env}, capture_output=True, text=True).stdout
        self.assertIn("LIBRARY_SALES=paused", said(env), "switched off, no refund would arrive")
        paused = said({**live, "LIBRARY_SALES": "paused"})
        self.assertTrue("sales are paused" in paused and "Careful" not in paused, paused)


class Keeper(unittest.TestCase):
    def test_a_test_server_takes_versions_only_from_the_test_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            of = lambda place: keeper.Server({"id": "town", "test": True, "word": "River", "name": "Pond", "exe": "a.exe", "words": [], "port": 1, "asking": 2, "list": str(home / place), "service": ""}, home / "root").at_home
            for start in ("", "server-test/"):
                self.assertEqual(str(home / start / "town" / BUILD / "files.txt"), of("index.json")("{home}/" + start + f"town/{BUILD}/files.txt"))
                for wrong in (f"official/town/{BUILD}/files.txt", f"server/town/{BUILD}/files.txt", f"server-test/farm/{BUILD}/files.txt", f"server-test/../official/town/{BUILD}/files.txt"):
                    with self.assertRaises(ValueError):
                        of("index.json")("{home}/" + wrong)


class Together(unittest.TestCase):
    def test_codes(self):
        for _ in range(200):
            secret = os.urandom(5)
            code = together.write_invite("R", "203.0.113.7", 7777, secret)
            found = together.read_invite(code.lower(), {"R": "town"})
            self.assertEqual(("", "town", "203.0.113.7", 7777, secret), tuple(found[one] for one in ("wrong", "game", "address", "port", "secret")))
        self.assertEqual(together.UNKNOWN, together.read_invite(code, {"B": "x"})["wrong"])
        self.assertEqual(together.MISTAKE, together.read_invite(code[:-1] + ("2" if code[-1] != "2" else "3"), {"R": "town"})["wrong"])

    def test_the_same_in_cpp(self):
        """LauncherLink.h, for the game itself, says exactly what together.py says."""
        compiler = next((one for one in ("g++", "clang++") if shutil.which(one)), None)
        if not compiler:
            self.skipTest("no C++ compiler here")
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.cpp").write_text(CPP)
            done = subprocess.run([compiler, "-std=c++17", "-Wall", "-Wextra", "-I", str(KIT / "game"), "a.cpp", "-o", "a.out"], cwd=folder, capture_output=True, text=True)
            self.assertEqual("", done.stderr)
            say = lambda *words: subprocess.run([str(Path(folder) / "a.out"), *words], capture_output=True, text=True, check=True).stdout.strip()
            for one in json.loads((KIT / "game/examples.json").read_text(encoding="utf-8"))["good"]:
                self.assertEqual(one["code"], say("write", one["letter"], *one["address"].split("."), str(one["port"]), one["secret"]))
                self.assertEqual("|".join([one["address"], str(one["port"]), one["secret"]]), say("read", " " + one["code"].lower(), one["letter"]))
            code = "ACC-WDM-XBW-CY8-2C3-GMW-GV4"
            self.assertEqual([together.MISTAKE, "That code is for another game.", together.NEWER, together.MISTAKE],
                             [say("read", *one) for one in ((code[:-1] + "5", "C"), (code, "B"), ("BCC-WDM-XBW-CY8-2C3-GMW-GV5", "C"), ("", "C"))])
            together.hand(folder, "town", code)
            file = str(Path(folder) / "town-invite.txt")
            self.assertEqual((together.tidy(code), ""), (say("take", file), say("take", file)))
            together.hand(folder, "town", code)
            os.utime(file, (1, 1))
            self.assertEqual("", say("take", file))
            asked = together.call("town", "0123ABCD")
            self.assertEqual(together.answer("town", asked, BUILD, 2, 8, 7777, "Long|Pond"), say("answer", asked))
            self.assertEqual("", say("answer", "town who is open?|nonsense"))

    def test_a_code_goes_over_once(self):
        with tempfile.TemporaryDirectory() as folder:
            together.hand(folder, "town", "abc")
            self.assertEqual(("ABC", ""), (together.take(folder, "town"), together.take(folder, "town")))
            together.hand(folder, "town", "abc")
            self.assertEqual("", together.take(folder, "town", now=together.time.time() + 121))

    def test_the_door(self):
        clock = [0]
        door = together.Door("town", BUILD, 2, {b"code": ""}, shared=True, clock=lambda: clock[0])

        def knock(key=b"code", build=BUILD, address="a", seat="", secret=""):
            asked = door.challenge(address)
            back = together.hmac.new(secret.encode(), asked.encode(), "sha256").hexdigest() if seat else ""
            return door.knock(address, asked, together.proof(key, "town", build, asked), build, seat, back)

        self.assertEqual(("Not let in", "Different version"), (knock(b"wrong")["word"], knock(build=NEXT)["word"]))
        first, second = knock(), knock()
        self.assertEqual(("in", "in", "Full"), (first["word"], second["word"], knock()["word"]))
        door.left(first["seat"])
        self.assertEqual("Full", knock()["word"], "the seat waits for whoever lost the line")
        again = knock(seat=first["seat"], secret=first["secret"])
        self.assertEqual((first["seat"], first["player"]), (again["seat"], again["player"]))
        door.new_code(b"fresh")
        door.left(second["seat"], meant=True)
        self.assertEqual(("Not let in", "in"), (knock()["word"], knock(b"fresh")["word"]))
        self.assertEqual(2, len(door.close()))
        self.assertEqual("Closed", knock(b"fresh")["word"])


if __name__ == "__main__":
    unittest.main()
