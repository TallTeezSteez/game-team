"""Checks that the team files are whole, and that install and clean-up can't lose work."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "team")]
import cleanup  # noqa: E402
import install  # noqa: E402


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


class GameCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name).resolve() / "game"
        self.game.mkdir()
        git(self.game, "init", "-b", "main")

    def put(self, rel, text="x", days_old=0):
        path = self.game / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if days_old:
            then = time.time() - days_old * 86400
            os.utime(path, (then, then))
        return path


class Files(unittest.TestCase):
    def test_every_role_has_a_file_and_back(self):
        roster = json.loads((ROOT / "team/roster.json").read_text(encoding="utf-8"))
        names = {r["name"] for r in roster["roles"]}
        self.assertEqual(names, {p.stem for p in (ROOT / "team/roles").glob("*.md")})
        for role in roster["roles"]:
            self.assertIn(role["level"], roster["levels"])

    def test_links_to_team_files_exist(self):
        files = install.build()
        for rel, text in files.items():
            for link in re.findall(r"\.team/[\w./-]+\.(?:md|py)", text):
                self.assertIn(link, files, f"{rel} points at {link}")

    def test_lead_knows_every_role(self):
        lead = (ROOT / "team/shared/lead.md").read_text(encoding="utf-8")
        for path in (ROOT / "team/roles").glob("*.md"):
            self.assertIn(f"| {path.stem} |", lead)

    def test_codex_files_parse(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("needs Python 3.11")
        for rel, text in install.build().items():
            if rel.endswith(".toml"):
                data = tomllib.loads(text)
                self.assertTrue(data["name"] and data["description"] and data["developer_instructions"])

    def test_word_book_rows_are_whole(self):
        for line in (ROOT / "team/shared/word-book.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("|"):
                self.assertEqual(line.count("|"), 4, line)

    def test_tables_are_whole_and_styles_match(self):
        for name in ("art-styles", "game-types"):
            width = None
            for line in (ROOT / f"team/shared/{name}.md").read_text(encoding="utf-8").splitlines():
                width = (width or line.count("|")) if line.startswith("|") else None
                if width:
                    self.assertEqual(line.count("|"), width, line)
        text = (ROOT / "team/shared/art-styles.md").read_text(encoding="utf-8")
        listed = re.findall(r"^\| ([^|]+?) \|", text.split("## How to build")[0], re.M)[1:]
        detailed = re.findall(r"^### (.+)$", text, re.M)
        self.assertEqual([s for s in listed if not s.startswith("-")], detailed)


class Install(GameCase):
    def test_install_twice_changes_nothing_the_second_time(self):
        self.assertTrue(install.install(self.game)["added"])
        self.assertFalse(any(install.install(self.game).values()))

    def test_check_changes_nothing(self):
        install.install(self.game, check=True)
        self.assertEqual([p.name for p in self.game.iterdir()], [".git"])

    def test_keeps_the_games_own_rules(self):
        self.put("AGENTS.md", "# Rules\nmine\n")
        self.put("CLAUDE.md", "mine")
        install.install(self.game)
        self.assertTrue((self.game / "AGENTS.md").read_text(encoding="utf-8").startswith("# Rules\nmine\n"))
        self.assertEqual((self.game / "CLAUDE.md").read_text(encoding="utf-8"), "mine")

    def test_games_own_skill_wins_on_both_sides(self):
        self.put(".claude/skills/brief/SKILL.md", "mine")
        result = install.install(self.game)
        self.assertIn(".claude/skills/brief/SKILL.md", result["kept"])
        self.assertEqual((self.game / ".claude/skills/brief/SKILL.md").read_text(encoding="utf-8"), "mine")
        self.assertFalse((self.game / ".agents/skills/brief").exists())

    def test_edited_team_file_is_kept_and_untouched_one_updates(self):
        install.install(self.game)
        self.put(".team/rules.md", "edited")
        newer = dict(install.build())
        newer[".team/rules.md"] += "new"
        newer[".team/lead.md"] += "new"
        with mock.patch.object(install, "build", return_value=newer):
            result = install.install(self.game)
            again = install.install(self.game)
        self.assertEqual(result["updated"], [".team/lead.md"])
        self.assertEqual(result["kept"], [".team/rules.md"])
        self.assertEqual(again["kept"], [".team/rules.md"])
        self.assertEqual((self.game / ".team/rules.md").read_text(encoding="utf-8"), "edited")

    def test_windows_line_endings_are_not_an_edit(self):
        install.install(self.game)
        path = self.game / ".team/lead.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertFalse(any(install.install(self.game).values()))

    def test_my_words_belong_to_the_game(self):
        install.install(self.game)
        self.put(".team/my-words.md", "learned")
        self.assertFalse(any(install.install(self.game).values()))

    def test_dropped_file_goes_unless_edited(self):
        install.install(self.game)
        self.put(".team/roles/writer.md", "edited")
        fewer = {k: v for k, v in install.build().items()
                 if k not in (".team/roles/writer.md", ".team/roles/tester.md")}
        with mock.patch.object(install, "build", return_value=fewer):
            result = install.install(self.game)
        self.assertEqual(result["removed"], [".team/roles/tester.md"])
        self.assertTrue((self.game / ".team/roles/writer.md").exists())


class Cleanup(GameCase):
    def test_remove_takes_only_old_untracked_junk(self):
        old = self.put("Saved/Logs/old.log", days_old=30)
        new = self.put("Saved/Logs/new.log")
        tracked = self.put("Saved/Logs/tracked.log", days_old=30)
        save = self.put("Saved/SaveGames/me.sav", days_old=300)
        art = self.put("Content/ship.uasset", days_old=300)
        git(self.game, "add", "-f", "Saved/Logs/tracked.log")
        with mock.patch.object(cleanup, "unreal_open", return_value=False):
            cleanup.remove(self.game, ["logs", "crashes", "pycache", "build-cache"])
        self.assertFalse(old.exists())
        for path in (new, tracked, save, art):
            self.assertTrue(path.exists(), path)

    def test_stops_when_unreal_is_open_or_unknown(self):
        old = self.put("Saved/Logs/old.log", days_old=30)
        for state in (True, None):
            with mock.patch.object(cleanup, "unreal_open", return_value=state), self.assertRaises(SystemExit):
                cleanup.remove(self.game, ["logs"])
        self.assertTrue(old.exists())

    def test_never_follows_a_link_out(self):
        outside = self.game.parent / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("x")
        try:
            (self.game / "Intermediate").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("links not allowed here")
        with mock.patch.object(cleanup, "unreal_open", return_value=False):
            cleanup.remove(self.game, ["build-cache"])
        self.assertTrue((outside / "keep.txt").exists())

    def test_finds_duplicates(self):
        self.put("a.bin", "z" * 60_000)
        self.put("b.bin", "z" * 60_000)
        git(self.game, "add", ".")
        self.assertEqual(cleanup.duplicates(self.game)[0][1], ["a.bin", "b.bin"])

    def test_report_changes_nothing(self):
        self.put("Saved/Logs/old.log", days_old=30)
        self.put("one.txt")
        git(self.game, "add", "one.txt")
        git(self.game, "commit", "-m", "x")
        before = sorted(self.game.rglob("*"))
        with mock.patch("builtins.print"):
            cleanup.report(self.game)
        self.assertEqual(before, sorted(self.game.rglob("*")))


if __name__ == "__main__":
    unittest.main()
