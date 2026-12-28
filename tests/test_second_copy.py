"""The second copy finds what GitHub doesn't have, never deletes, and never takes keys along."""
import io
import os
import sys
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from test_team import GameCase, git
import my_team
import second_copy


class SecondCopy(GameCase):
    def setUp(self):
        super().setUp()
        self.home = self.game.parent / "home server"
        self.film = self.game.parent / "film"
        for folder in (self.home, self.film):
            folder.mkdir()
        self.settings(self.home, self.film)
        self.put(".gitignore", "Saved/\n*.blend\n.env\n__pycache__/\n")
        self.put("Game.uproject", "{}")
        self.put("Source/ship.cpp", "old")
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", "start")
        git(self.game, "update-ref", "refs/remotes/origin/main", "HEAD")

    def settings(self, home, film="none"):
        self.put(my_team.PAGE, f"| Second copy | {home} | |\n| Also copy | {film} | |\n")

    def run_it(self, *args):
        """(what it said, how it ended)"""
        here = Path.cwd()
        os.chdir(self.game)
        try:
            with redirect_stdout(io.StringIO()) as said, mock.patch.object(sys, "argv", ["second_copy.py", *args]):
                try:
                    second_copy.main()
                    ended = 0
                except SystemExit as stop:
                    ended = stop.code
            return said.getvalue(), ended
        finally:
            os.chdir(here)

    def there(self):
        return sorted(p.relative_to(self.home).as_posix().split("/", 2)[2] for p in self.home.rglob("*") if p.is_file() and p.name != second_copy.RECORD)

    def test_it_finds_changed_new_ignored_and_filmed_files(self):
        self.put("Source/ship.cpp", "new")
        self.put("Notes/idea.txt", "x")
        self.put("Art/hat.blend", "x")
        self.put("Saved/Runs/film.mp4", "x")
        self.put(".cache/old.blend", "x")
        (self.film / "take 1.mov").write_text("x")
        said, ended = self.run_it()
        self.assertEqual((ended, self.there()), (0, []))
        self.assertIn("Without a second copy: 4,", said)
        self.assertIn("Nothing was copied", said)
        said, ended = self.run_it("--copy")
        self.assertEqual(ended, 0, said)
        self.assertEqual([place.split("/", 1)[1] for place in self.there()], ["take 1.mov", "Art/hat.blend", "Notes/idea.txt", "Source/ship.cpp"])
        self.assertIn("Without a second copy: 0,", self.run_it()[0])

    def test_a_replaced_file_moves_to_older_and_a_deleted_one_stays(self):
        self.put("Art/hat.blend", "first")
        self.put("Art/gone.blend", "still wanted")
        self.run_it("--copy")
        self.put("Art/hat.blend", "second one")
        (self.game / "Art/gone.blend").unlink()
        self.run_it("--copy")
        texts = {p.read_text() for p in self.home.rglob("*.blend")}
        self.assertEqual(texts, {"first", "second one", "still wanted"})
        self.assertTrue(any("/older/" in p.as_posix() and p.read_text() == "first" for p in self.home.rglob("hat.blend")))

    def test_keys_stay_home_and_a_secret_door_goes_along(self):
        kept = ("Art/SecretDoor.blend", "Art/keyframes.json", "Art/monkey.txt", "Notes/plan.txt")
        for name in (".env.local", "server.pem", "passwords.txt", "api-key.txt", "keys.json", ".npmrc", "ApiKey.cs", ".ssh/config", *kept):
            self.put(name, "x")
        self.put("Notes/how to sign in.txt", "use github_pat_" + "a" * 40)
        said, _ = self.run_it("--copy")
        self.assertEqual([place.split("/", 1)[1] for place in self.there()], sorted(kept))
        self.assertIn("passwords.txt", said)
        self.assertIn("how to sign in.txt", said)

    def test_a_key_folder_or_a_key_in_any_settings_file_stays_home(self):
        docker = self.game.parent / ".docker"
        docker.mkdir()
        (docker / "config.json").write_text('{"auths": {"example.com": {"auth": "ZHVtbXk6ZHVtbXk="}}}')
        self.settings(self.home, docker)
        for name, words in (("Config/settings.json", '{"api_key": "abcdefgh12345678"}'), ("Config/live.ini", "ClientSecret=abcdefgh12345678\n"),
                            ("Config/a.yaml", "password: 'hunter2hunter2'"), ("Config/b.json", '{"auth": "ZHVtbXk6ZHVtbXk="}')):
            self.put(name, words)
        kept = {"Source/door.cpp": 'const FString Token = ReadToken();\nif (Password == Typed) Open("secret door");', "Config/game.ini": "KeyColor=Red\nTokens=12\n"}
        for name, words in kept.items():
            self.put(name, words)
        said, _ = self.run_it("--copy")
        self.assertEqual([place.split("/", 1)[1] for place in self.there()], [".team/my-team.md", *sorted(kept)])
        self.assertIn("settings.json", said)

    def test_what_is_a_key_and_what_only_sounds_like_one(self):
        """Short keys, keys with signs in them, keys in any kind of settings file. A story, an empty place and code that looks one up stay."""
        for text, kind in (('{"api_key": "abc1234"}', ".json"), ('{"password": "abc$def$ghi$jkl"}', ".json"), ("password=pa$$word\n", ".ini"), ("- password: hunter2\n", ".md"),
                           ('{"password": 12345678}', ".json"), ("<password>abc123</password>", ".xml"), ('<add key="ApiKey" value="abc1234"/>', ".config"),
                           ('{\\"password\\":\\"abc\\"}', ".json"), ("db: postgres://sam:pw1@host/x", ".yaml"), ('string ApiKey = "abc1234";', ".cs"),
                           ("password: correct horse battery", ".yaml"), ('{"token": "abc1234"}', ".json"), ("Authorization: Bearer abcdefghijkl123", ".txt"),
                           ("API_KEY=12345\n", ".ini"), ('{"api_key":12345}', ".json"), ('{"api_key": 12345, "user": 1}', ".json"), ("client_secret: 987 # mine", ".yaml"), ("TOKEN=12345678", ".ini"),
                           ("<apiKey>12345</apiKey>", ".xml"), ("module.exports = {apiKey: 12345}", ".js"), ('{"password":1234,"x":1}', ".json"), ("API key: 12345", ".md")):
            self.assertTrue(second_copy.gives_away(text, kind), text)
        for text, kind in (('{"secret": "The well is deep"}', ".json"), ('{"api_key": "${API_KEY}"}', ".json"), ("token: ${{ secrets.X }}", ".yml"), ("password: \nuser: x", ".yaml"),
                           ('{"password": ""}', ".json"), ('{"maxTokens": 4096}', ".json"), ('{"secretKeys": 3}', ".json"), ("if (Token == 3) return;", ".cs"), ("password=  # fill it in", ".ini"), ("url: https://sam:${PASS}@host/x", ".yaml"), ("enum Item { SecretKey = 3, Lamp = 4 }", ".cs"), ("Password: ask the owner", ".md"), ("Password: 3 tries and the door locks", ".md"), ("token: coin", ".md"),
                           ('password = input("Type it")', ".py"), ('api_key = os.environ["X"]', ".py"), ("see https://example.com:8080/a", ".md")):
            self.assertFalse(second_copy.gives_away(text, kind), text)

    def test_no_way_to_write_a_key_gets_through(self):
        """Every name with every value, in every way a file has to write them."""
        ways = {".json": ('{{"{0}": "{1}"}}', '{{"{0}":"{1}","x":1}}', '{{"env": [{{"name": "{0}", "value": "{1}"}}]}}'), ".ini": ("{0}={1}", "{0} = {1}", "[x]\n{0}={1} ; mine\ny=2", "{0}: {1}"), ".env": ("export {0}={1}",),
                ".yaml": ("{0}: {1}", "a:\n  {0}: '{1}'\n", "- name: {0}\n  value: {1}\n"), ".toml": ('{0} = "{1}"',), ".py": ('{0} = "{1}"', "d = dict({0}='{1}')", 'd["{0}"] = "{1}"'), ".cs": ('string {0} = "{1}";',),
                ".xml": ("<{0}>{1}</{0}>", "<{0}>\n  {1}\n</{0}>", "<{0}><![CDATA[{1}]]></{0}>", '<add key="{0}" value="{1}"/>', '<add value="{1}" key="{0}"/>'), ".cmd": ("set {0}={1}", "setx {0} {1}", "tool --{0} {1}"), ".md": ("- {0}: {1}", "**{0}:** {1}")}
        names = ("API_KEY", "apiKey", "api-key", "password", "Passwd", "PWD", "DB_PASS", "client_secret", "accessToken", "bot_token", "SECRET_KEY", "API_KEY_2", "GAME_API_KEY_PROD")
        for value in ("7", "123", "12345", "abc", "$ecret", "$9x!", "p#ss", "x{y", "%41b", "a-b_c", "correct-horse"):
            for kind, forms in ways.items():
                for form in forms:
                    for name in names:
                        if kind == ".cs" and "-" in name:
                            continue
                        self.assertTrue(second_copy.gives_away(form.format(name, value), kind), (kind, form.format(name, value)))
        for text, kind in (("API_KEY=123", ".py"), ("token=12345", ".ini"), ("TOKEN=7", ".ini"), ("api_key=7", ".ini"), ('{"token":123}', ".json"), ("TOKEN = 123", ".py"), ("const apiKey = 7;", ".js"),
                           ("url=https://sam:$ecret@host/x", ".ini"), ("url=https://sam:p(w@host/x", ".ini"), ("Authorization: Basic c2FtOnB3", ".txt")):
            self.assertTrue(second_copy.gives_away(text, kind), text)

    def test_a_long_file_takes_no_longer_than_its_length(self):
        """A picture inside a settings file once made this take four times as long for twice the length."""
        for piece in ("QUJDRA+/", "token", "api_", "a.b-c_", "password= ", "-----BEGIN ", "://a:", "api_key ", "--", "set ", "value='a' name='", "password value ", "- name: token\n"):
            begun = time.perf_counter()
            second_copy.gives_away('{"img": "' + piece * ((1 << 20) // len(piece)) + '"}', ".json")
            self.assertLess(time.perf_counter() - begun, 5, piece)

    def test_a_damaged_copy_is_noticed_and_made_again(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        copy = next(self.home.rglob("hat.blend"))
        when = copy.stat()
        copy.write_text("fxrst")
        os.utime(copy, ns=(when.st_atime_ns, when.st_mtime_ns))
        said, ended = self.run_it("--copy")
        self.assertEqual(ended, 0, said)
        self.assertIn("Copied and read back: 1 files", said)
        self.assertEqual(copy.read_text(), "first")

    def test_a_file_that_has_our_records_name_is_left_alone(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        record = next(self.home.rglob(second_copy.RECORD))
        for words in ("my own list", '{"Art": ["not", "ours"]}'):
            record.write_text(words)
            self.put("Art/hat.blend", words)
            said, ended = self.run_it("--copy")
            self.assertEqual((ended, record.read_text()), (0, words), said)
            self.assertIn("Copied and read back: 0 files", self.run_it("--copy")[0])

    def test_every_work_copy_and_unpushed_step_counts(self):
        other = self.game.parent / "other"
        git(self.game, "worktree", "add", "-q", "-b", "job/hat", str(other))
        (other / "Art").mkdir()
        (other / "Art/hat.blend").write_text("x")
        self.put("Art/hat.blend", "y")
        git(self.game, "commit", "--allow-empty", "-m", "only here")
        said, _ = self.run_it("--copy")
        self.assertEqual(len(self.there()), 2)
        self.assertRegex(said, r"(?m)^  \S+: 1$")
        self.assertNotIn("job/hat: ", said)

    def test_no_place_or_a_bad_one_copies_nothing(self):
        self.put("Art/hat.blend", "x")
        for place, says in (("none", "No second copy is set"), (self.home / "off", "Can't reach"), ("Saved", "Can't reach"),
                            (self.game / "Art", "can't be inside"), (self.game.parent, "can't be inside")):
            self.settings(place)
            said, ended = self.run_it("--copy")
            self.assertIn(says, said)
            self.assertEqual((ended, self.there()), (1, []))

    def test_a_file_that_changes_meanwhile_is_not_half_copied(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        self.put("Art/hat.blend", "second one")
        with mock.patch.object(second_copy, "fingerprint", side_effect=[b"a", b"b"]):
            said, ended = self.run_it("--copy")
        self.assertEqual(ended, 1)
        self.assertIn("it changed while it was copied", said)
        self.assertEqual([p.read_text() for p in self.home.rglob("*.*") if p.is_file() and p.name != second_copy.RECORD], ["first"])

    def test_a_change_with_the_same_size_and_date_is_copied(self):
        hat = self.put("Art/hat.blend", "one")
        when = hat.stat()
        self.run_it("--copy")
        for record in (True, False):  # also when its own list is gone
            hat.write_text("two" if record else "six")
            os.utime(hat, ns=(when.st_atime_ns, when.st_mtime_ns))
            if not record:
                next(self.home.rglob(second_copy.RECORD)).unlink()
            said, ended = self.run_it("--copy")
            self.assertEqual(ended, 0, said)
            self.assertIn("Copied and read back: 1 files", said)
        self.assertEqual({p.read_text() for p in self.home.rglob("*.blend")}, {"one", "two", "six"})
        self.assertIn("Copied and read back: 0 files", self.run_it("--copy")[0])

    def test_a_link_in_the_second_copy_leads_nowhere(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        art = next(self.home.rglob("hat.blend")).parent
        elsewhere = self.game.parent / "elsewhere"
        art.rename(elsewhere)
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(elsewhere), str(art))
        else:
            art.symlink_to(elsewhere, target_is_directory=True)
        self.put("Art/hat.blend", "second one")
        self.put("Art/new/coat.blend", "x")
        said, ended = self.run_it("--copy")
        self.assertEqual(ended, 1)
        self.assertIn("leads somewhere else", said)
        self.assertEqual([(p.name, p.read_text()) for p in elsewhere.rglob("*") if p.is_file()], [("hat.blend", "first")])
        self.assertFalse((elsewhere / "new").exists())

    def test_a_file_called_half_is_just_a_file(self):
        self.put("Art/hat.blend", "first")
        self.put("Art/hat.blend.half.blend", "mine")
        self.put("Notes/plan.txt", "x")
        self.put("Notes/plan.txt.half", "mine too")
        self.run_it("--copy")
        self.put("Art/hat.blend", "second one")
        self.put("Notes/plan.txt", "changed")
        self.run_it("--copy")
        self.assertEqual([p.read_text() for p in self.home.rglob("*.half")], ["mine too"])
        self.assertEqual([p.name for p in self.home.rglob(".copying-*")], [])


if __name__ == "__main__":
    unittest.main()
