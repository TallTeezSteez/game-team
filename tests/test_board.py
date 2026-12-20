import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_team import ROOT, install, precheck
import board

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
            return ""
        raise AssertionError(args)

    def write(self, number, text):
        self.issues[number]["body"] = text.rstrip("\n").replace("\n", "\r\n")  # what GitHub may send back
        self.pages[number].insert(0, self.issues[number]["body"])


class Board(unittest.TestCase):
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
        self.assertRegex(body, r"Last updated: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4} by Cannon thread")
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
        start = self.body().replace("1. The next job.", "1. Replace tiles (#20), blocked by #85.\n2. Lamps (#85). After #20.")
        for name in "#85", "Lights (#85)":
            told = self.stopped(board.take, start, name, "A", "a", "b", "job/85")
            self.assertIn("2. Lamps (#85). After #20.", told)
        self.assertIn("| Lamps (#85) |", board.take(start, "Lamps", "A", "a", "b", "job/85"))
        for title in "Tiles (blocked by #85)", "Bridge blocked on #85", "Lantern polish after #85", "Sails #85", "Engine PR #85":
            page = board.take(self.body(), title, "A", "a", "b", "job/tiles")
            self.assertEqual(board.own_issues(title), [], title)
            self.assertIn("isn't under", self.stopped(board.done, page, "#85", "A", "#99"))
        self.hub.write(5, page.replace("Engine PR #85", "Tiles (blocked by #85)"))
        self.assertIn("no issue", self.stopped(board.note, self.game, "Tiles (blocked by #85)", "x"))
        for title in "Block placement (#85)", "Wait animation (#85)", "Waiting for ferry animation (#85)", "Look after the lamps (#85)":
            page = board.take(self.body(), title, "A", "a", "b", "job/block")
            self.assertIn("belongs to", self.stopped(board.take, page, "#85", "B", "a", "b", "job/other"))
            self.assertNotIn("job/block", board.done(page, "#85", "A", "#99"))
            self.hub.write(5, page)
            with mock.patch("builtins.print"):
                board.note(self.game, title, "x")
            self.assertEqual(self.hub.comments[-1][0], 85)
            self.use(FakeGitHub((5, "BOARD | Start here", board.template())))
        for number in "#77", "77":
            self.assertIn("its name too", self.stopped(board.take, self.body(), number, "A", "a", "b", "job/77"))
        for title in "**011** Shops, pages (#85, #86, PR #93)", "Shops (#85 and #86), after #20":
            self.assertEqual(board.own_issues(title), ["85", "86"], title)

    def test_an_issue_number_only_means_the_job_that_owns_it(self):
        mentions = ("#85 follow-up", "#85: follow-up", "Follow-up #85", "Follow #85 up", "#85", "**#85** follow-up", "(after #85) Follow-up",
                    "Follow-up (see #85)", "PR #85 follow-up", "Follow-up (PR #85)", "#85, #84 follow-up", "`#85` follow-up")
        for mention in mentions:
            for title in (f"{mention} (#86)", mention):
                with self.subTest(title):
                    page = board.take(self.body(), title, "B", "a", "b", "job/mention") if title != "#85" else \
                        board.take(self.body(), "x", "B", "a", "b", "job/mention").replace("| x |", "| #85 |")
                    self.assertIsNone(board.job(page, "#85"))
                    both = board.take(page, "Block placement (#85)", "A", "a", "b", "job/block")
                    self.assertEqual(board.job(both, "#85")[1][0], "Block placement (#85)")
                    waiting = self.body().replace("1. The next job.", f"1. {title}. Soon.")
                    self.assertIn("Next has:", self.stopped(board.take, waiting, "#85", "A", "a", "b", "job/85"))
        two = board.take(board.take(self.body(), "A part (#85)", "A", "a", "b", "j/1"), "B part", "B", "a", "b", "j/2").replace("B part", "B part (#85)")
        self.assertIn("could mean: A part (#85); B part (#85)", self.stopped(board.job, two, "#85"))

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
        waiting = self.body().replace("1. The next job.", "1. **014** Music (#92). After 011.\n2. **014** Sounds (#92). Later.")
        page = board.take(waiting, "Music", "A", "a", "b", "job/music")
        for name in "014 Add a volume control (#92)", "014 Volume", "Volume (#92)", "**014** Volume (#92, PR #93)":
            told = self.stopped(board.take, page.replace("1. **014** Sounds (#92). Later.", ""), name, "B", "a", "b", "job/volume")
            self.assertIn("Doing now already has **014** Music (#92), by A", told)
        for who in "A", "B":
            told = self.stopped(board.take, page, "014", who, "a", "b", "job/x")
            self.assertIn("under way as **014** Music (#92), by A, and also waiting in Next as **014** Sounds (#92)", told)
        self.assertIn("| **014** Music (#92) | Mixed |", board.take(page, "**014** Music (#92)", "A", "Mixed"))
        self.assertIn("| **014** Music (#92) | Mixed |", board.update(page, "014", "A", "Mixed"))
        both = board.take(page, "Sounds", "B", "a", "b", "job/sounds")  # a second part that was waiting in Next is meant to be there
        self.assertIn("| **014** Sounds (#92) | a |", both)
        over = board.done(page.replace("1. **014** Sounds (#92). Later.", ""), "014", "A", "#93")
        for name in "**014** Music (#92)", "Music", "014", "014 music":
            self.assertIn("Done already has **014** Music (#92)", self.stopped(board.take, over, name, "B", "a", "b", "job/again"))
        self.assertIn("014 Music, part 2", board.take(over, "014 Music, part 2", "B", "a", "b", "job/again"))

    def test_finished_jobs_that_share_a_row_do_not_start_again(self):
        row = "| Dec 19 | **008** First choice, **007** Storm Wolf, then rest | #44 |\n| Dec 19 | **012** Closer outfits, and speeds. **In the launcher** | #90 |\n"
        over = self.body().replace("| When | What | Where |\n|---|---|---|\n", "| When | What | Where |\n|---|---|---|\n" + row)
        for name in "007 Storm Wolf", "007", "008 First choice", "First choice", "012 Closer outfits, and speeds", "Closer outfits, and speeds", "012 Faster":
            self.assertIn("Done already has", self.stopped(board.take, over, name, "A", "a", "b", "job/x"), name)
        self.assertIn("Done already has **012**", self.stopped(board.take, over, "Outfit tweaks (#90)", "A", "a", "b", "job/x"))
        page = board.done(board.take(self.body(), "Shared board (#95)", "A", "a", "b", "job/x"), "#95", "A", "PR #96")
        self.assertIn("Done already has Shared board", self.stopped(board.take, page, "Board care (#95)", "B", "a", "b", "job/y"))
        self.assertIn("| Outfit tweaks, part 2 (#90) | a |", board.take(over, "Outfit tweaks, part 2 (#90)", "A", "a", "b", "job/x"))
        self.assertIn("| 007 Storm Wolf, part 2 | a |", board.take(over, "007 Storm Wolf, part 2", "A", "a", "b", "job/x"))

    def test_taking_a_job_keeps_what_next_said(self):
        waiting = self.body().replace("1. The next job.", "1. **014** Music (#92). Starts after 011 merges.")
        self.assertIn("| **014** Music (#92) | a | Read the issue. Next said: Starts after 011 merges. | job/x | A |",
                      board.take(waiting, "014", "A", "a", "Read the issue.", "job/x"))

    def test_a_save_cannot_hide_a_job(self):
        good = self.body().replace("1. The next job.", "1. Sails.\n2. Ropes.")
        good = good.replace("|---|---|---|---|---|\n", "|---|---|---|---|---|\n" + ROW.format("A", "job/a") + ROW.format("B", "job/b"))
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
        self.assertFalse(self.copy.exists())
        board.edit(self.game, self.copy)
        self.assertIn("Sails", self.copy.read_text(encoding="utf-8"))
        self.add_rows(self.copy, ("Ropes", "job/ropes"))
        real = board.put

        def slow(*args):
            answer = real(*args)
            self.copy.write_text("added during the save", encoding="utf-8")
            return answer
        with mock.patch.object(board, "put", slow):
            self.assertIn("still there", self.stopped(board.save, self.game, self.copy, "A"))
        self.assertIn("Ropes", self.body())
        self.assertEqual(self.copy.read_text(encoding="utf-8"), "added during the save")
        notes = self.base / "notes.md"
        notes.write_text("my own notes", encoding="utf-8")
        self.assertIn("new file name", self.stopped(board.edit, self.game, notes))

    def test_the_same_question_is_asked_once(self):
        asked = board.ask(self.body(), "Blue or red sails?")
        self.assertIn("already", self.stopped(board.ask, asked, "Blue or  red sails?"))

    def test_a_short_word_does_not_end_the_name(self):
        for title in "**048** Add a Dr. Mira greeting (#99)", "Ms. Bell vs. the storm (#99)", "Version 1.2 (#99)":
            waiting = self.body().replace("1. The next job.", f"1. {title}. After 011. Then Dr. Mira.")
            for name in board.names(title):
                self.assertIn(f"| {title} | a |", board.take(waiting, name, "A", "a", "b", "job/mira"))

    def test_a_name_that_could_end_in_two_places_is_not_guessed(self):
        for line in "049 Signs for Bell St. Reuse the market signs (#100).", "049 A St. Mira greeting (#99). After 011.", "049 Ship no. 2 (#99)", "049 Signs, posts etc. for the pier (#99)", "049 Sails. Like the lamps (#85)":
            waiting = self.body().replace("1. The next job.", f"1. {line}")
            self.assertIn("Make that clear there first", self.stopped(board.take, waiting, "049", "A", "a", "b", "job/signs"))
        waiting = self.body().replace("1. The next job.", "1. 049 Signs for Bell St.")
        self.assertIn("| 049 Signs for Bell St | a |", board.take(waiting, "049", "A", "a", "b", "job/signs"))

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
        about = {board.answered: lambda text: board.about_box(text, "Waiting on Wyatt", *args),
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
        start = board.take(self.body(), "**012** Walk (#90)", "Lead", "Started", "Go", "job/walk")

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
            "update": (lambda: self.do(board.update, "#90", "Lead", "Further", by="Lead"), has("Walk", 1, "Further"), "Further"),
            "take": (lambda: self.do(board.take, "Mine", "Lead", "a", "b", "job/mine", by="Lead"), has("Mine"), "job/mine"),
            "pick up": (lambda: self.do(board.take, "#90", "New", "Taking over", None, None, "Lead", by="New"), has("Walk", 1, "Taking over"),
                        "Taking over"),
            "long name": (lambda: self.do(board.take, "Mine", "Lead", "a", "b", "job/mine", by="L" * 400), has("Mine"), "job/mine"),
            "done": (lambda: self.do(board.done, "012", "Lead", "#91", by="Lead"), lambda page: "#91" in page and not has("Walk")(page), "#91"),
            "save": (whole_page, has("Mine"), "job/mine"),
        }
        rivals = {
            "new job": (lambda: self.do(board.take, "Sails", "B", "a", "b", "job/sails", by="B"), has("Sails"), "job/sails"),
            "takeover": (lambda: self.do(board.take, "#90", "Other", None, None, None, "Lead", by="Other"), has("Walk", 4, "Other"), "| Other |"),
            "same branch": (lambda: self.do(board.take, "Ropes", "D", "a", "b", "job/mine", by="D"), has("Ropes"), "| Ropes |"),
            "same job": (lambda: self.do(board.take, "Mine", "E", "c", "d", "job/other", by="E"), has("Mine", 4, "E"), "job/other"),
            "fills the page": (lambda: self.do(filler, by="F"), lambda page: "zzzz" in page, "zzzz"),
            "owner's news": (lambda: self.do(board.update, "#90", "Lead", "Rigged", by="Lead"), has("Walk", 1, "Rigged"), "Rigged"),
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
        start = start.replace("## Waiting on Wyatt", "- [ ] A step that proves sails.\n\n## Waiting on Wyatt")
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
        start = board.take(board.template(), "Walk", "A", "Started", "Go", "job/walk")

        def whole_page():
            board.edit(self.game, self.copy)
            self.add_rows(self.copy, ("Mine", "job/mine"))
            board.save(self.game, self.copy, "A")

        ours = (lambda: self.do(board.ask, "Mine?"), lambda: self.do(board.update, "Walk", "A", "Further"),
                lambda: self.do(board.take, "Mine", "A", "a", "b", "job/mine"), lambda: self.do(board.done, "Walk", "A", "#91"), whole_page)
        rivals = ((lambda: self.do(board.ask, "Rival question?", by="B"), "Rival question?"),
                  (lambda: self.do(board.take, "Ropes", "B", "a", "b", "job/mine", by="B"), "| Ropes |"),
                  (lambda: self.do(board.update, "Walk", "A", "Rigged"), "| Rigged |"))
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
        self.hub.write(5, self.body().replace("1. The next job.", "1. **012** Walk (#90). After 011.\n2. **013** Run (#9)."))
        self.do(board.take, "012", "A", "Started", "Go", "job/walk")
        self.assertIn("| **012** Walk (#90) | Started |", self.body())
        self.assertIn("## Next\n\n1. **013** Run (#9).\n", self.body())

    def test_unclear_or_missing_jobs_stop(self):
        self.started()
        self.do(board.take, "**013** Cannon smoke (#9)", "B", "Started", "Draw", "job/smoke")
        for name in ("cannon", "99", ""):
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
        self.assertIn("## Waiting on Wyatt\n\n- [ ] Is the bear right?\n\n", self.body())
        self.do(board.answered, "bear")
        self.assertIn("## Waiting on Wyatt\n\n- [ ] Nothing yet.\n\n", self.body())
        self.do(board.goal, "a step that proves")
        self.assertIn("- [x] A step that proves it", self.body())
        self.stopped(self.do, board.goal, "a step that proves")

    def test_helper_note_goes_to_the_jobs_issue(self):
        self.started()
        before = self.body()
        with mock.patch("builtins.print"):
            board.note(self.game, "012", "Barrel done at abc1234")
        self.assertEqual(self.hub.comments, [(7, "Barrel done at abc1234\n")])
        self.assertEqual(self.body(), before)
        self.do(board.take, "**011** Shops (#85, #86, PR #93)", "A", "Started", "Go", "job/shops")
        self.assertIn("2 issue", self.stopped(board.note, self.game, "011", "x"))
        with mock.patch("builtins.print"):
            board.note(self.game, "#86", "Page done")
        self.assertEqual(self.hub.comments[-1], (86, "Page done\n"))
        self.assertIn("2 issue", self.stopped(board.note, self.game, "**011** Shops (#85, #86, PR #93)", "x"))
        self.do(board.take, "Engine PR #94", "A", "Started", "Go", "job/engine")
        self.do(board.take, "Engine pull request #94", "A", "Started", "Go", "job/engine-2")
        for name in "Engine PR #94", "Engine PR **#94**", "Engine pull request #94":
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
