import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from test_team import ROOT, install, precheck
import board
import pcs

board.GUIDE = ROOT / "team/shared/board.md"  # the installer puts it beside the script

board_time = board.datetime(2026, 1, 1).astimezone()
ROW = "| {} | Started | Test it | {} | Thread |\n"


class FakeGitHub:
    """Answers the few gh calls the script makes, from memory."""

    def __init__(self, *issues):
        self.issues = {n: {"number": n, "title": t, "url": f"https://example.com/issues/{n}", "body": b} for n, t, b in issues}
        self.pinned, self.comments, self.pulls, self.before_edit, self.at_edit = [], [], [], None, None
        self.pages = {n: [b] for n, _, b in issues}

    def __call__(self, root, *args, text=None):
        action = args[1]
        if args[0] == "pr":
            return json.dumps(self.pulls)
        if action == "comment":
            self.comments.append((int(args[2]), text))
            return "https://example.com/comment\n"
        if action == "list":
            return json.dumps(list(self.issues.values()))
        if action == "view" and self.before_edit:  # another thread gets in first, once
            rival, self.before_edit = self.before_edit, None
            answer = json.dumps(self.issues[int(args[2])])
            self.write(int(args[2]), rival(self.issues[int(args[2])]["body"]))
            return answer
        if action == "view" and int(args[2]) not in self.issues:
            raise SystemExit("GitHub said no: not found")
        if action == "view":
            return json.dumps(self.issues[int(args[2])])
        if args[0] == "api":
            number = int(next(a for a in args if a.startswith("number=")).split("=")[1])
            nodes = [{"diff": page} for page in self.pages[number]]
            return json.dumps({"data": {"repository": {"issue": {"userContentEdits": {"nodes": nodes}}}}})
        if action == "edit":
            if self.at_edit:  # another thread saves between our last look and our save
                rival, self.at_edit = self.at_edit, None
                self.write(int(args[2]), rival(board.tidy(self.issues[int(args[2])]["body"])))
            self.write(int(args[2]), text)
            return ""
        if action == "create":
            self.issues[9] = {"number": 9, "title": args[3], "url": "https://example.com/issues/9", "body": text}
            return "https://example.com/issues/9\n"
        if action == "close":
            self.issues.pop(int(args[2]))
            return ""
        if action == "pin":
            self.pinned.append(int(args[2]))
            self.issues[int(args[2])]["isPinned"] = True
            return ""
        raise AssertionError(args)

    def write(self, number, text):
        self.issues[number]["body"] = text.rstrip("\n").replace("\n", "\r\n")  # what GitHub may send back
        self.pages[number].insert(0, self.issues[number]["body"])


def older(page):
    """A board from before it had the part for jobs that wait for a test."""
    start = page.index("## Waiting for test")
    return page[:start] + page[page.index("## Next"):]


