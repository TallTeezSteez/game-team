import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_team import ROOT, install
import board

board.GUIDE = ROOT / "team/shared/board.md"  # the installer puts it beside the script

ROW = "| {} | Started | Test it | {} | Thread |\n"


class FakeGitHub:
    """Answers the few gh calls the script makes, from memory."""

    def __init__(self, *issues):
        self.issues = {n: {"number": n, "title": t, "url": f"https://example.com/issues/{n}", "body": b} for n, t, b in issues}
        self.pinned = []

    def __call__(self, root, *args, text=None):
        action = args[1]
        if action == "list":
            return json.dumps(list(self.issues.values()))
        if action == "view":
            return json.dumps(self.issues[int(args[2])])
        if action == "edit":
            self.issues[int(args[2])]["body"] = text.rstrip("\n").replace("\n", "\r\n")  # what GitHub may send back
            return ""
        if action == "create":
            self.issues[9] = {"number": 9, "title": args[3], "url": "https://example.com/issues/9", "body": text}
            return "https://example.com/issues/9\n"
        if action == "pin":
            self.pinned.append(int(args[2]))
            return ""
        raise AssertionError(args)


class Board(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.game = self.base / "game"
        self.game.mkdir()
        self.copy = self.base / "board.md"
        self.use(FakeGitHub((3, "A normal job", "x"), (5, "BOARD | Start here", board.template())))

    def use(self, hub):
        self.hub = hub
        patch = mock.patch.object(board, "gh", hub)
        patch.start()
        self.addCleanup(patch.stop)

    def add_rows(self, path, *rows):
        line = "|---|---|---|---|---|\n"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(line, line + "".join(ROW.format(*row) for row in rows), 1), encoding="utf-8")

    def stopped(self, what, *args):
        with self.assertRaises(SystemExit) as stop:
            what(*args)
        return str(stop.exception)

    def test_installer_puts_the_guide_beside_the_script(self):
        self.assertTrue({".team/board.py", ".team/board.md"} <= set(install.build()))

    def test_template_is_a_good_board(self):
        self.assertEqual(board.problems(board.template()), [])

    def test_edit_then_save_stamps_who_and_can_save_again(self):
        board.edit(self.game, self.copy)
        self.add_rows(self.copy, ("Cannons · #7", "job/cannons"))
        board.save(self.game, self.copy, "Cannon thread")
        body = self.hub.issues[5]["body"]
        self.assertIn("Cannons · #7", body)
        self.assertRegex(body, r"Last updated: \d{4}-\d\d-\d\d \d\d:\d\d [+-]\d{4} by Cannon thread")
        self.assertEqual(self.hub.issues[3]["body"], "x")
        board.edit(self.game, self.copy)
        self.add_rows(self.copy, ("Sails", "job/sails"))
        board.save(self.game, self.copy, "Sail thread")
        self.assertIn("job/cannons", self.hub.issues[5]["body"])

    def test_second_thread_cannot_overwrite_the_first(self):
        other = self.base / "other.md"
        board.edit(self.game, self.copy)
        board.edit(self.game, other)
        self.add_rows(self.copy, ("Cannons", "job/cannons"))
        self.add_rows(other, ("Sails", "job/sails"))
        board.save(self.game, self.copy, "A")
        message = self.stopped(board.save, self.game, other, "B")
        self.assertIn("job/cannons", message)
        self.assertIn("job/cannons", self.hub.issues[5]["body"])
        self.assertNotIn("job/sails", self.hub.issues[5]["body"])

    def test_unchanged_copy_saves_nothing(self):
        board.edit(self.game, self.copy)
        before = self.hub.issues[5]["body"]
        board.save(self.game, self.copy, "A")
        self.assertEqual(self.hub.issues[5]["body"], before)

    def test_bad_boards_are_refused(self):
        good = board.template()
        line = "|---|---|---|---|---|\n"
        self.assertTrue(board.problems(good.replace("## Next", "## Later")))
        self.assertTrue(board.problems(good.replace("Last updated:", "Updated")))
        self.assertTrue(board.problems(good + "x" * board.LIMIT))
        self.assertTrue(board.problems(good + "ghp_" + "a" * 36))
        self.assertTrue(board.problems(good.replace(line, line + ROW.format("A", "one") + ROW.format("B", "`one`"), 1)))
        self.assertTrue(board.problems(good.replace(line, line + "| A | half a row |\n", 1)))
        self.assertEqual(board.problems(good.replace(line, line + ROW.format("A", "") + ROW.format("B", ""), 1)), [])

    def test_copy_stays_out_of_the_game_and_must_come_first(self):
        self.stopped(board.edit, self.game, self.game / "board.md")
        self.assertFalse(list(self.game.iterdir()))
        self.stopped(board.save, self.game, self.copy, "A")

    def test_new_makes_one_and_only_one(self):
        self.stopped(board.new, self.game)
        self.use(FakeGitHub((3, "A normal job", "x")))
        self.stopped(board.need, self.game)
        board.new(self.game)
        self.assertEqual(self.hub.pinned, [9])
        self.assertEqual(board.need(self.game)["number"], 9)

    def test_two_boards_stop(self):
        self.use(FakeGitHub((5, "BOARD | a", ""), (6, "BOARD | b", "")))
        self.assertIn("#5, #6", self.stopped(board.find, self.game))


if __name__ == "__main__":
    unittest.main()
