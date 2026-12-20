import io
import sys
from contextlib import redirect_stdout
from unittest import mock

from test_board import FakeGitHub, WithHub, board
from test_team import install
import directions


class Directions(WithHub):
    """Same fake GitHub as the board, with the directions page beside it."""

    def setUp(self):
        super().setUp()
        page = mock.patch.object(board, "PAGE", directions.PAGE)
        page.start()
        self.addCleanup(page.stop)
        self.use(FakeGitHub((5, "BOARD | Start here", "the board"), (6, "DIRECTIONS | What the owner wants now", board.template())))

    def run_it(self, *words):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["directions.py", *words]), mock.patch.object(directions, "git", return_value=str(self.game)), \
                redirect_stdout(out):
            directions.main()
        return out.getvalue()

    def rows(self):
        return [row for _, row in directions.rows(self.hub.issues[6]["body"])]

    def test_the_guide_and_script_are_installed_and_the_page_is_good(self):
        self.assertTrue({".team/directions.py", ".team/directions.md"} <= set(install.build()))
        self.assertEqual(board.problems(board.template()), [])

    def test_a_page_with_the_owners_name_still_works(self):
        self.hub.write(6, board.template().replace("the owner wants", "Sam wants"))
        self.run_it("--add", "Hat", "--by", "A", "--want", "Tall and pointed")
        self.run_it("--set", "Hat", "--by", "A", "--want", "Blue feather", "--not", "Tall and pointed")
        self.assertEqual(self.rows()[0][:3], ["Hat", "Blue feather", "Tall and pointed"])
        self.assertIn("## What Sam wants now\n\n| Part | What Sam wants now |", board.tidy(self.hub.issues[6]["body"]))
        self.assertIn("Blue feather", self.run_it("hat"))
        for wrong in "| What Kim wants now |", "| What the owner wants now |":
            self.hub.write(6, board.template().replace("the owner wants", "Sam wants").replace("| What Sam wants now |", wrong))
            self.assertIn("needs these columns: Part, What Sam wants now,",
                          self.stopped(self.run_it, "--add", "Hat", "--by", "A", "--want", "Tall"))

    def test_a_second_list_of_directions_is_refused(self):
        table = board.template().split("## ")[1]
        self.hub.write(6, board.template() + "\n## " + table.replace("the owner wants", "Sam wants"))
        before = self.hub.issues[6]["body"]
        self.stopped(self.run_it, "--add", "Hat", "--by", "A", "--want", "Tall")
        self.assertEqual(self.hub.issues[6]["body"], before)

    def test_a_new_direction_replaces_the_old_one_and_names_it(self):
        self.run_it("--add", "Hat", "--by", "A", "--want", "Tall and pointed")
        self.assertEqual(self.rows()[0][:3], ["Hat", "Tall and pointed", "-"])
        told = self.stopped(self.run_it, "--set", "hat", "--by", "A", "--want", "Blue feather")
        self.assertIn("Until now: Tall and pointed", told)
        self.run_it("--set", "hat", "--by", "A", "--want", "Blue feather", "--not", "Tall and pointed", "--where", "#9")
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.rows()[0][:3], ["Hat", "Blue feather", "Tall and pointed"])
        self.assertRegex(self.rows()[0][3], r"^\d{4}-\d\d-\d\d, #9$")
        self.assertEqual(self.hub.issues[5]["body"], "the board")

    def test_a_new_direction_cannot_quietly_lose_an_older_one(self):
        self.run_it("--add", "Hat", "--by", "A", "--want", "Blue feather. Rests on the **head**.", "--not", "The plain one; the upright one")
        new = ["--set", "Hat", "--by", "A", "--want", "Blue feather in navy. Blue feather.", "--not", "The plain one"]
        told = self.stopped(self.run_it, *new)
        self.assertIn("- Rests on the **head**.\n- the upright one\n", told)
        self.assertNotIn("- Blue feather", told)
        self.assertEqual(self.rows()[0][1], "Blue feather. Rests on the **head**.")
        self.run_it("--set", "Hat", "--by", "A", "--want", "Navy. Blue feather, rests on the head", "--not", "The plain one; the upright one", "--drop")
        self.run_it("--set", "Hat", "--by", "A", "--want", "Navy. Blue feather, rests on the head. Small", "--not", "The plain one; the upright one; big")
        self.assertEqual(self.rows()[0][2], "The plain one; the upright one; big")
        self.run_it(*new, "--drop")
        self.assertEqual(self.rows()[0][2], "The plain one")

    def test_a_decision_is_not_kept_by_a_longer_one_that_contains_it(self):
        self.run_it("--add", "Hat", "--by", "A", "--want", "Keep blue. Use wool.")
        new = ["--set", "Hat", "--by", "A", "--want", "Use wool. Keep blueberry dye off the hat.", "--not", "Felt"]
        told = self.stopped(self.run_it, *new)
        self.assertIn("- Keep blue.\n", told)
        self.assertNotIn("- Use wool", told)
        self.assertEqual(self.rows()[0][1], "Keep blue. Use wool.")
        self.run_it("--set", "Hat", "--by", "A", "--want", "use  wool; Tall. Parts named `Boot*`.", "--not", "Felt. Keep blue")
        now = self.rows()[0][1]
        self.assertIn("- Parts named `Boot*`.\n", self.stopped(self.run_it, "--set", "Hat", "--by", "A", "--want", now.replace("*", ""), "--not", "Felt. Keep blue"))
        self.run_it("--set", "Hat", "--by", "A", "--want", now + " Small.", "--not", "Felt. Keep blue")
        self.assertEqual(self.rows()[0][1], now + " Small.")

    def test_a_text_the_table_cannot_hold_is_refused_not_changed(self):
        self.run_it("--add", "Hat", "--by", "A", "--want", "Wool/felt")
        for words in ("--want", "Wool|felt", "--not", "Silk"), ("--want", "Wool/felt", "--not", "Silk|tin"):
            self.assertIn("can't hold a |", self.stopped(self.run_it, "--set", "Hat", "--by", "A", *words))
        self.assertIn("can't hold a |", self.stopped(self.run_it, "--add", "Cap|hood", "--by", "A", "--want", "Wool"))
        self.assertEqual([row[:3] for row in self.rows()], [["Hat", "Wool/felt", "-"]])

    def test_only_the_exact_part_changes(self):
        self.run_it("--add", "Hat colours", "--by", "A", "--want", "Navy")
        told = self.stopped(self.run_it, "--set", "Hat", "--by", "A", "--want", "Red", "--not", "Navy")
        self.assertIn("The parts are: Hat colours", told)
        self.run_it("--add", "Hat", "--by", "A", "--want", "Tall")
        self.assertIn("already has a row", self.stopped(self.run_it, "--add", "**hat**", "--by", "A", "--want", "Short"))
        self.assertEqual([row[1] for row in self.rows()], ["Navy", "Tall"])

    def test_looking_finds_every_part_with_the_word(self):
        self.run_it("--add", "Hat", "--by", "A", "--want", "Tall")
        self.run_it("--add", "Shop", "--by", "A", "--want", "Sells hats", "--not", "Flat props")
        both = self.run_it("hat")
        self.assertIn("Tall", both)
        self.assertIn("Don't use: Flat props", both)
        self.run_it("--add", "Boots", "--by", "A", "--want", "Ones that fit")
        self.assertNotIn("Boots", self.run_it("hat"))
        self.assertIn("The parts are: Hat; Shop; Boots", self.stopped(self.run_it, "boats"))
        self.assertIn("Sells hats", self.run_it())

    def test_two_threads_at_once_both_keep_their_direction(self):
        self.hub.before_edit = lambda text: directions.add(board.tidy(text), "Boat", "Blue sails")
        self.run_it("--add", "Hat", "--by", "A", "--want", "Tall")
        self.assertEqual({row[0] for row in self.rows()}, {"Boat", "Hat"})

    def test_new_makes_one_page_and_no_second(self):
        self.assertIn("already has one", self.stopped(self.run_it, "--new"))
        self.use(FakeGitHub((5, "BOARD | Start here", "the board")))
        self.assertIn("directions.py --new", self.stopped(self.run_it))
        self.assertIn("--add, one part at a time", self.run_it("--new"))
        self.assertTrue(self.hub.issues[9]["title"].startswith("DIRECTIONS |"))
        self.assertEqual(self.hub.pinned, [9])
