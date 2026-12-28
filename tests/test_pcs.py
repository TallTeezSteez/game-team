import io
import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from test_board import FakeGitHub, WithHub, board
from test_team import install
import pcs
import worklog

MT = timezone(timedelta(hours=-7))
NOON = datetime(2026, 1, 10, 12, 0, tzinfo=MT)


class Hub(FakeGitHub):
    """The same fake GitHub, with comments that can be changed and a repo to look at."""
    private, role = True, "OWNER"

    def __init__(self, *issues):
        super().__init__(*issues)
        self.notes, self.repos = [], []

    def __call__(self, root, *args, text=None):
        self.repos.append(os.environ.get("GH_REPO"))
        if args[0] == "repo":
            return json.dumps({"nameWithOwner": "someone/space-game", "isPrivate": self.private})
        if args[0] == "api" and "graphql" not in args:
            if "PATCH" in args:
                self.notes[int(args[3].rsplit("/", 1)[1])]["body"] = text
            elif "POST" in args:
                self.notes.append({"id": len(self.notes), "body": text, "author_association": self.role})
            else:
                return json.dumps(self.notes)
            return "{}"
        if args[1] == "create":
            answer = super().__call__(root, *args, text=text)
            self.pages[9] = [text]
            return answer
        return super().__call__(root, *args, text=text)