class WithHub(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.game = self.base / "game"
        self.game.mkdir()
        self.copy = self.base / "board.md"
        quick = mock.patch.object(board.time, "sleep")
        quick.start()
        self.addCleanup(quick.stop)
        plain = mock.patch.dict(os.environ)  # these tests may run in a T3 Code chat themselves
        plain.start()
        self.addCleanup(plain.stop)
        os.environ.pop("T3CODE_THREAD_ID", None)
        alone = mock.patch.object(pcs, "HOME", self.base / "nobody")  # and on a PC that is on a real list
        alone.start()
        self.addCleanup(alone.stop)
        self.use(FakeGitHub((3, "A normal job", "x"), (5, "BOARD | Start here", board.template())))

    def use(self, hub):
        self.hub = hub
        patch = mock.patch.object(board, "gh", hub)
        patch.start()
        self.addCleanup(patch.stop)

    def stopped(self, what, *args):
        with self.assertRaises(SystemExit) as stop:
            what(*args)
        return str(stop.exception)


class Board(WithHub):
    def add_rows(self, path, *rows):
        line = "|---|---|---|---|---|\n"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(line, line + "".join(ROW.format(*row) for row in rows), 1), encoding="utf-8")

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
        self.assertRegex(body, r"Last updated: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4} by Cannon thread")
        self.assertEqual(self.hub.issues[3]["body"], "x")
        self.copy = self.copy.with_name("second.md")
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

    def test_a_job_goes_to_the_second_pc_and_back(self):
        page = board.template().replace("1. The next job.", "1. 011 Bridge (#11).\n2. 012 Mill interior (#12). For the gaming PC.")
        self.assertEqual(board.problems(page), [])
        there = board.take(page, "012", "Space Game: gaming PC", "Started", "Walls", "job/mill")
        self.assertIn("| 012 Mill interior (#12) | Started | Walls. Next said: For the gaming PC. | job/mill | Space Game: gaming PC |", there)
        self.assertIn("belongs to the thread", self.stopped(board.update, there, "012", "Space Game: Lead", "x"))
        parked = board.update(there, "012", "Space Game: gaming PC", "Stopped halfway, pushed at abc1234", "FREE TO TAKE: the roof")
        back = board.take(parked, "012", "Space Game: Lead", "Roof under way", "Hand in", giver="Space Game: gaming PC")
        self.assertIn("| 012 Mill interior (#12) | Roof under way | Hand in | job/mill | Space Game: Lead |", back)
        self.assertEqual(board.problems(back), [])

    def test_batch_signoff_leaves_later_work_open(self):
        page = board.take(board.template(), "Bridge", "Lead", "In play at abc1234", "Check", "job/bridge")
        page = board.take(page, "Batch check 123", "Lead", "Testing abc1234", "Sign off", "batch/123")
        page = board.take(page, "Mill", "Lead", "In play at def5678", "Check", "job/mill")
        self.hub.write(5, page)
        self.assertEqual(precheck.on_board(self.game, "batch/123", gate=True), [])
        self.assertEqual(precheck.on_board(self.game, "play", gate=True)[0][0], "FAIL")
        for job in ("Bridge", "Batch check 123"):
            page = board.done(page, job, "Lead", "#20")
        self.assertEqual([row[0] for _, row in board.table(page, "Doing now")], ["Mill"])
        self.assertEqual(board.problems(page), [])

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
        self.assertTrue(board.problems(good.replace("| Next step |", "| Later |")))
        self.assertTrue(board.problems(good.replace(line, "", 1)))
        self.assertTrue(board.problems(good.replace("|---|---|---|\n\n## Watch", "\n## Watch")))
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

    def test_two_new_boards_at_once_leave_one(self):
        self.use(FakeGitHub((3, "A normal job", "x")))

        def gh(root, *args, text=None):
            answer = self.hub(root, *args, text=text)
            if args[1] == "create":
                self.hub.issues[8] = {"number": 8, "title": "BOARD | theirs", "url": "u", "body": board.template()}
            return answer

        with mock.patch.object(board, "gh", gh):
            self.assertIn("#8", self.stopped(board.new, self.game))
        self.assertEqual(board.need(self.game)["number"], 8)

    def test_new_again_pins_a_board_that_was_never_pinned(self):
        self.assertIn("already", self.stopped(board.new, self.game))
        self.assertEqual(self.hub.pinned, [5])

    def test_ensure_targets_origin_and_reuses_the_board_without_repinning(self):
        (self.game / ".git").mkdir()
        self.use(FakeGitHub())
        with mock.patch.object(board, "git") as git, mock.patch.object(board, "gh", wraps=self.hub) as gh:
            for origin in ("https://github.com/org/game.git", "git@github.com:org/game.git",
                           "ssh://git@github.com/org/game"):
                git.return_value = origin
                board.ensure(self.game)
            git.assert_called_with(self.game, "remote", "get-url", "origin")
            for call in gh.call_args_list:
                self.assertEqual(call.args[call.args.index("--repo") + 1], "github.com/org/game")
        self.assertEqual(self.hub.pinned, [9])
        self.assertEqual(len(self.hub.issues), 1)

    def test_ensure_waits_for_github_and_never_guesses_between_boards(self):
        (self.game / ".git").mkdir()
        with mock.patch.object(board, "git") as git, mock.patch.object(board, "gh", wraps=self.hub) as gh:
            for origin in ("", "https://github.com.example.org/org/game", "../game", "git@other.org:org/game"):
                git.return_value = origin
                self.assertIn("origin", self.stopped(board.ensure, self.game))
            gh.assert_not_called()
            git.return_value = "https://github.com/org/game"
            self.hub.issues[5]["isPinned"] = False
            board.ensure(self.game)
            self.assertEqual(self.hub.pinned, [5])
            self.hub.issues[6] = dict(self.hub.issues[5], number=6)
            self.assertIn("more than one", self.stopped(board.ensure, self.game))
            self.assertEqual(set(self.hub.issues), {3, 5, 6})

    def test_ensure_refuses_a_nested_game_with_only_a_parent_repo(self):
        with mock.patch.object(board, "gh") as gh, mock.patch.object(Path, "cwd", return_value=self.game / "nested"):
            self.assertIn("Git root", self.stopped(self.run_main, "--ensure"))
            self.assertIn("Git root", self.stopped(board.ensure, self.game))
            gh.assert_not_called()

    def test_first_successful_test_retries_missing_origin_once(self):
        (self.game / ".git").mkdir()
        note = self.base / "note"
        note.write_text(json.dumps({"tool": str(ROOT / "launcher/launcher.py")}), encoding="utf-8")
        main = runpy.run_path(str(ROOT / "team/launcher.py"))["main"]
        self.use(FakeGitHub())
        with mock.patch.object(board, "git", return_value="") as git, mock.patch("subprocess.run") as run, \
                mock.patch.dict(main.__globals__, GAME=self.game, NOTE=note), mock.patch.object(sys, "path", sys.path[:]), \
                mock.patch.dict(sys.modules, worklog=mock.Mock(), tidy=mock.Mock()):
            self.assertIn("origin", self.stopped(board.ensure, self.game))
            self.assertTrue(board.pending_board(self.game).is_file())
            git.return_value = "git@github.com:org/game.git"
            run.return_value.returncode = 1
            self.assertEqual(main(["test"]), 1)
            run.return_value.returncode = 0
            self.assertEqual(main(["official"]), 0)
            self.assertFalse(self.hub.issues)
            self.assertEqual(main(["test"]), 0)
            self.assertEqual(self.hub.pinned, [9])
            self.assertFalse(board.pending_board(self.game).exists())
            git.reset_mock()
            self.assertEqual(main(["test"]), 0)
            git.assert_not_called()

    def test_an_answer_cut_short_still_names_the_rival(self):
        for cut in "", "{}", "[]", "null", '{"number": 5}':
            with self.subTest(cut):
                self.use(FakeGitHub((5, "BOARD | Start here", board.template())))
                self.cut_short(cut)

    def cut_short(self, cut):
        answers, hub = [], self.hub

        def outer(root, *args, text=None):
            if getattr(self, "inside", False):
                return hub(root, *args, text=text)
            if args[1] == "edit" and not answers:
                self.inside = True
                self.do(board.ask, "Rival good save?", by="B")
                self.inside = False
                answers.append("rival")
            elif args[1] == "view" and answers == ["rival"]:
                answers.append("cut")
                return cut
            return hub(root, *args, text=text)

        with mock.patch.object(board, "gh", outer), mock.patch("builtins.print"):
            self.assertIn("Rival good save?", self.stopped(self.do, board.ask, "Mine?"))

    def test_an_old_version_is_not_mistaken_for_this_save(self):
        self.started()
        with mock.patch.object(board, "datetime") as clock, mock.patch("builtins.print") as printed:
            clock.now.return_value = board_time
            for stands in ("Ready", "Rigged", "Ready"):
                self.do(board.update, "012", "Cannon chat", stands)
            printed.reset_mock()

            def gh(root, *args, text=None):
                if args[1] == "edit":
                    raise SystemExit("GitHub didn't answer")
                return self.hub(root, *args, text=text)

            with mock.patch.object(board, "gh", gh):
                self.assertIn("may not be saved", self.stopped(self.do, board.update, "012", "Cannon chat", "Rigged"))
            self.assertFalse(printed.called)

    def test_a_job_leaves_next_or_is_refused(self):
        start = self.body().replace("1. The next job.", "1. Sails. After 011.\n2. Sails repair.\n3. Ropes one.\n4. Ropes two.")
        taken = board.take(start, "Sails", "A", "a", "b", "job/sails")
        self.assertIn("## Next\n\n1. Sails repair.\n", taken)
        self.assertIn("3. Ropes one.\n4. Ropes two.", self.stopped(board.take, start, "Ropes", "A", "a", "b", "job/ropes"))
        self.assertIn("nothing to take over", self.stopped(board.take, start, "Sails", "A", "a", "b", "job/sails", "B"))

    def test_a_mentioned_issue_is_not_the_job(self):
        start = self.body().replace("1. The next job.", "1. Replace tiles (#20), blocked by #35.\n2. Lamps (#35). After #20.")
        for name in "#35", "Lights (#35)":
            told = self.stopped(board.take, start, name, "A", "a", "b", "job/35")
            self.assertIn("2. Lamps (#35). After #20.", told)
        self.assertIn("| Lamps (#35) |", board.take(start, "Lamps", "A", "a", "b", "job/35"))
        for title in "Tiles (blocked by #35)", "Bridge blocked on #35", "Lantern polish after #35", "Sails #35", "Engine PR #35":
            page = board.take(self.body(), title, "A", "a", "b", "job/tiles")
            self.assertEqual(board.own_issues(title), [], title)
            self.assertIn("isn't under", self.stopped(board.done, page, "#35", "A", "#39"))
        self.hub.write(5, page.replace("Engine PR #35", "Tiles (blocked by #35)"))
        self.assertIn("no issue", self.stopped(board.note, self.game, "Tiles (blocked by #35)", "x"))
        for title in "Block placement (#35)", "Wait animation (#35)", "Waiting for ferry animation (#35)", "Look after the lamps (#35)":
            page = board.take(self.body(), title, "A", "a", "b", "job/block")
            self.assertIn("belongs to", self.stopped(board.take, page, "#35", "B", "a", "b", "job/other"))
            self.assertNotIn("job/block", board.done(page, "#35", "A", "#39"))
            self.hub.write(5, page)
            with mock.patch("builtins.print"):
                board.note(self.game, title, "x")
            self.assertEqual(self.hub.comments[-1][0], 35)
            self.use(FakeGitHub((5, "BOARD | Start here", board.template())))
        for number in "#77", "77":
            self.assertIn("its name too", self.stopped(board.take, self.body(), number, "A", "a", "b", "job/77"))
        for title in "**011** Docks, ropes (#35, #36, PR #33)", "Docks (#35 and #36), after #20":
            self.assertEqual(board.own_issues(title), ["35", "36"], title)

    def test_an_issue_number_only_means_the_job_that_owns_it(self):
        mentions = ("#35 follow-up", "#35: follow-up", "Follow-up #35", "Follow #35 up", "#35", "**#35** follow-up", "(after #35) Follow-up",
                    "Follow-up (see #35)", "PR #35 follow-up", "Follow-up (PR #35)", "#35, #38 follow-up", "`#35` follow-up")
        for mention in mentions:
            for title in (f"{mention} (#36)", mention):
                with self.subTest(title):
                    page = board.take(self.body(), title, "B", "a", "b", "job/mention") if title != "#35" else \
                        board.take(self.body(), "x", "B", "a", "b", "job/mention").replace("| x |", "| #35 |")
                    self.assertIsNone(board.job(page, "#35"))
                    both = board.take(page, "Block placement (#35)", "A", "a", "b", "job/block")
                    self.assertEqual(board.job(both, "#35")[1][0], "Block placement (#35)")
                    waiting = self.body().replace("1. The next job.", f"1. {title}. Soon.")
                    self.assertIn("Next has:", self.stopped(board.take, waiting, "#35", "A", "a", "b", "job/35"))
        two = board.take(board.take(self.body(), "A part (#35)", "A", "a", "b", "j/1"), "B part", "B", "a", "b", "j/2").replace("B part", "B part (#35)")
        self.assertIn("could mean: A part (#35); B part (#35)", self.stopped(board.job, two, "#35"))

    def test_a_name_only_means_the_job_it_belongs_to(self):
        for other in "Sails repair", "Rigging after Sails", "Rigging (needs Sails)", "012 Sails repair (#7)", "Sails, part 2 (#7)":
            page = board.take(self.body(), other, "A", "a", "b", "job/other")
            self.assertIn("isn't under", self.stopped(board.done, page, "Sails", "A", "#9"))
        for name in "012", "sails", "**Sails** (#7)", "012 Sails", "**012** Sails (#7)", "#7", "job/sails":
            page = board.take(self.body(), "**012** Sails (#7)", "A", "a", "b", "job/sails")
            self.assertNotIn("job/sails", board.done(page, name, "A", "#9"))
            if name != "job/sails" and name != "#7":
                waiting = self.body().replace("1. The next job.", "1. **012** Sails (#7). After 011.")
                self.assertNotIn("1. **012**", board.take(waiting, name, "A", "a", "b", "job/sails"))
                taken = board.take(waiting, name, "A", "a", "b", "job/sails")
                self.assertIn("| **012** Sails (#7) | a |", taken)
                self.assertIn("belongs to", self.stopped(board.take, taken, "**012** Sails (#7)", "B", "a", "b", "job/other"))

    def test_a_job_under_way_or_finished_is_not_started_twice(self):
        waiting = self.body().replace("1. The next job.", "1. **014** Flags (#32). After 011.\n2. **014** Poles (#32). Later.")
        page = board.take(waiting, "Flags", "A", "a", "b", "job/flags")
        for name in "014 Add a taller mast (#32)", "014 Mast", "Mast (#32)", "**014** Mast (#32, PR #33)":
            told = self.stopped(board.take, page.replace("1. **014** Poles (#32). Later.", ""), name, "B", "a", "b", "job/mast")
            self.assertIn("The board already has **014** Flags (#32) under way, by A", told)
        for who in "A", "B":
            told = self.stopped(board.take, page, "014", who, "a", "b", "job/x")
            self.assertIn("under way as **014** Flags (#32), by A, and also waiting in Next as **014** Poles (#32)", told)
        self.assertIn("| **014** Flags (#32) | Painted |", board.take(page, "**014** Flags (#32)", "A", "Painted"))
        self.assertIn("| **014** Flags (#32) | Painted |", board.update(page, "014", "A", "Painted"))
        both = board.take(page, "Poles", "B", "a", "b", "job/sounds")  # a second part that was waiting in Next is meant to be there
        self.assertIn("| **014** Poles (#32) | a |", both)
        over = board.done(page.replace("1. **014** Poles (#32). Later.", ""), "014", "A", "#33")
        for name in "**014** Flags (#32)", "Flags", "014", "014 flags":
            self.assertIn("Done already has **014** Flags (#32)", self.stopped(board.take, over, name, "B", "a", "b", "job/again"))
        self.assertIn("014 Flags, part 2", board.take(over, "014 Flags, part 2", "B", "a", "b", "job/again"))

    def test_finished_jobs_that_share_a_row_do_not_start_again(self):
        row = "| Dec 19 | **008** New oars, **007** Big crab, then rest | #24 |\n| Dec 19 | **012** Louder horns, and bells. **In the demo** | #30 |\n"
        over = self.body().replace("| When | What | Where |\n|---|---|---|\n", "| When | What | Where |\n|---|---|---|\n" + row)
        for name in "007 Big crab", "007", "008 New oars", "New oars", "012 Louder horns, and bells", "Louder horns, and bells", "012 Quieter":
            self.assertIn("Done already has", self.stopped(board.take, over, name, "A", "a", "b", "job/x"), name)
        self.assertIn("Done already has **012**", self.stopped(board.take, over, "Horn tweaks (#30)", "A", "a", "b", "job/x"))
        page = board.done(board.take(self.body(), "Harbour map (#65)", "A", "a", "b", "job/x"), "#65", "A", "PR #66")
        self.assertIn("Done already has Harbour map", self.stopped(board.take, page, "Map care (#65)", "B", "a", "b", "job/y"))
        self.assertIn("| Horn tweaks, part 2 (#30) | a |", board.take(over, "Horn tweaks, part 2 (#30)", "A", "a", "b", "job/x"))
        self.assertIn("| 007 Big crab, part 2 | a |", board.take(over, "007 Big crab, part 2", "A", "a", "b", "job/x"))

    def test_taking_a_job_keeps_what_next_said(self):
        waiting = self.body().replace("1. The next job.", "1. **014** Flags (#32). Starts after 011 merges.")
        self.assertIn("| **014** Flags (#32) | a | Read the issue. Next said: Starts after 011 merges. | job/x | A |",
                      board.take(waiting, "014", "A", "a", "Read the issue.", "job/x"))

    def test_a_save_cannot_hide_a_job(self):
        good = self.body().replace("1. The next job.", "1. Sails.\n2. Ropes.")
        good = good.replace("|---|---|---|---|---|\n", "|---|---|---|---|---|\n" + ROW.format("A", "job/a") + ROW.format("B", "job/b"), 1)
        self.assertEqual(board.problems(good), [])
        for bad in "- Ropes.", "* Ropes.", "Ropes.", "   2. Ropes.", "2) Ropes.":
            self.assertIn("one line that starts with a number", board.problems(good.replace("2. Ropes.", bad))[0])
        for between in "\n", "words\n":
            self.assertIn("in between its rows", board.problems(good.replace("| B |", f"{between}| B |"))[0])

    def test_a_draft_with_changes_is_not_copied_over(self):
        board.edit(self.game, self.copy)
        board.edit(self.game, self.copy)
        self.add_rows(self.copy, ("Sails", "job/sails"))
        draft = self.copy.read_text(encoding="utf-8")
        self.assertIn("aren't saved yet", self.stopped(board.edit, self.game, self.copy))
        self.assertEqual(self.copy.read_text(encoding="utf-8"), draft)
        board.save(self.game, self.copy, "A")
        self.assertIn("with --edit", self.stopped(board.save, self.game, self.copy, "A"))
        self.assertIn("new file name", self.stopped(board.edit, self.game, self.copy))
        self.copy = self.copy.with_name("second.md")
        board.edit(self.game, self.copy)
        self.assertIn("Sails", self.copy.read_text(encoding="utf-8"))
        self.add_rows(self.copy, ("Ropes", "job/ropes"))
        real = board.put

        def slow(*args):
            answer = real(*args)
            self.copy.write_text("added during the save", encoding="utf-8")
            return answer
        with mock.patch.object(board, "put", slow):
            self.assertIn("changed during the save", self.stopped(board.save, self.game, self.copy, "A"))
        self.assertIn("Ropes", self.body())
        self.assertEqual(self.copy.read_text(encoding="utf-8"), "added during the save")
        notes = self.base / "notes.md"
        notes.write_text("my own notes", encoding="utf-8")
        self.assertIn("new file name", self.stopped(board.edit, self.game, notes))

    def test_the_same_question_is_asked_once(self):
        asked = board.ask(self.body(), "Blue or red sails?")
        self.assertIn("already", self.stopped(board.ask, asked, "Blue or  red sails?"))

    def test_a_short_word_does_not_end_the_name(self):
        for title in "**048** Add a Dr. Finn greeting (#39)", "Ms. Reed vs. the rain (#39)", "Version 1.2 (#39)":
            waiting = self.body().replace("1. The next job.", f"1. {title}. After 011. Then Dr. Finn.")
            for name in board.names(title):
                self.assertIn(f"| {title} | a |", board.take(waiting, name, "A", "a", "b", "job/finn"))

    def test_a_name_that_could_end_in_two_places_is_not_guessed(self):
        for line in "049 Signs for Hill St. Reuse the old signs (#70).", "049 A St. Finn greeting (#39). After 011.", "049 Ship no. 2 (#39)", "049 Signs, posts etc. for the pier (#39)", "049 Sails. Like the lamps (#35)":
            waiting = self.body().replace("1. The next job.", f"1. {line}")
            self.assertIn("Make that clear there first", self.stopped(board.take, waiting, "049", "A", "a", "b", "job/signs"))
        waiting = self.body().replace("1. The next job.", "1. 049 Signs for Hill St.")
        self.assertIn("| 049 Signs for Hill St | a |", board.take(waiting, "049", "A", "a", "b", "job/signs"))

    def test_rows_cannot_be_hidden(self):
        self.started()
        page = self.body()
        for old, new in (("| Job |", "```\n| Job |"), ("| Job |", "<!--\n| Job |"), ("| Job |", "<Details>\n\n| Job |"), ("| **012**", "    | **012**")):
            self.assertIn("would hide rows", " ".join(board.problems(page.replace(old, new, 1))))
        self.assertEqual(board.problems(page + "\nUse `gh issue edit 5 --body-file <file>` at <60 fps.\n"), [])

    def test_two_boards_stop(self):
        self.use(FakeGitHub((5, "BOARD | a", ""), (6, "BOARD | b", "")))
        self.assertIn("#5, #6", self.stopped(board.find, self.game))

    # One job from start to finish

    def body(self):
        return self.hub.issues[5]["body"].replace("\r\n", "\n")

    def do(self, how, *args, by="A"):
        about = {board.answered: lambda text: board.about_box(text, "Waiting on the owner", *args),
                 board.goal: lambda text: board.about_box(text, "Goal", *args)}
        if how in (board.take, board.update, board.done):
            about[how] = lambda text: board.about_job(text, args[0])
        board.change(self.game, by, lambda text: how(text, *args), about.get(how))

    def started(self):
        self.do(board.take, "**012** Cannons (#7)", "Cannon chat", "Started", "Model it", "job/cannons")

    def test_a_job_goes_from_next_to_done(self):
        self.hub.write(5, self.body().replace("1. The next job.", "1. **012** Cannons (#7).\n2. **0123** Sails."))
        self.started()
        self.assertIn("| **012** Cannons (#7) | Started | Model it | job/cannons | Cannon chat |", self.body())
        self.assertIn("## Next\n\n1. **0123** Sails.\n", self.body())
        self.do(board.update, "012", "Cannon chat", "Modelled | not tested", "Test it")
        self.assertIn("| Modelled / not tested | Test it |", self.body())
        self.do(board.done, "#7", "Cannon chat", "#8", "Cannons fire")
        self.assertEqual(board.table(self.body(), "Doing now"), [])
        self.assertRegex(self.body(), r"\|---\|---\|---\|\n\| \d{4}-\d\d-\d\d \| Cannons fire \| #8 \|\n")
        self.assertEqual(board.problems(self.body()), [])

    def test_the_board_links_the_chats_that_have_a_job(self):
        (self.base / "userdata").mkdir()
        (self.base / "userdata/environment-id").write_text("pc-1\n", encoding="utf-8")
        os.environ.update(T3CODE_HOME=str(self.base), T3CODE_THREAD_ID="chat-1")
        self.do(board.take, "**012** Cannons (#7)", "Cannon chat", "Started", "Model it", "job/cannons", by="Cannon chat")
        first = "[Cannon chat](https://app.t3.codes/threads/pc-1/chat-1)"
        self.assertRegex(self.body(), r"(?m)^Last updated: .*\n\nChats: " + board.re.escape(first) + r"\n\n## Goal")
        os.environ["T3CODE_THREAD_ID"] = "chat-2"
        self.do(board.take, "Sails", "Sail chat", "Started", "Sew", "job/sails", by="Sail chat")
        self.assertIn(f"Chats: {first} · [Sail chat](https://app.t3.codes/threads/pc-1/chat-2)\n", self.body())
        os.environ["T3CODE_THREAD_ID"] = "chat-1"
        self.do(board.done, "012", "Cannon chat", "#8", by="Cannon chat")
        os.environ["T3CODE_THREAD_ID"] = "chat-3"  # the same name in a new chat takes the old one's place
        self.do(board.update, "Sails", "Sail chat", "Sewn", by="Sail chat")
        self.assertEqual(self.body().count("Chats: "), 1)
        self.assertIn("Chats: [Sail chat](https://app.t3.codes/threads/pc-1/chat-3)\n", self.body())
        self.assertEqual(board.problems(self.body()), [])
        del os.environ["T3CODE_THREAD_ID"]  # another app: the line stays as it is
        self.do(board.update, "Sails", "Sail chat", "Hung", by="Sail chat")
        self.assertIn("pc-1/chat-3", self.body())

    def test_another_chat_picks_it_up_and_owns_it(self):
        self.started()
        self.assertIn("--take", self.stopped(self.do, board.update, "012", "Other chat", "Mine now"))
        self.assertIn("--take", self.stopped(self.do, board.done, "012", "Other chat", "#8"))
        self.assertIn("--from", self.stopped(self.do, board.take, "012", "Other chat"))
        self.assertIn("--from", self.stopped(self.do, board.take, "012", "Other chat", None, None, None, "Third chat"))
        self.do(board.take, "012", "Other chat", None, None, None, "Cannon chat")
        self.assertIn("| Started | Model it | job/cannons | Other chat |", self.body())
        self.assertIn("--take", self.stopped(self.do, board.update, "012", "Cannon chat", "Still me"))
        self.do(board.done, "012", "other · chat", "#8")

    def test_two_chats_at_once_both_land(self):
        self.hub.before_edit = lambda text: board.take(board.tidy(text), "Sails", "B", "Started", "Sew", "job/sails")
        self.started()
        self.assertEqual([board.branch_of(row) for _, row in board.table(self.body(), "Doing now")], ["job/sails", "job/cannons"])

    def test_a_save_that_lands_on_another_keeps_both(self):
        def sails(text):
            return board.take(text, "Sails", "B", "Started", "Sew", "job/sails")

        self.hub.at_edit = sails
        self.started()
        self.assertEqual({board.branch_of(row) for _, row in board.table(self.body(), "Doing now")}, {"job/sails", "job/cannons"})

    def test_a_whole_page_that_lands_on_another_puts_theirs_back(self):
        board.edit(self.game, self.copy)
        self.add_rows(self.copy, ("Cannons", "job/cannons"))
        self.hub.at_edit = lambda text: board.take(text, "Sails", "B", "Started", "Sew", "job/sails")
        self.assertIn("job/sails", self.stopped(board.save, self.game, self.copy, "A"))
        self.assertEqual([board.branch_of(row) for _, row in board.table(self.body(), "Doing now")], ["job/sails"])

    def test_no_update_is_ever_lost_silently(self):
        """Rival saves land before every call to GitHub that each kind of save makes, alone and in pairs.

        Every save that reported success has to be on the page at the end, or be named in a warning. The one
        exception is newer news about the same job from someone who had already read the older news."""
        start = board.take(self.body(), "**012** Paddle (#30)", "Lead", "Started", "Go", "job/paddle")

        def whole_page():
            board.edit(self.game, self.copy)
            self.add_rows(self.copy, ("Mine", "job/mine"))
            board.save(self.game, self.copy, "Lead")

        def has(name, column=0, value=""):
            return lambda page: any(name in r[0] and value in r[column] for _, r in board.table(page, "Doing now"))

        def filler(text):  # leaves no room for anyone else's change
            return text.rstrip() + "\n" + "z" * (board.LIMIT - len(text) - 5) + "\n"

        # what to do, how the page shows it, and the words a warning has to name it with
        ours = {
            "update": (lambda: self.do(board.update, "#30", "Lead", "Further", by="Lead"), has("Paddle", 1, "Further"), "Further"),
            "take": (lambda: self.do(board.take, "Mine", "Lead", "a", "b", "job/mine", by="Lead"), has("Mine"), "job/mine"),
            "pick up": (lambda: self.do(board.take, "#30", "New", "Taking over", None, None, "Lead", by="New"), has("Paddle", 1, "Taking over"),
                        "Taking over"),
            "long name": (lambda: self.do(board.take, "Mine", "Lead", "a", "b", "job/mine", by="L" * 400), has("Mine"), "job/mine"),
            "done": (lambda: self.do(board.done, "012", "Lead", "#31", by="Lead"), lambda page: "#31" in page and not has("Paddle")(page), "#31"),
            "save": (whole_page, has("Mine"), "job/mine"),
        }
        rivals = {
            "new job": (lambda: self.do(board.take, "Sails", "B", "a", "b", "job/sails", by="B"), has("Sails"), "job/sails"),
            "takeover": (lambda: self.do(board.take, "#30", "Other", None, None, None, "Lead", by="Other"), has("Paddle", 4, "Other"), "| Other |"),
            "same branch": (lambda: self.do(board.take, "Ropes", "D", "a", "b", "job/mine", by="D"), has("Ropes"), "| Ropes |"),
            "same job": (lambda: self.do(board.take, "Mine", "E", "c", "d", "job/other", by="E"), has("Mine", 4, "E"), "job/other"),
            "fills the page": (lambda: self.do(filler, by="F"), lambda page: "zzzz" in page, "zzzz"),
            "owner's news": (lambda: self.do(board.update, "#30", "Lead", "Rigged", by="Lead"), has("Paddle", 1, "Rigged"), "Rigged"),
            "question": (lambda: self.do(board.ask, "Is it good?", by="C"), lambda page: "Is it good?" in page, "Is it good?"),
        }

        FIRST_READ = 2  # list the boards, then read the page

        def run(our, plan):
            """plan: {call number: rival}. Returns how many calls ours made, and whether anyone was warned."""
            self.hub, calls, busy, finished, warnings = FakeGitHub((5, "BOARD | Start here", start)), 0, False, [], []
            replaced = set()  # words of older news that was read first

            def attempt(action, there, words):
                try:
                    action()
                    finished.append((there, words))
                except SystemExit as stop:
                    if "put back any" in str(stop):
                        warnings.append(str(stop))

            def gh(root, *args, text=None):
                nonlocal calls, busy
                _, ours_there, our_words = ours[our]
                if not busy:
                    calls += 1
                    if calls in plan:
                        busy, read_ours, before = True, ours_there(self.body()), len(finished)
                        attempt(*rivals[plan[calls]])
                        busy = False
                        if plan[calls] == "owner's news" and len(finished) > before:
                            if calls <= FIRST_READ and our != "save":
                                replaced.add("Rigged")
                            if read_ours and our == "update":
                                replaced.add(our_words)
                return self.hub(root, *args, text=text)

            with mock.patch.object(board, "gh", gh), mock.patch("builtins.print"):
                attempt(*ours[our])
            page, told = self.body(), " ".join(warnings)
            for there, words in finished:
                self.assertTrue(there(page) or words in told or words in replaced, f"{our} with {plan} lost '{words}'\n{told}\n{page}")
            self.assertEqual(board.problems(page), [], (our, plan))
            return calls, bool(told)

        for our in ours:
            alone, _ = run(our, {})
            for first in range(1, alone + 9):
                for one in rivals:
                    self.assertFalse(run(our, {first: one})[1], "Two saves at once should always sort themselves out")
                    for second in range(first + 1, alone + 9):
                        for two in rivals:
                            if two != one:
                                run(our, {first: one, second: two})

    def at_calls(self, ours, plan):
        """Run ours, with plan's rivals landing just before those GitHub calls of the given kind: {("edit", 1): rival}."""
        counts, busy = {}, False

        def gh(root, *args, text=None):
            nonlocal busy
            if not busy:
                counts[args[1]] = counts.get(args[1], 0) + 1
                if (args[1], counts[args[1]]) in plan:
                    busy = True
                    plan[args[1], counts[args[1]]]()
                    busy = False
            return self.hub(root, *args, text=text)

        with mock.patch.object(board, "gh", gh), mock.patch("builtins.print"):
            return self.stopped(ours)

    def test_giving_up_puts_the_last_rival_back(self):
        self.do(board.take, "Sails", "B", "Started", "Sew", "job/sails")
        # the first view is our own first read; each later one checks the page just before a write
        plan = {("view", n): lambda n=n: self.do(board.ask, f"Question {n}?", by="C") for n in range(2, 6)}
        plan["edit", 1] = lambda: self.do(board.update, "Sails", "B", "Rigged", by="B")
        told = self.at_calls(lambda: self.do(board.ask, "Mine?"), plan)
        self.assertIn("Not saved", told)
        self.assertIn("| Rigged |", self.body())
        self.assertNotIn("Mine?", self.body())
        self.assertTrue(all(f"Question {n}?" in self.body() for n in range(2, 6)))

    def test_one_job_added_twice_at_once_keeps_the_first(self):
        told = self.at_calls(lambda: self.do(board.take, "Sails", "A", "Started", "Sew", "job/sails"),
                             {("edit", 1): lambda: self.do(board.take, "Sails", "A", "Rigged", "Sew", "job/sails")})
        self.assertIn("Rigged", told)
        self.assertIn("| Rigged |", self.body())
        self.assertNotIn("| Started |", self.body())

    def test_a_job_finished_during_a_pick_up_stays_finished(self):
        for call in ("view", 2), ("edit", 1):
            self.hub.write(5, board.take(board.template(), "Sails", "B", "Started", "Sew", "job/sails"))
            told = self.at_calls(lambda: self.do(board.take, "Sails", "A", "Mine", "Sew", "job/sails", "B"),
                                 {call: lambda: self.do(board.done, "Sails", "B", "#123", by="B")})
            self.assertIn("not there", told)
            self.assertEqual(board.table(self.body(), "Doing now"), [])
            self.assertIn("#123", self.body())

    def test_a_reworded_line_is_not_checked_off(self):
        start = board.ask(board.template(), "Ship on Friday?")
        start = start.replace("## Waiting on the owner", "- [ ] A step that proves sails.\n\n## Waiting on the owner")
        for how, words, old, new in ((board.answered, "Ship on", "Ship on Friday?", "Ship on Monday?"),
                                     (board.goal, "A step that proves sails", "proves sails.", "proves sails in a storm."),
                                     (board.take, "The next job", "1. The next job.", "1. The next job. Wait for the sails.")):
            args = (words, "A", "a", "b", "job/next") if how is board.take else (words,)
            for call in ("view", 2), ("edit", 1):
                self.hub.write(5, start)
                told = self.at_calls(lambda: self.do(how, *args), {call: lambda: self.do(lambda text: text.replace(old, new), by="B")})
                self.assertIn("another thread changed this", told)
                self.assertIn(new, self.body())
                self.assertNotIn("- [x] A step that proves sails", self.body())

    def test_two_rows_cannot_share_a_name(self):
        self.do(board.take, "Sails", "A", "Started", "Sew", "job/sails")
        board.edit(self.game, self.copy)
        self.add_rows(self.copy, ("**sails**", "job/other"))
        self.assertIn("One job, one row", self.stopped(board.save, self.game, self.copy, "B"))
        self.do(board.take, "Sails repair", "B", "Started", "Sew", "job/repair", by="B")
        self.do(board.update, "Sails", "A", "Further")  # the full name is enough, even when another job starts with it
        self.assertIn("| Sails | Further |", self.body())

    def test_a_github_failure_never_hides_a_loss(self):
        """Any call to GitHub fails, once or for good, whether or not it went through, as a rival lands under ours."""
        start = board.take(board.template(), "Paddle", "A", "Started", "Go", "job/paddle")

        def whole_page():
            board.edit(self.game, self.copy)
            self.add_rows(self.copy, ("Mine", "job/mine"))
            board.save(self.game, self.copy, "A")

        ours = (lambda: self.do(board.ask, "Mine?"), lambda: self.do(board.update, "Paddle", "A", "Further"),
                lambda: self.do(board.take, "Mine", "A", "a", "b", "job/mine"), lambda: self.do(board.done, "Paddle", "A", "#31"), whole_page)
        rivals = ((lambda: self.do(board.ask, "Rival question?", by="B"), "Rival question?"),
                  (lambda: self.do(board.take, "Ropes", "B", "a", "b", "job/mine", by="B"), "| Ropes |"),
                  (lambda: self.do(board.update, "Paddle", "A", "Rigged"), "| Rigged |"))
        for our in ours:
            for rival, words in rivals:
                for broken in range(1, 20):
                    for once in True, False:
                        for lands in True, False:
                            self.hub = FakeGitHub((5, "BOARD | Start here", start))
                            calls, busy, edits = 0, False, 0

                            def gh(root, *args, text=None):
                                nonlocal calls, busy, edits
                                if busy:
                                    return self.hub(root, *args, text=text)
                                calls += 1
                                edits += args[1] == "edit"
                                if args[1] == "edit" and edits == 1:
                                    busy = True
                                    rival()
                                    busy = False
                                if calls == broken or calls > broken and not once:
                                    if lands:
                                        self.hub(root, *args, text=text)
                                    raise SystemExit("GitHub didn't answer")
                                return self.hub(root, *args, text=text)

                            told = ""
                            with mock.patch.object(board, "gh", gh), mock.patch("builtins.print"):
                                try:
                                    our()
                                except SystemExit as stop:
                                    told = str(stop)
                            if edits:
                                self.assertTrue(words in self.body() or words in told or "click 'edited'" in told,
                                                (words, broken, once, lands, told, self.body()))

    def test_whole_page_cannot_change_another_threads_job(self):
        self.started()
        for old, new in (("| Started |", "| Finished |"), ("| Cannon chat |", "| B |"), ("| **012** Cannons (#7) | Started | Model it | job/cannons | Cannon chat |\n", "")):
            board.edit(self.game, self.copy)
            self.copy.write_text(self.copy.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            before = self.body()
            self.assertIn("belongs to", self.stopped(board.save, self.game, self.copy, "B"))
            self.assertEqual(self.body(), before)
            self.copy.unlink()
        board.edit(self.game, self.copy)
        self.copy.write_text(self.copy.read_text(encoding="utf-8").replace("| Started |", "| Finished |"), encoding="utf-8")
        board.save(self.game, self.copy, "Cannon chat")
        self.assertIn("| Finished |", self.body())

    def test_update_keeps_the_owners_name(self):
        self.started()
        self.do(board.update, "012", "cannon - chat!", "Further")
        self.assertIn("| Further | Model it | job/cannons | Cannon chat |", self.body())
        self.assertFalse(board.same("!", "?"))

    def test_taking_from_next_by_number(self):
        self.hub.write(5, self.body().replace("1. The next job.", "1. **012** Paddle (#30). After 011.\n2. **013** Steer (#9)."))
        self.do(board.take, "012", "A", "Started", "Go", "job/paddle")
        self.assertIn("| **012** Paddle (#30) | Started |", self.body())
        self.assertIn("## Next\n\n1. **013** Steer (#9).\n", self.body())

    def test_unclear_or_missing_jobs_stop(self):
        self.started()
        self.do(board.take, "**013** Cannon smoke (#9)", "B", "Started", "Draw", "job/smoke")
        for name in ("cannon", "98", ""):
            self.stopped(self.do, board.update, name, "A", "x")
        self.stopped(self.do, board.take, "New job", "A")
        self.stopped(self.do, board.take, "New job", "A", "Started", "Go", "job/smoke")
        self.stopped(self.do, board.update, "013", "B", "x" * 500)
        self.assertEqual(board.must_have(self.body(), "013")[1][3], "job/smoke")

    def test_questions_and_goal_steps_get_checked_off(self):
        self.do(board.ask, "Is the hat right?")
        self.do(board.ask, "Is the bear right?")
        self.assertNotIn("Nothing yet", self.body())
        self.stopped(self.do, board.answered, "right?")
        self.do(board.answered, "the HAT")
        self.assertIn("## Waiting on the owner\n\n- [ ] Is the bear right?\n\n", self.body())
        self.do(board.answered, "bear")
        self.assertIn("## Waiting on the owner\n\n- [ ] Nothing yet.\n\n", self.body())
        self.do(board.goal, "a step that proves")
        self.assertIn("- [x] A step that proves it", self.body())
        self.stopped(self.do, board.goal, "a step that proves")

    def test_a_session_is_one_line_under_the_goal(self):
        before = self.body()
        when = board.datetime(2026, 1, 31, 9, 5)
        self.do(board.session, "build", "abc1234", when)
        self.assertRegex(self.body(), r"\*\*Goal for now:\*\* .+\n\n\*\*Session:\*\* Building since 2026-01-31 09:05, from abc1234\n\n- \[ \]")
        self.assertEqual(board.problems(self.body()), [])
        self.do(board.session, "test", "", when)
        self.assertEqual(self.body().count("**Session:**"), 1)
        self.assertIn("Testing since 2026-01-31 09:05\n", self.body())
        self.do(board.session, "off")
        self.assertEqual(board.STAMP.sub("", self.body()).strip(), board.STAMP.sub("", before).strip())
        bare = "## Goal\n\n- [ ] A step\n\n## Next\n"
        self.assertEqual(board.session(board.session(bare, "build"), "off"), bare)

    def test_the_board_says_what_a_session_means(self):
        self.do(board.session, "build")
        with mock.patch.object(board, "stale", return_value=[]), mock.patch.object(board, "quiet", return_value=[]), \
                redirect_stdout(io.StringIO()) as said:
            board.show(self.game)
        self.assertRegex(said.getvalue(), r"BUILDING SINCE [\d: -]+: only the short check")

    def test_a_page_with_the_owners_name_still_works(self):
        self.hub.write(5, self.body().replace("Waiting on the owner", "Waiting on Sam"))
        self.assertEqual(board.problems(self.body()), [])
        self.do(board.ask, "Is the hat right?")
        self.do(board.ask, "Is the bear right?")
        self.do(board.answered, "hat")
        self.assertIn("## Waiting on Sam\n\n- [ ] Is the bear right?\n\n", self.body())
        self.assertNotIn("the owner", self.body())
        for wrong in ("Waiting on", "Waiting on the kiln", "Waiting on Sam now"):
            self.assertTrue(board.problems(self.body().replace("Waiting on Sam", wrong)), wrong)

    def test_the_same_part_twice_is_refused(self):
        for again in "Waiting on Sam", "Waiting on Review", "Waiting on the owner", "Doing now":
            self.hub.write(5, board.template().replace("## Next\n", f"## {again}\n\n- [ ] Is the hat right?\n\n## Next\n"))
            before = self.body()
            self.assertIn("exactly one", " ".join(board.problems(before)))
            told = self.stopped(self.do, board.ask, "Is the bear right?")
            self.assertIn(f"'## {again}'", told)
            self.assertIn("use other words", told)
            self.stopped(self.do, board.answered, "hat")
            self.stopped(self.do, board.goal, "a step that proves")
            self.assertEqual(self.body(), before)

    def test_a_built_job_waits_for_the_test_and_can_come_back(self):
        for page in board.template(), older(board.template()):
            self.assertEqual(board.problems(page), [])
            for name in "Mill", "Sails":
                page = board.take(page, f"{name} (#{len(name)})", "Lead", "Started", "Go", f"job/{name.lower()}")
            page = board.built(page, "Mill", "Lead", "In play at abc1234", "Old saves")
            self.assertEqual(board.problems(page), [])
            self.assertEqual([row[0] for _, row in board.table(page, "Doing now")], ["Sails (#5)"])
            self.assertEqual([row for _, row in board.table(page, board.WAITING)], [["Mill (#4)", "In play at abc1234", "Old saves", "job/mill", "Lead"]])
            self.assertEqual(page.count("## Waiting for test"), 1)
            self.assertLess(page.index("## Waiting for test"), page.index("## Next\n"))
            again = board.built(page, "job/mill", "Lead", "In play at def5678", "Old saves")
            self.assertEqual([row[1] for _, row in board.table(again, board.WAITING)], ["In play at def5678"])
            back = board.take(page, "Mill", "Lead", "The save broke", "Mend it")
            self.assertEqual([row[0] for _, row in board.table(back, "Doing now")], ["Sails (#5)", "Mill (#4)"])
            self.assertEqual(board.table(back, board.WAITING), [])
            handed = board.take(page, "Mill", "Lead 2", giver="Lead")
            self.assertEqual([row[4] for _, row in board.table(handed, board.WAITING)], ["Lead 2"])
            finished = board.done(page, "Mill", "Lead", "#20")
            self.assertEqual(board.table(finished, board.WAITING), [])
            self.assertIn("| Mill (#4) | #20 |", finished)

    def test_a_waiting_job_is_still_guarded(self):
        page = board.take(board.template(), "Mill (#4)", "Lead", "Started", "Go", "job/mill")
        page = board.built(page, "Mill", "Lead", "In play at abc1234", "Old saves")
        self.assertIn("belongs to the thread", self.stopped(board.built, page, "Mill", "Someone", "x", "y"))
        self.assertIn("already has", self.stopped(board.take, page, "Windmill (#4)", "Lead", "a", "b", "job/other"))
        twins = board.take(page, "Oars", "Lead", "Started", "Go", "job/oars").replace("job/oars", "job/mill")
        self.assertIn("One job, one branch", " ".join(board.problems(twins)))
        self.hub.write(5, page)
        self.assertEqual(precheck.on_board(self.game, "job/mill", gate=True), [])
        self.assertEqual(board.stale(self.game, page), [])
        board.edit(self.game, self.copy)
        self.copy.write_text(self.copy.read_text(encoding="utf-8").replace("Old saves", "Nothing"), encoding="utf-8")
        self.assertIn("belongs to the thread", self.stopped(board.save, self.game, self.copy, "Someone"))

    def run_main(self, *args):
        with mock.patch.object(board, "git", return_value=str(self.game)), mock.patch("sys.argv", ["board.py", *args]), \
                redirect_stdout(io.StringIO()) as said:
            board.main()
        return said.getvalue()

    def test_done_refuses_a_changed_issue_between_read_and_save(self):
        self.started()
        for n in (7, 8):
            self.hub.issues[n] = dict(self.hub.issues[3], number=n, state="OPEN", isPinned=False)
        self.hub.before_edit = lambda text: text.replace("Cannons (#7)", "Cannons (#8)")
        message = self.stopped(self.run_main, "--done", "Cannons", "--by", "Cannon chat", "--where", "#20")
        self.assertIn("No issue was closed", message)
        self.assertTrue({7, 8} <= self.hub.issues.keys())
        self.assertEqual(board.must_have(self.body(), "Cannons")[1][0], "**012** Cannons (#8)")

    def test_done_keeps_pins_and_full_links(self):
        for pin, link in [(True, ""), (False, "https://github.com/Group/Game/issues/7#issuecomment-9")]:
            with self.subTest(pin=pin):
                self.hub.issues[7] = dict(self.hub.issues[3], number=7, state="OPEN", isPinned=pin,
                                          url="https://github.com/group/game/issues/7")
                self.hub.write(5, board.template().replace("1. The next job.", f"1. The next job. {link}"))
                self.started()
                self.run_main("--done", "Cannons", "--by", "Cannon chat", "--where", "#20")
                self.assertIn(7, self.hub.issues)

    def test_save_cannot_move_someone_elses_row_either_way(self):
        self.started()
        for part in (board.WAITING, "Doing now"):
            path = self.base / (part + ".md")
            board.edit(self.game, path)
            page = path.read_text(encoding="utf-8")
            moved = board.move(page, board.must_have(page, "Cannons")[0], part)
            path.write_text(moved, encoding="utf-8")
            self.assertIn("belongs to", self.stopped(board.save, self.game, path, "Other"))
            board.save(self.game, path, "Cannon chat")
        self.run_main("--take", "Cannons", "--by", "Other", "--from", "Cannon chat")
        self.assertEqual(board.must_have(self.body(), "Cannons")[1][4], "Other")

    @mock.patch.object(board, "quiet", return_value=[])
    def test_legacy_builds_move_before_the_overnight_count(self, _quiet):
        page = board.session(older(board.template()), "build")
        for n in range(9):
            page = board.take(page, f"Ship {n}x", "A", "In play, not fully checked at abc1234", "Saves", f"job/{n}")
        page = board.take(page, "Trees", "B", "Fixing", "Check later", "job/trees")
        page = board.take(page, "Mill", "B", "Started", "Go", "job/mill")
        self.hub.write(5, board.built(page, "Mill", "B", "In play", "Saves"))
        said = self.run_main()
        self.assertIn("10 JOBS WAIT", said)
        self.assertIn("for the night", next(line for line in said.splitlines() if line.startswith("BUILDING SINCE")))
        self.assertEqual([r[0] for _, r in board.table(self.body(), "Doing now")], ["Trees"])
        self.assertEqual(len(board.table(self.body(), board.WAITING)), 10)
        self.assertEqual(len(self.hub.pages[5]), 3)
        self.run_main()
        self.assertEqual(len(self.hub.pages[5]), 3)

    @mock.patch.object(board, "quiet", return_value=[])
    def test_refused_migration_still_shows_the_board(self, _quiet):
        page = board.take(older(board.template()), "Sails", "A", "In play", "Look", "job/sails")
        self.hub.write(5, page)
        with mock.patch.object(board, "put", side_effect=SystemExit("Write refused")):
            said = self.run_main()
        self.assertIn("Write refused", said)
        self.assertIn(page, said)
        self.assertEqual(self.body(), page.strip())

    def test_legacy_migration_keeps_notes_and_leaves_active_repairs_alone(self):
        page = older(board.template())
        for title, status in [("Sails", "In play"), ("Sails (#12)", "In play at abc1234, fixing the door")]:
            page = board.add_row(page, "Doing now", [title, status, "x" * 401, "job/sails", "A"])
        moved = board.move_built(page)
        self.assertEqual([r[0] for _, r in board.table(moved, "Doing now")], ["Sails (#12)"])
        self.assertEqual(board.table(moved, board.WAITING)[0][1][2], "x" * 401)

    def test_done_stops_if_issue_changes_during_write(self):
        self.started()
        self.hub.at_edit = lambda text: text.replace("Cannons (#7)", "Cannons (#8)")
        message = self.stopped(self.run_main, "--done", "Cannons", "--by", "Cannon chat", "--where", "#20")
        self.assertIn("No issue was closed", message)
        self.assertIn("Cannons (#8)", self.body())

    def test_finished_jobs_close_their_own_page(self):
        def issue(number, title="A job", url="issues"):
            self.hub.issues[number] = {"number": number, "title": title, "url": f"https://example.com/{url}/{number}", "body": "x", "state": "OPEN", "isPinned": False}
        issue(7), issue(8), issue(70), issue(20, "A pull request", "pull"), issue(15, "DIRECTIONS | What the owner wants")
        page = board.template()
        for name in "Mill (#7)", "Oars (#8)", "Oars, colours (#80)", "Voices (#15)", "Batch (#20)", "Fog":
            page = board.take(page, name, "Lead", "Started", "After #8" if "colours" in name else "Go", f"job/{len(page)}")
        self.hub.write(5, page)
        self.run_main("--built", "Mill", "--by", "Lead", "--stands", "In play at abc1234", "--next", "Old saves")
        self.assertIn(7, self.hub.issues)
        self.assertIn("Closed #7", self.run_main("--done", "Mill", "--by", "Lead", "--where", "#20"))
        self.assertNotIn(7, self.hub.issues)
        self.assertIn(70, self.hub.issues)
        self.assertIn("#8 stays open", self.run_main("--done", "#8", "--by", "Lead", "--where", "#20"))
        for name in "Voices", "Batch", "Fog":
            self.assertNotIn("Closed", self.run_main("--done", name, "--by", "Lead", "--where", "#20"))
        self.assertTrue({8, 15, 20} <= set(self.hub.issues))
        self.hub.issues.pop(8)  # GitHub can't find the page: the job still counts as finished
        self.assertIn("may still be open", self.run_main("--done", "Oars, colours", "--by", "Lead", "--where", "#20"))
        self.assertEqual(board.jobs(self.body()), [])

    def test_a_pile_that_waits_is_named(self):
        page = board.template()
        for number in range(board.PILE):
            page = board.take(page, f"Job {number}x", "Lead", "Started", "Go", f"job/{number}")
            page = board.built(page, f"Job {number}x", "Lead", "In play", "Saves")
            self.hub.write(5, page)
            with redirect_stdout(io.StringIO()) as said:
                board.show(self.game)
            self.assertEqual("JOBS WAIT FOR A TEST" in said.getvalue(), number == board.PILE - 1)

    def test_helper_note_goes_to_the_jobs_issue(self):
        self.started()
        before = self.body()
        with mock.patch("builtins.print"):
            board.note(self.game, "012", "Barrel done at abc1234")
        self.assertEqual(self.hub.comments, [(7, "Barrel done at abc1234\n")])
        self.assertEqual(self.body(), before)
        self.do(board.take, "**011** Docks (#35, #36, PR #33)", "A", "Started", "Go", "job/docks")
        self.assertIn("2 issue", self.stopped(board.note, self.game, "011", "x"))
        with mock.patch("builtins.print"):
            board.note(self.game, "#36", "Page done")
        self.assertEqual(self.hub.comments[-1], (36, "Page done\n"))
        self.assertIn("2 issue", self.stopped(board.note, self.game, "**011** Docks (#35, #36, PR #33)", "x"))
        self.do(board.take, "Engine PR #34", "A", "Started", "Go", "job/engine")
        self.do(board.take, "Engine pull request #34", "A", "Started", "Go", "job/engine-2")
        for name in "Engine PR #34", "Engine PR **#34**", "Engine pull request #34":
            self.assertIn("no issue", self.stopped(board.note, self.game, name, "x"))

    def test_says_what_was_forgotten(self):
        self.started()
        self.hub.pulls = [{"number": 8, "headRefName": "job/cannons", "state": "MERGED"},
                          {"number": 9, "headRefName": "job/sails", "state": "OPEN"}]
        found = board.stale(self.game, self.body())
        self.assertIn("#8 is merged", found[0])
        self.assertIn("#9 on job/sails", found[1])
        self.hub.pulls.append({"number": 10, "headRefName": "job/cannons", "state": "OPEN"})
        self.assertEqual(len(board.stale(self.game, self.body())), 1)

    def test_a_job_that_stopped_halfway_shows_up(self):
        self.started()
        body = self.body()
        def answer(hours):
            when = datetime.now(timezone.utc) - timedelta(hours=hours)
            return json.dumps({"data": {"repository": {"b0": {"committedDate": when.strftime("%Y-%m-%dT%H:%M:%SZ")}}}})
        with mock.patch.object(board, "gh", return_value=answer(20)):
            self.assertIn("no new commit for 20 hours", board.quiet(self.game, body)[0])
            row = board.table(body, "Doing now")[0][1]
            waiting = body.replace(f"| {row[1]} |", "| In play, not fully checked, abc1234 |")
            self.assertEqual(board.quiet(self.game, waiting), [])
        with mock.patch.object(board, "gh", return_value=answer(2)):
            self.assertEqual(board.quiet(self.game, body), [])
        with mock.patch.object(board, "gh", side_effect=SystemExit("offline")):
            self.assertEqual(board.quiet(self.game, body), [])

    def test_branch_check_knows_the_board(self):
        self.started()
        self.assertEqual(precheck.on_board(self.game, "job/cannons", gate=True), [])
        self.assertEqual(precheck.on_board(self.game, "job/sails")[0][0], "LOOK")
        self.assertEqual(precheck.on_board(self.game, "job/sails", gate=True)[0][0], "FAIL")
        self.hub.issues.pop(5)
        self.assertEqual(precheck.on_board(self.game, "job/sails", gate=True)[0][0], "LOOK")
        with mock.patch.object(board, "gh", side_effect=SystemExit("offline")):
            self.assertEqual(precheck.on_board(self.game, "job/sails")[0][0], "LOOK")


if __name__ == "__main__":
    unittest.main()
