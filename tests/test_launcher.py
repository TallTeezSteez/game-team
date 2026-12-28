"""The launcher's own command, the server behind it and playing together. No internet, no money, nothing of this PC's own launcher."""
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "launcher"
sys.path[:0] = [str(KIT), str(KIT / "service"), str(KIT / "game")]

import library  # noqa: E402
import people  # noqa: E402
import service  # noqa: E402
import together  # noqa: E402
from definition import Brand, Game, Wrong  # noqa: E402

BUILD, NEXT = "20260101-120000-0123abc", "20260102-120000-0123abc"
OWNER = "a" * 64
BRAND = {"name": "River Games Launcher", "word": "River", "service": "https://games.example.com", "access": "locked", "price": {"amount": 500, "currency": "usd"}}
PACKER = '''import hashlib, json, sys
from pathlib import Path
stage, game, build, base, out = map(str, sys.argv[1:6])
files = sorted(one for one in Path(stage).rglob("*") if one.is_file())
Path(out).mkdir()
data = b"".join(one.read_bytes() for one in files)
(Path(out) / "pack-1.bin").write_bytes(data)
text = f"river 1\\nbuild {build}\\npack {base}/pack-1.bin\\n" + "".join(f"file {one.stat().st_size} - {one.relative_to(stage).as_posix()}\\n" for one in files) + "end\\n"
(Path(out) / "files.txt").write_bytes(text.encode())
print(json.dumps({"sha256": hashlib.sha256(text.encode()).hexdigest(), "size": len(data), "download": len(data), "fresh": len(data)}))
'''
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


class Command(unittest.TestCase):
    """What the owner or their AI types."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.env = {**os.environ, "LAUNCHER_NOTE": str(self.root / "note"), "LAUNCHER_BUILDS": str(self.root / "builds")}
        self.mine, self.home = self.root / "mine", self.root / "shared" / "River"
        (self.root / "shared").mkdir()

    def typed(self, *words):
        """What a person types, as Python code that uses the made-up packer."""
        return f"import launcher, sys; launcher.Mine.packer = lambda self: [sys.executable, {str(self.root / 'packer.py')!r}]; sys.argv[1:] = {list(map(str, words))!r}; launcher.main()"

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
        plan = importlib.util.spec_from_file_location("the_launcher", KIT / "launcher.py")  # team/ has a launcher.py of its own
        launcher = importlib.util.module_from_spec(plan)
        plan.loader.exec_module(launcher)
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
        self.assertEqual(NEXT, json.loads((self.home / "server/index.json").read_text())["games"][0]["build"])
        self.run_("keeper", game=folder)
        told = json.loads((self.home / "servers/river-town/server.json").read_text())
        self.assertEqual((str(self.home / "server/index.json"), ["--saves={saves}", "--port={port}", "--asking={asking}"]), (told["list"], told["words"]))
        self.assertFalse((self.home / "servers/river-town/key.txt").exists())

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
        for more in (("--service", "https://games.example.com", "--access", "locked"), ()):
            with self.subTest(more=more):
                shutil.rmtree(self.root / "shared")
                (self.root / "shared").mkdir()
                for old in ("mine", "River Town", "Sky Farm"):
                    shutil.rmtree(self.root / old, ignore_errors=True)
                self.setup_(*more)
                there = lambda: json.loads((self.home / ("library/official" if more else "official") / "index.json").read_text(encoding="utf-8"))["games"]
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

    def test_a_test_version_in_the_middle_of_a_release_changes_nothing_in_it(self):
        """The first Official version is being packed, and another window sends a Test version that is free, with another line and other start words."""
        for more in (("--service", "https://games.example.com", "--access", "locked"), ()):
            with self.subTest(more=more):
                shutil.rmtree(self.root / "shared")
                (self.root / "shared").mkdir()
                for old in ("mine", "River Town"):
                    shutil.rmtree(self.root / old, ignore_errors=True)
                self.setup_(*more)
                folder = self.game("River Town", price={"amount": 500, "currency": "usd"}, line="For everybody")
                told = {**json.loads((folder / "launcher.json").read_text()), "price": {"amount": 0, "currency": "usd"}, "line": "Only a test", "words": '--saves "{saves}" --trying'}
                note = self.root / "shared" / "begun"
                (self.root / "packer.py").write_text(f"""import pathlib, subprocess, sys
if not pathlib.Path({str(note)!r}).exists():
    pathlib.Path({str(note)!r}).touch()
    pathlib.Path({str(folder / 'launcher.json')!r}).write_text({json.dumps(told)!r})
    code = {self.typed('test', 'done', '--build', NEXT)!r}
    subprocess.run([sys.executable, "-c", code], cwd={str(folder)!r}, check=True, stdout=subprocess.DEVNULL)
""" + PACKER)
                self.assertIn("5.00 USD", self.run_("official", "done", "--number", "1.0", "--build", BUILD, game=folder))
                self.assertTrue(note.exists())
                there = json.loads((self.home / ("library/official" if more else "official") / "index.json").read_text(encoding="utf-8"))["games"][0]
                self.assertEqual((500, "For everybody", '--saves "{saves}"'), (there["price"]["amount"], there["line"], there["play"]))
                self.assertEqual((0, "Only a test"), (self.listed()[0]["price"]["amount"], self.listed()[0]["line"]))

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
            servers = json.loads((self.home / "server/index.json").read_text(encoding="utf-8"))["games"]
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
                lists = [self.home / "server", self.home / ("library/official" if more else "official")]
                out = lambda: [json.loads((one / "index.json").read_text(encoding="utf-8"))["games"][0]["build"] for one in lists]
                send = lambda number, build, **wrong: self.run_("official", "done", "--number", number, "--build", build, "--server", "server", game=folder, **wrong)
                send("1.0", BUILD)
                for place in lists:
                    (place / "index.part").mkdir()
                    send("1.1", NEXT, wrong="run the same command once more")
                    self.assertEqual([BUILD, BUILD], out())
                    (place / "index.part").rmdir()
                send("1.1", NEXT)
                self.assertEqual([NEXT, NEXT], out())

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