class PCs(WithHub):
    def setUp(self):
        super().setUp()
        self.use(Hub((5, "BOARD | Start here", board.template().replace("1. The next job.", "1. 011 Bridge (#11).\n2. 012 Mill (#12). For the gaming PC."))))
        for name, value in (("tools", lambda root: {"System": "Windows", "Unreal": self.unreal}), ("git", lambda *a: str(self.game))):
            patch = mock.patch.object(pcs, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.unreal = "5.8"
        self.homes = {}
        self.on("Main PC")

    def on(self, name):
        """Sit down at this PC."""
        home = self.homes.setdefault(name, self.base / name / ".game-pc")
        home.parent.mkdir(exist_ok=True)
        patch = mock.patch.object(pcs, "HOME", home)
        patch.start()
        self.addCleanup(patch.stop)

    def run_it(self, *words, script=pcs):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["x.py", *words]), mock.patch.object(script, "git", return_value=str(self.game)), redirect_stdout(out):
            script.main()
        return out.getvalue()

    def two(self):
        self.run_it("--add", "Main PC")
        self.on("Gaming PC")
        return self.run_it("--add", "Gaming PC")

    def words(self):
        return {name: word for name, word in re.findall(r"^(\w[\w ]*) \((?:main|helper)\): ([A-Z]+)", self.run_it(), re.M)}

    def page(self):
        return {row[0]: row[1:] for _, row in pcs.rows(board.tidy(self.hub.issues[9]["body"]))}

    def take(self, job="012", by="Space Game: Gaming PC"):
        return self.run_it("--take", job, "--by", by, "--stands", "Started", "--next", "Walls", "--branch", "job/mill", script=board)

    def test_the_guide_and_script_are_installed_and_the_page_is_good(self):
        self.assertTrue({".team/pcs.py", ".team/pcs.md"} <= set(install.build()))
        with pcs.at("a/b"):
            self.assertEqual(board.problems(board.template()), [])
        self.assertIs(board.PAGE, board.BOARD)
        self.assertNotIn("GH_REPO", os.environ)

    def test_any_number_of_pcs_with_one_main(self):
        self.two()
        self.assertEqual(self.page(), {"Main PC": ["main", "go", "the rest", "-"], "Gaming PC": ["helper", "pause", "1", "-"]})
        for name in ("Laptop", "Old PC"):
            self.on(name)
            self.run_it("--add", name)
        self.assertEqual(self.words(), {"Main PC": "READY", "Gaming PC": "YOURS", "Laptop": "YOURS", "Old PC": "YOURS"})
        self.run_it("--add", "Old PC", "--main")
        self.assertEqual([row[:3] for row in self.page().values()], [["helper", "go", "1"], ["helper", "pause", "1"], ["helper", "pause", "1"], ["main", "pause", "the rest"]])
        self.assertIn("is the main PC", self.stopped(self.run_it, "--remove", "Old PC"))
        self.run_it("--remove", "Laptop")
        self.assertNotIn("Laptop", self.page())
        self.assertIn("isn't on the list", self.stopped(self.run_it, "--pause", "Laptop"))
        self.assertIn("on the list as Old PC", self.stopped(self.run_it, "--add", "New"))

    def test_without_a_list_everything_works_as_before(self):
        self.take()
        self.assertFalse(pcs.HOME.exists())
        self.assertEqual(pcs.brief(self.game), [])
        self.assertEqual(self.hub.notes, [])

    def test_hand_over_work_pause_and_another_pc_finishes(self):
        self.two()
        self.assertIn("is using Gaming PC", self.stopped(self.take))  # not offered yet
        self.assertIn("012 Mill", self.hub.issues[5]["body"].split("## Next")[1])
        self.run_it("--go", "--until", "05:00")
        self.assertIn("may build", self.run_it("--go"))
        self.take()
        shown = self.run_it()
        self.assertIn("Gaming PC (helper): WORKING. 1 under way. 1 of 3 jobs", shown)
        self.assertRegex(shown, r"    - \w+: 012 Mill \(#12\)")
        self.assertIn("Main PC (main): READY. May build. 2 of 3 jobs", shown)
        with self.assertRaises(SystemExit) as go:
            self.run_it("--check")
        self.assertEqual(go.exception.code, 0)

        self.assertIn("still has work open", self.run_it("--pause"))
        self.assertEqual(self.words()["Gaming PC"], "SAVING")
        with self.assertRaises(SystemExit) as halt:
            self.run_it("--check")
        self.assertEqual(halt.exception.code, 3)
        self.assertIn("Not taken", self.stopped(self.take, "011"))
        self.assertIn("012 Mill", self.stopped(self.run_it, "--stopped"))
        self.assertIn("still has work open", self.stopped(self.run_it, "--remove", "Gaming PC"))
        self.run_it("--update", "012", "--by", "Space Game: Gaming PC", "--stands", "Stopped halfway, pushed at abc1234", "--next", "FREE TO TAKE: roof", script=board)
        self.assertIn("nothing under way", self.run_it("--stopped"))
        self.assertEqual(self.words()["Gaming PC"], "YOURS")

        self.on("Main PC")
        self.run_it("--take", "012", "--by", "Space Game: Lead", "--from", "Space Game: Gaming PC", "--stands", "Roof", script=board)
        self.assertEqual(self.words(), {"Main PC": "WORKING", "Gaming PC": "YOURS"})
        self.assertIn("3 of 3 jobs", self.run_it())
        self.run_it("--done", "012", "--by", "Space Game: Lead", "--where", "#15", script=board)
        self.assertEqual(self.words()["Main PC"], "READY")

    def test_blocked_work_keeps_the_pc_busy(self):
        self.two()
        self.run_it("--go")
        self.take()
        self.run_it("--update", "012", "--by", "Space Game: Gaming PC", "--stands", "BLOCKED on Gaming PC", script=board)
        self.run_it("--pause")
        self.assertEqual(self.words()["Gaming PC"], "SAVING")

    def test_stopped_forgets_a_job_that_left_the_board(self):
        self.two()
        self.run_it("--go")
        self.take()
        self.hub.write(5, board.template())
        self.assertIn("nothing under way", self.run_it("--stopped"))

    def test_the_owner_wins_when_a_pc_saves_at_the_same_moment(self):
        self.two()
        self.hub.at_edit = lambda body: body.replace("| Main PC | main | go |", "| Main PC | main | off |")
        self.run_it("--go", "Gaming PC")
        self.assertEqual([row[1] for row in self.page().values()], ["off", "go"])

    def test_a_go_never_undoes_a_pause_from_the_same_moment(self):
        self.two()
        self.run_it("--go")
        self.hub.at_edit = lambda body: re.sub(r"(\| Gaming PC \| helper \|) [^|]+", r"\1 pause ", body)
        self.assertIn("Not saved", self.stopped(self.run_it, "--go", "--until", "05:00"))
        self.assertEqual(self.page()["Gaming PC"][1], "pause")
        self.run_it("--go")
        self.hub.at_edit = lambda body: re.sub(r"(\| Gaming PC \| helper \|) [^|]+", r"\1 go until 2036-01-01 05:00 -0700 ", body)
        self.run_it("--pause")
        self.assertEqual(self.page()["Gaming PC"][1], "pause")

    def build(self):
        """Did the wrapper start the build?"""
        with mock.patch.object(worklog, "run", return_value=0) as started, mock.patch.object(worklog, "git", return_value=str(self.game)):
            with mock.patch.object(sys, "argv", ["worklog.py", "run", "build", "--", "x"]), redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as end:
                    worklog.main()
        return started.called, str(end.exception.code)

    def test_a_build_starts_only_where_the_owner_said_go(self):
        self.assertTrue(self.build()[0])  # not on a list: as always
        self.two()
        self.assertFalse(self.build()[0])  # a helper starts paused
        self.run_it("--go")
        self.assertTrue(self.build()[0])
        with mock.patch.object(board, "gh", side_effect=SystemExit("GitHub didn't answer")):
            self.assertTrue(self.build()[0])  # the last word was go
        self.run_it("--pause")
        self.build()
        with mock.patch.object(board, "gh", side_effect=SystemExit("GitHub didn't answer")):
            self.assertFalse(self.build()[0])
            (pcs.HOME / "says").unlink()
            self.assertFalse(self.build()[0])  # never heard anything
        self.run_it("--go")
        gaming = pcs.HOME
        self.on("Main PC")
        self.run_it("--remove", "Gaming PC")
        self.on("Gaming PC")
        self.assertEqual(pcs.HOME, gaming)
        started, why = self.build()
        self.assertFalse(started)
        self.assertIn("isn't on the list of PCs any more", why)
        (gaming / "pc.json").write_text("{", encoding="utf-8")
        self.assertFalse(self.build()[0])

    def test_without_github_an_old_go_never_counts(self):
        away = lambda: mock.patch.object(board, "gh", side_effect=SystemExit("GitHub didn't answer"))
        self.two()
        for word in ("--pause", "--off"):
            self.run_it("--go")
            self.assertTrue(self.build()[0])
            self.run_it(word)  # nothing asks the list between this and the next build
            with away():
                self.assertFalse(self.build()[0], word)
        self.run_it("--go")
        with away():
            self.assertTrue(self.build()[0])
            old = pcs.time.time() - 3700
            os.utime(pcs.HOME / "says", (old, old))
            self.assertFalse(self.build()[0])  # longer ago than an hour
        self.run_it("--go")
        with away():
            self.stopped(self.run_it, "--pause")  # the list can't be changed now, but this PC heard it
            self.assertFalse(self.build()[0])
        self.run_it("--go")
        gaming = pcs.HOME
        self.on("Main PC")
        self.run_it("--remove", "Gaming PC")
        self.on("Gaming PC")
        self.assertFalse(self.build()[0])  # it hears about it
        with away():
            self.assertFalse(self.build()[0])
        (gaming / "pc.json").unlink()
        (gaming / "says").write_text('["gaming pc", "go"]', encoding="utf-8")
        self.run_it("--add", "Laptop")
        with away():
            self.assertFalse(self.build()[0])

    def test_whoever_reads_a_pause_goes_by_it(self):
        """The owner pauses this PC from another one. Only the list was looked at here since, then GitHub is away."""
        away = lambda: mock.patch.object(board, "gh", side_effect=SystemExit("GitHub didn't answer"))
        self.two()
        gaming = pcs.HOME
        for look in (lambda: self.run_it(), lambda: self.run_it("--here"), lambda: pcs.brief(self.game)):
            self.on("Gaming PC")
            self.run_it("--go")
            with away():
                self.assertTrue(self.build()[0])
            self.on("Main PC")
            self.run_it("--pause", "Gaming PC")
            self.on("Gaming PC")
            self.assertEqual(pcs.HOME, gaming)
            look()
            with away():
                self.assertFalse(self.build()[0])
        # a new go that lost against a pause from the same moment
        self.run_it("--go")
        self.hub.at_edit = lambda body: re.sub(r"(\| Gaming PC \| helper \|) [^|]+", r"\1 pause ", body)
        self.assertIn("Not saved", self.stopped(self.run_it, "--go", "--until", "05:00"))
        with away():
            self.assertFalse(self.build()[0])
        # a pause that was read against the old go, and then didn't get through
        self.run_it("--go")
        with mock.patch.object(board, "put", side_effect=SystemExit("GitHub didn't answer")):
            self.stopped(self.run_it, "--pause")
        with away():
            self.assertFalse(self.build()[0])

    def test_ready_to_compile_is_still_work_on_this_pc(self):
        for words in ("Ready to compile", "Ready, only the build left", "Waiting for the compile", "Waiting on Unreal", "Started", "BLOCKED on Gaming PC"):
            self.assertFalse(pcs.RESTING.match(words), words)
        for words in ("Ready", "Ready for Lead at abc1234", "Waiting for the owner", "Stopped halfway, pushed at abc1234", "Nothing started, base abc1234", "Sent abc1234"):
            self.assertTrue(pcs.RESTING.match(words), words)
        self.two()
        self.run_it("--go")
        self.take()
        self.run_it("--update", "012", "--by", "Space Game: Gaming PC", "--stands", "Ready to compile", script=board)
        self.assertIn("still has work open", self.run_it("--pause"))
        self.assertEqual(self.words()["Gaming PC"], "SAVING")

    def test_words_for_every_state(self):
        def word(says, minutes=None, jobs=()):
            card = {"seen": NOON - timedelta(minutes=minutes), "jobs": list(jobs)} if minutes is not None else {}
            return pcs.state(["PC", "helper", says, "1", "-"], card, NOON)[0]
        self.assertEqual([word("go", 5), word("go", 5, ["x"]), word("go", 26), word("go"), word("go", 26, ["x"])], ["Ready", "Working", "Offline", "Offline", "Offline"])
        self.assertEqual([word("pause", 5), word("pause", 5, ["x"]), word("pause", 90, ["x"]), word("pause", 90), word("off", 5)], ["Yours", "Saving", "Look", "Yours", "Off"])
        self.assertEqual([word("go until 2026-01-10 13:00 -0700", 5), word("go until 2026-01-10 11:59 -0700", 5), word("yes please", 5)], ["Ready", "Yours", "Yours"])

    def test_times(self):
        noon = datetime(2026, 1, 10, 12, 0).astimezone()
        for words, day, hour in (("05:00", 11, 5), ("5am", 11, 5), ("5pm", 10, 17), ("12am", 11, 0), ("23:30", 10, 23), ("2026-01-12 06:00", 12, 6)):
            end = pcs.clock(words, noon)
            self.assertEqual((end.day, end.hour), (day, hour), words)
        for words in ("5", "25:00", "13pm", "soon"):
            self.stopped(pcs.clock, words, noon)

    def test_the_last_half_hour(self):
        self.two()
        for minutes, new, old in ((60, False, False), (25, True, False), (10, True, True)):
            says = f"go until {pcs.now() + timedelta(minutes=minutes):{pcs.TIME}}"
            with pcs.at("someone/space-game"):
                board.change(self.game, "x", pcs.say("Gaming PC", says))
            self.assertEqual((bool(pcs.stop(self.game, new=True)), bool(pcs.stop(self.game))), (new, old), minutes)

    def test_shares_links_and_versions(self):
        self.unreal = "5.7"
        shown = self.two()
        self.assertNotIn("isn't the same", shown)
        self.on("Laptop")
        self.unreal = "5.8"
        self.assertIn("Unreal isn't the same everywhere: 5.7, 5.8", self.run_it("--add", "Laptop", "--jobs", "2"))
        self.run_it("--go", "Laptop")
        self.run_it("--linked", "Laptop", "--until", f"{pcs.now() + timedelta(days=3):%Y-%m-%d}")
        shown = self.run_it()
        self.assertIn("Laptop (helper): READY. May build. 2 of 3 jobs", shown)
        self.assertIn("Main PC (main): READY. May build. 1 of 3 jobs", shown)
        self.assertIn("3 days left. LOOK", shown)
        self.run_it("--add", "Laptop", "--jobs", "4")
        self.assertIn("more than the 3 jobs", self.run_it())

    def test_only_people_of_the_project_speak_for_a_pc(self):
        self.two()
        self.run_it("--go")
        for note in self.hub.notes:
            note["author_association"] = "NONE"
        self.assertEqual(self.words(), {"Main PC": "OFFLINE", "Gaming PC": "OFFLINE"})

    def test_one_list_for_several_games(self):
        self.two()
        self.hub.repos.clear()
        self.run_it("--pause")
        self.assertEqual(set(self.hub.repos), {"someone/space-game"})

    def test_a_public_project_gets_a_warning(self):
        self.hub.private = False
        self.assertIn("is public", self.run_it("--add", "Main PC"))

    def test_the_board_ends_with_the_pcs_and_survives_without_the_list(self):
        self.two()
        self.assertIn("Gaming PC: Yours. Paused", self.run_it(script=board))
        self.hub.issues.pop(9)
        self.assertIn("Couldn't read the list of PCs", self.run_it(script=board))
