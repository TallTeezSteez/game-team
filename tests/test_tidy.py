"""The clean-up only takes what it may, in every work copy, and the building log and settings can't stop a job."""
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from test_team import GameCase, git, install
import cleanup
import my_team
import share_build
import tidy
import worklog


def quiet(job, *args):
    with redirect_stdout(io.StringIO()) as said:
        job(*args)
    return said.getvalue()


def aged(top, days=300):
    """The folder and everything in it, as if nobody touched it for that long."""
    for path in [*top.rglob("*"), top]:
        if not path.is_symlink():
            os.utime(path, (time.time() - days * 86400,) * 2)
    return top


def item(path, why="old test run"):
    return tidy.Item(path, why, tidy.look(path))


class Tidy(GameCase):
    def setUp(self):
        super().setUp()
        self.put(".gitignore", "Saved/\n__pycache__/\n")
        self.put("Game.uproject", "{}")
        self.put(my_team.PAGE, "| Build folders | Saved, Saved/Foundation | |\n")
        git(self.game, "add", "-A")
        self.released = self.commit("in main and play")
        git(self.game, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.merged = self.commit("in play")
        self.asked = self.commit("asked about")
        git(self.game, "update-ref", "refs/remotes/origin/play", "HEAD")
        self.waiting = self.commit("not merged yet")
        self.board, self.programs = {self.asked}, ["/usr/bin/something"]
        for name, answer in (("on_board", lambda root: self.board), ("running", lambda: self.programs)):
            patch = mock.patch.object(tidy, name, side_effect=answer)
            patch.start()
            self.addCleanup(patch.stop)

    def commit(self, text):
        git(self.game, "commit", "--allow-empty", "-m", text)
        return cleanup.git(self.game, "rev-parse", "--short=7", "HEAD").strip()

    def stage(self, name, note=None, extra=None, place="Saved/Builds", finished=True):
        self.put(f"{place}/{name}/package.log")
        if finished:
            self.put(f"{place}/{name}/Windows/Game.exe")
        if note:
            self.put(f"{place}/{name}/keep.txt", note)
        if extra:
            self.put(f"{place}/{name}/{extra}")
        return aged(self.game / place / name)

    def going(self):
        return {str(path.relative_to(self.game)).replace("\\", "/") for path, *_ in tidy.plan(self.game)[0]}

    def test_builds_that_may_go_and_builds_that_stay(self):
        for place in ("Saved/Builds", "Saved/Foundation/Builds"):
            with self.subTest(place=place):
                cases = [(f"20260101-000001-{self.merged}", None, None, False),
                         (f"20260101-000002-{self.merged}", "job 5", None, False),
                         (f"20260101-000003-{self.waiting}", "job 6", None, True),
                         (f"20260101-000004-{self.merged}", "batch check", None, True),
                         (f"20260101-000005-{self.released}", "Batch: check", None, False),
                         (f"20260101-000006-{self.merged}", "ALWAYS, old saves", None, True),
                         ("20260101-000007-ffffff0", "nobody knows this commit", None, True),
                         (f"20260101-000008-{self.merged}", None, "verified.txt", True),
                         (f"20260101-000009-{self.asked}", None, None, True),
                         (f"20260101-000010-{self.waiting}-dirty", None, None, False),
                         (f"20260103-000011-{self.merged}", None, None, True),
                         (f"20260103-000012-{self.merged}", None, None, True)]
                for name, note, extra, _ in cases:
                    self.stage(name, note, extra, place)
                self.stage(f"20260104-000013-{self.merged}", place=place, finished=False)  # failed halfway: takes nobody's place
                going = self.going()
                self.assertIn(f"{place}/20260104-000013-{self.merged}", going)
                for name, _, _, stays in cases:
                    self.assertEqual(f"{place}/{name}" not in going, stays, name)
                shutil.rmtree(self.game / "Saved")

    def test_other_names_are_never_touched(self):
        self.put("Saved/Builds/my favourite/Windows/Game.exe", days_old=300)
        self.put("Saved/SaveGames/20260101-000001-abc1234/save.sav", days_old=300)
        self.put("Saved/Delivery/friends.zip", days_old=300)
        self.assertEqual(self.going(), set())

    def test_no_answer_means_every_build_stays(self):
        for number in range(1, 6):
            self.stage(f"20260101-00000{number}-{self.merged}")
        self.assertEqual(len(self.going()), 3)
        for board, programs in ((None, ["x"]), (set(), None), (set(), [str(self.game / "Saved/Builds/x/Windows/Game.exe").lower()])):
            self.board, self.programs = board, programs
            self.assertEqual(self.going(), set())

    def test_a_build_in_the_making_stays(self):
        now = time.strftime("%Y%m%d-%H%M")
        for second in range(10, 15):
            self.stage(f"{now}{second}-{self.merged}")
        self.assertEqual(self.going(), set())

    def test_every_work_copy_and_the_zip_goes_with_its_build(self):
        other = self.game.parent / "other"
        git(self.game, "worktree", "add", "--detach", str(other))
        for number in range(1, 5):
            path = other / f"Saved/Builds/20260101-00000{number}-{self.merged}/Windows/Game.exe"
            path.parent.mkdir(parents=True)
            path.write_text("x")
            parcel = other / f"Saved/Delivery/Game-20260101-00000{number}-{self.merged}.zip"
            parcel.parent.mkdir(exist_ok=True)
            parcel.write_text("x")
            aged(path.parents[1])
            aged(parcel)
        log = other / "Saved/Logs/old.log"
        log.parent.mkdir()
        log.write_text("x")
        os.utime(log, (time.time() - 9 * 86400,) * 2)
        tidy.clear(self.game, tidy.plan(self.game)[0])
        self.assertEqual(sorted(p.name[14] for p in (other / "Saved/Builds").iterdir()), ["3", "4"])
        self.assertEqual(len(list((other / "Saved/Delivery").iterdir())), 2)
        self.assertFalse(log.exists())

    def test_test_runs(self):
        for name, days, note, stays in (("new", 1, 0, True), ("old", 4, 0, False), ("proof", 4, 1, True), ("oldproof", 15, 1, False)):
            run = self.put(f"Saved/Runs/{name}/shot.png").parent
            if note:
                (run / "keep.txt").write_text("review")
            aged(run, days)
            self.assertEqual(f"Saved/Runs/{name}" not in self.going(), stays, name)
        (self.game / "Saved/Runs/proof/keep.txt").rename(self.game / "Saved/Runs/proof/Keep.TXT")
        aged(self.game / "Saved/Runs/proof", 4)
        self.assertNotIn("Saved/Runs/proof", self.going())

    def test_links_and_tracked_files_stay(self):
        outside = self.game.parent / "outside"
        (outside / f"20260101-000001-{self.merged}/Windows").mkdir(parents=True)
        (self.game / "Saved").mkdir()
        try:
            os.symlink(outside, self.game / "Saved/Builds", target_is_directory=True)
            self.assertEqual(self.going(), set())
        except OSError:
            pass  # Windows without the right to make links
        kept = self.put("Saved/Runs/kept/shot.png").parent
        git(self.game, "add", "-f", "Saved/Runs/kept/shot.png")
        freed, stayed = tidy.clear(self.game, [item(kept)])
        self.assertTrue(kept.exists() and stayed and not freed)

    def test_only_a_yes_clears_after_sending(self):
        there = self.game.parent / "there"
        there.mkdir()
        for number in range(1, 6):
            self.stage(f"20260101-00000{number}-{self.merged}")
        sent = f"20260101-000001-{self.merged}"
        parcel = self.put(f"Saved/Delivery/Game-{sent}.zip")
        quiet(share_build.send, parcel, there)
        self.assertEqual(len(list((self.game / "Saved/Builds").iterdir())), 5)
        self.put(my_team.PAGE, "| Clean up by itself | yes | |\n")
        (there / "Game/latest.txt").unlink()
        quiet(share_build.send, parcel, there)
        left = {p.name[14] for p in (self.game / "Saved/Builds").iterdir()}
        self.assertEqual(left, {"1", "4", "5"})  # the one just sent stays, however old
        self.assertTrue(parcel.exists())
        self.assertEqual([e["what"] for e in worklog.entries(self.game, 1)].count("send build"), 2)

    # The next ones are the cases the review of 1.12 found.
    def test_saved_games_are_never_on_the_list(self):
        for place in ("Saved/SaveGames/Runs/slot1", "Saved/Autosaves/Builds/20260101-000001-abc1234", "Saved/Other/Runs/one", "Saved/Runs/SaveGames"):
            self.put(f"{place}/save.sav")
        aged(self.game / "Saved")
        self.put(my_team.PAGE, "| Build folders | Saved, Saved/SaveGames, Saved/../.., C:/Windows, Saved/Autosaves | |\n")
        going, notes = tidy.plan(self.game)
        self.assertEqual(going, [])
        self.assertEqual(sum("Build folders" in text for text in notes), 4)
        slot = self.game / "Saved/SaveGames/Runs/slot1"
        self.assertEqual(tidy.clear(self.game, [item(slot)])[0], 0)
        self.assertTrue((slot / "save.sav").exists())

    def test_a_build_somebody_played_keeps_its_saves(self):
        for number in range(1, 5):
            self.stage(f"20260101-00000{number}-{self.merged}", extra="Windows/Game/Saved/SaveGames/slot.sav" if number == 1 else None)
        going, notes = tidy.plan(self.game)
        self.assertEqual([path.name[14] for path, *_ in going], ["2"])
        self.assertTrue(any("saved games" in text for text in notes))

    def test_another_project_at_the_place_of_an_old_work_copy(self):
        other = self.game.parent / "other"
        git(self.game, "worktree", "add", "--detach", str(other))
        run = other / "Saved/Runs/one"
        run.mkdir(parents=True)
        aged(run)
        self.assertEqual([path for path, *_ in tidy.plan(self.game)[0]], [run.resolve()])
        other.rename(self.game.parent / "moved")
        run.mkdir(parents=True)
        aged(run)
        self.assertEqual(tidy.plan(self.game)[0], [])  # nothing there but a folder
        git(self.game.parent, "init", "-q", str(other))
        self.assertIn(str(other), cleanup.git(self.game, "worktree", "list").replace("/", os.sep))
        for env in ({}, {"GIT_DIR": str(self.game / ".git")}):  # also when a Git hook started it
            with mock.patch.dict(os.environ, env):
                self.assertEqual(tidy.plan(self.game)[0], [])
                self.assertIn("not ours", tidy.clear(self.game, [item(run.resolve())])[1][0])
        self.assertTrue(run.exists())

    def test_going_in_a_name_proves_nothing(self):
        art = self.put("Saved/Builds/art.going/keep.txt", "always").parent
        also = self.put("Saved/Runs/run.going/shot.png").parent
        aged(art), aged(also)
        for self.board, self.programs in ((set(), ["x"]), (None, None)):
            self.assertEqual(self.going(), set())
        # One it renamed itself and couldn't finish does go, but not while the checks fail, and not when another folder took its place.
        old = aged(self.put("Saved/Runs/old/shot.png").parent)
        self.board, self.programs = set(), ["x"]
        with mock.patch.object(tidy.shutil, "rmtree", side_effect=OSError(13, "in use")):
            tidy.clear(self.game, [item(old)])
        self.assertEqual(self.going(), {"Saved/Runs/old.going"})
        for self.board, self.programs in ((None, ["x"]), (set(), None), (set(), [str(self.game / "Saved/x").lower()])):
            self.assertEqual(self.going(), set())
        self.board, self.programs = set(), ["x"]
        half = self.game / "Saved/Runs/old.going"
        half.rename(half.with_name("aside"))
        self.put("Saved/Runs/old.going/new.png")
        self.assertNotIn("Saved/Runs/old.going", self.going())
        shutil.rmtree(half)
        half.with_name("aside").rename(half)
        tidy.clear(self.game, tidy.plan(self.game)[0])
        self.assertFalse(half.exists())
        self.assertTrue(art.exists() and also.exists())
        self.assertEqual(tidy.renamed(self.game), {})

    def test_a_program_that_starts_in_between_saves_its_build(self):
        for number in range(1, 5):
            self.stage(f"20260101-00000{number}-{self.merged}")
        going = tidy.plan(self.game)[0]
        self.assertEqual(len(going), 2)
        for self.programs in (None, [str(self.game / "Saved/Builds/x/game").lower()]):
            self.assertEqual(tidy.clear(self.game, going)[0], 0)
        self.assertEqual(len(list((self.game / "Saved/Builds").iterdir())), 4)

    def test_new_proof_deep_in_an_old_folder_saves_it(self):
        run = aged(self.put("Saved/Runs/run1/shot.png").parent, 8)
        self.assertEqual(self.going(), {"Saved/Runs/run1"})
        self.put("Saved/Runs/run1/Proof/new.png")
        os.utime(run, (time.time() - 8 * 86400,) * 2)
        self.assertEqual(self.going(), set())
        aged(run, 8)
        with mock.patch.object(cleanup.Path, "iterdir", side_effect=PermissionError):
            seen = cleanup.look(run)
        self.assertGreater(seen.newest, time.time() - 60)
        self.assertTrue(seen.holds)

    def test_saves_deep_inside_stay_until_the_owner_says_clear(self):
        self.put("Saved/Runs/run1/Game/Saved/SaveGames/slot.sav")
        self.put("Saved/Crashes/crash1/SaveGames/slot.sav")
        self.put("Saved/Runs/empty/Game/Saved/SaveGames/slot.sav").unlink()
        for number in range(1, 4):
            self.stage(f"20260101-00000{number}-{self.merged}", extra="Windows/Saved/Autosaves/map.umap")
        aged(self.game / "Saved")
        self.assertEqual(self.going(), {"Saved/Runs/empty"})
        self.assertEqual(sum("saved games" in text for text in tidy.plan(self.game)[1]), 3)
        self.put(my_team.PAGE, "| Saves in old builds | clear | |\n")
        self.assertEqual(self.going(), {"Saved/Runs/empty", "Saved/Runs/run1", "Saved/Crashes/crash1", f"Saved/Builds/20260101-000001-{self.merged}"})

    def test_what_changed_after_the_list_stays(self):
        half = aged(self.put("Saved/Runs/half/shot.png").parent)
        with mock.patch.object(tidy.shutil, "rmtree", side_effect=OSError(13, "in use")):
            tidy.clear(self.game, [item(half)])
        half = half.with_name("half.going")
        run = aged(self.put("Saved/Runs/run/shot.png").parent)
        gone = aged(self.put("Saved/Runs/gone/shot.png").parent)
        builds = [self.stage(f"20260101-00000{number}-{self.merged}") for number in range(1, 6)]
        parcels = [aged(self.put(f"Saved/Delivery/Game-{build.name}.zip")) for build in builds]
        going = tidy.plan(self.game)[0]
        self.assertEqual({i.path for i in going}, {half, run, gone, *builds[:3], *parcels[:3]})
        half.rename(half.with_name("aside"))
        self.put("Saved/Runs/half.going/mine.png")
        aged(half)
        self.put("Saved/Runs/run/new.png", days_old=300)  # an old date, but it wasn't there before
        self.put(f"Saved/Builds/{builds[0].name}/keep.txt", "always", days_old=300)
        parcels[1].unlink()
        self.put(f"Saved/Delivery/{parcels[1].name}/notes.txt")
        aged(parcels[1])
        stayed = tidy.clear(self.game, going)[1]
        for path in (half / "mine.png", run / "new.png", builds[0] / "keep.txt", parcels[0], parcels[1] / "notes.txt"):
            self.assertTrue(path.exists(), path)
        self.assertEqual(len(stayed), 5)
        self.assertFalse(gone.exists() or builds[2].exists() or parcels[2].exists())  # what didn't change does go

    def test_a_note_that_changed_without_a_trace_saves_its_build(self):
        for number in range(1, 4):
            self.stage(f"20260101-00000{number}-{self.merged}", "task 1")
        build = self.game / f"Saved/Builds/20260101-000001-{self.merged}"
        newer = self.put(f"Saved/Builds/{build.name}/Windows/new.txt")
        (build / "keep.txt").unlink()
        for name in ("keep.txt", "Keep.txt", "KEEP.TXT"):
            for same_date in (False, True):
                with self.subTest(name, same_date=same_date):
                    note = build / name
                    note.write_text("task 1")
                    aged(build)
                    os.utime(newer, (time.time() - 200 * 86400,) * 2)
                    before = note.stat()
                    going = tidy.plan(self.game)[0]
                    self.assertEqual([i.path for i in going], [build])
                    note.write_text("always")
                    os.utime(note, ns=(before.st_atime_ns, before.st_mtime_ns - (0 if same_date else 86400 * 10**9)))
                    self.assertIn("changed", tidy.clear(self.game, going)[1][0])
                    self.assertEqual(self.going(), set())
                    note.unlink()

    def test_do_clears_the_list_the_owner_saw_and_nothing_else(self):
        def tidy_up(*args):
            with mock.patch.object(sys, "argv", ["tidy.py", *args]), mock.patch.object(tidy, "__file__", str(self.game / ".team/tidy.py")):
                return quiet(tidy.main)
        first = aged(self.put("Saved/Runs/first/shot.png").parent, 4)
        second = self.put("Saved/Runs/second/shot.png").parent
        for path in (second / "shot.png", second):
            os.utime(path, (time.time() - 3 * 86400 + 60,) * 2)  # a minute too young
        said = tidy_up()
        self.assertTrue("first" in said and "second" not in said and "Nothing was removed" in said)
        code = said.split("--do ")[1].strip()
        real = time.time
        with mock.patch.object(tidy.time, "time", lambda: real() + 120):
            tidy_up("--do", code)
            self.assertTrue(second.exists() and not first.exists())
            third = aged(self.put("Saved/Runs/third/shot.png").parent, 4)
            said = tidy_up("--do", code)  # not the list with this code any more
            self.assertIn("this is a new one", said)
            self.assertTrue(second.exists() and third.exists())
            for wrong in ("yes", "00000000-0123456789", f"{int(real()) - 90000:x}-0123456789"):
                with self.assertRaises(SystemExit):
                    tidy_up("--do", wrong)
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                tidy_up("--do")
            self.assertTrue(second.exists() and third.exists())

    def test_the_other_clean_up_keeps_crash_reports_with_saves_too(self):
        for name in ("SaveGames/slot.sav", "Autosaves/map.umap", "log.txt"):
            self.put(f"Saved/Crashes/{name.split('.')[0].replace('/', '-')}/{name}")
        aged(self.game / "Saved")
        crashes = cleanup.removable(self.game)["crashes"]
        self.assertEqual([p.name for p in crashes], ["log"])
        self.assertEqual(self.going(), {"Saved/Crashes/log"})
        late = self.put("Saved/Crashes/log/SaveGames/late.sav", days_old=300)  # after the list was made
        with mock.patch.object(cleanup, "unreal_open", return_value=False), mock.patch.object(cleanup, "removable", return_value={"crashes": crashes}):
            self.assertIn("saved games", quiet(cleanup.remove, self.game, ["crashes"]))
        self.assertTrue(late.exists())
        self.assertEqual(len(list((self.game / "Saved/Crashes").iterdir())), 3)

    def test_a_file_that_slips_in_during_the_renaming_saves_the_folder(self):
        run = aged(self.put("Saved/Runs/run/shot.png").parent)
        real = Path.rename

        def slow(path, to):
            if path == run:
                self.put("Saved/Runs/run/late.png")
            return real(path, to)
        with mock.patch.object(tidy.Path, "rename", slow):
            tidy.clear(self.game, tidy.plan(self.game)[0])
        self.assertTrue((run / "late.png").exists())
        self.assertEqual(tidy.renamed(self.game), {})

    def test_the_list_alone_makes_no_files(self):
        aged(self.put("Saved/Runs/run/shot.png").parent)
        before = {p for p in self.game.rglob("*") if "objects" not in p.parts and p.name != "FETCH_HEAD"}
        self.assertEqual(self.going(), {"Saved/Runs/run"})
        self.assertFalse((self.game / ".git/team-log").exists())
        self.assertEqual({p for p in self.game.rglob("*") if "objects" not in p.parts and p.name != "FETCH_HEAD"} - before, set())

    def test_only_this_games_own_zip_files_go(self):
        name = f"20260101-000001-{self.merged}"
        for number in range(1, 5):
            self.stage(f"20260101-00000{number}-{self.merged}")
        self.put(f"Saved/Delivery/backup-{name}.zip/notes.txt")
        self.put(f"Saved/Delivery/Game-20260101-000002-{self.merged}.zip/notes.txt")
        self.put(f"Saved/Delivery/art-{name}.zip")
        self.put(f"Saved/Delivery/Game-{name}.zip")
        aged(self.game / "Saved/Delivery")
        self.assertEqual({x for x in self.going() if "Delivery" in x}, {f"Saved/Delivery/Game-{name}.zip"})

    def test_a_broken_clean_up_never_stops_the_sending(self):
        self.put(my_team.PAGE, "| Clean up by itself | yes | |\n")
        parcel = self.put(f"Saved/Delivery/Game-20260101-000001-{self.merged}.zip")
        with mock.patch.object(tidy, "plan", side_effect=RuntimeError("no")):
            self.assertIn("stopped", quiet(tidy.after_send, parcel))


class Running(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "asks Windows itself")
    def test_windows_programs_in_folders_with_other_letters(self):
        for name in ("plain", "caf\u00e9-game", "\u6e38\u620f"):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                copy = Path(folder).resolve() / name
                stage = copy / "Saved/Builds/one"
                stage.mkdir(parents=True)
                shutil.copy(Path(os.environ["SystemRoot"], "System32/sort.exe"), stage / "Game.exe")
                game = subprocess.Popen([str(stage / "Game.exe")], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
                try:
                    active = tidy.running()
                    self.assertIsNotNone(active)
                    self.assertTrue(tidy.busy_with(copy, active))
                finally:
                    game.kill()
                    game.communicate()

    def test_an_answer_that_cant_be_read_counts_as_no_answer(self):
        path = "C:\\caf\u00e9\\\u6e38\u620f\\Saved\\Builds\\x\\Game.exe"
        for system, out, answer in (("nt", base64.b64encode(path.encode()), [path]), ("nt", path.encode("utf-8"), None), ("nt", b"", None),
                                    ("posix", "n/caf\u00e9/Game\n".encode(), ["n/caf\u00e9/Game"]), ("posix", b"n/caf\xe9/Game", None),
                                    ("posix", rb"n/caf\xc3\xa9/Game", None)):
            told = mock.Mock(stdout=out, returncode=0)
            with mock.patch.object(tidy.sys, "platform", "other"), mock.patch.object(tidy, "os", mock.Mock(name=system, environ={})) as fake, \
                    mock.patch.object(tidy.subprocess, "run", return_value=told):
                fake.name = system
                self.assertEqual(tidy.running(), answer, out)
        self.assertTrue(tidy.busy_with(Path("/x/cafe\u0301"), [str(Path("/X/caf\u00e9/saved/builds/one/game"))]))

    @unittest.skipIf(os.name == "nt", "Linux only")
    def test_a_process_linux_wont_show(self):
        with tempfile.TemporaryDirectory() as folder:
            proc = Path(folder)
            for number, typed in (("1", b"/bin/sh\0-c"), ("2", b"./Game\0")):
                (proc / number).mkdir()
                (proc / number / "cmdline").write_bytes(typed)
                os.symlink("/bin/sh", proc / number / "exe")
                os.symlink("/", proc / number / "cwd")
            self.assertIn("./Game", tidy.running_linux(proc))
            real_read, real_stat, real_link = Path.read_bytes, Path.stat, os.readlink

            def deny(real, part, problem):
                def ask(path, *args, **more):
                    if part in str(path):
                        raise problem
                    return real(path, *args, **more)
                return ask
            for problem, answer in ((PermissionError(13, "no"), None), (FileNotFoundError(2, "gone"), ["/bin/sh", "-c", "/bin/sh", "/"])):
                with mock.patch.object(Path, "read_bytes", deny(real_read, "/2/cmdline", problem)):
                    self.assertEqual(tidy.running_linux(proc), answer)
                with mock.patch.object(os, "readlink", deny(real_link, "/2/exe", problem)):
                    self.assertEqual(tidy.running_linux(proc), answer)
            with mock.patch.object(Path, "stat", deny(real_stat, "/1", PermissionError(13, "no"))):
                self.assertIsNone(tidy.running_linux(proc))

    @unittest.skipIf(os.name == "nt", "Windows gives full paths and won't rename a folder in use")
    def test_a_program_started_by_a_short_name_is_seen(self):
        with tempfile.TemporaryDirectory() as folder:
            stage = Path(folder).resolve() / "Saved/Builds/one"
            stage.mkdir(parents=True)
            shutil.copy(shutil.which("sleep"), stage / "Game")
            game = subprocess.Popen(["./Game", "30"], cwd=stage)
            try:
                active = tidy.running()
                self.assertTrue(active is None or tidy.busy_with(Path(folder).resolve(), active))
            finally:
                game.kill()
                game.wait()


class Log(GameCase):
    def test_run_keeps_the_exit_code_and_the_first_errors(self):
        code = "import sys; print('0 errors'); print('Main.cpp: error C2065 in', r'%s'); print('token: abc123'); sys.exit(3)" % Path.home()
        with mock.patch.object(worklog.Path, "cwd", return_value=self.game), mock.patch.object(sys, "stdout", mock.Mock(buffer=io.BytesIO())) as out:
            self.assertEqual(worklog.run("build", [sys.executable, "-c", code]), 3)
            self.assertIn(b"error C2065", out.buffer.getvalue())
        entry = next(worklog.entries(self.game, 1))
        self.assertFalse(entry["ok"])
        self.assertEqual(entry["errors"], ["Main.cpp: error C2065 in ~"])

    def test_secrets_are_hidden(self):
        for text in ("error: token=abcdef", "failed Authorization: Bearer abcdef", "error ghp_abcdef", "password: abcdef"):
            self.assertNotIn("abcdef", worklog.plain(text))
        for text in ("error: Authorization: Basic EXAMPLEVALUE", "error github_pat_EXAMPLEVALUE", "failed: Bearer EXAMPLEVALUE", "MY_API_KEY = 'x EXAMPLEVALUE'",
                     "fatal: https://me:EXAMPLEVALUE@example.com/x", "Set-Cookie: a=b; c=EXAMPLEVALUE", "error at https://example.com/x?sig=EXAMPLEVALUE",
                     "AWS_SECRET_ACCESS_KEY=EXAMPLEVALUE", "error Zx9EXAMPLEVALUEabcdefghijk0123456789", "client-secret EXAMPLEVALUE"):
            self.assertNotIn("EXAMPLEVALUE", worklog.plain(text), text)
        for start in (str(Path.home()), Path.home().as_posix(), "C:\\Users\\" + Path.home().name, "/c/Users/" + Path.home().name,
                      "C:\\\\Users\\\\" + Path.home().name):
            self.assertEqual(worklog.plain(f"error in {start}/x"), "error in ~/x")
        began = time.monotonic()
        self.assertIn("left out", worklog.plain("error " + "a" * 200_000 + " token=EXAMPLEVALUE"))
        worklog.plain("error " + "a" * 990)
        self.assertLess(time.monotonic() - began, 1)
        useful = "Main.cpp(12): error C2065: 'Speed': undeclared identifier"
        self.assertEqual(worklog.plain(useful), useful)

    def test_a_link_never_leads_the_log_outside_the_game(self):
        outside = self.game.parent / "outside"
        old = outside / "2026-01-01.jsonl"
        outside.mkdir()
        old.write_text("x")
        aged(outside)
        for link in (".git/team-log", "Saved"):
            try:
                os.symlink(outside, self.game / link, target_is_directory=True)
            except OSError:
                if os.name != "nt":
                    raise
                subprocess.run(["cmd", "/c", "mklink", "/J", str(self.game / link), str(outside)], check=True, capture_output=True)
            worklog.note("precheck", True, 1, self.game)
            self.assertEqual([p.name for p in outside.rglob("*")], [old.name], link)
            if link != "Saved":
                self.assertEqual(list(worklog.entries(self.game, 400)), [])
                (self.game / link).rename(self.game.parent / "link")

    def test_one_log_for_all_copies_outside_git_that_clears_itself(self):
        self.put("a")
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", "a")
        other = self.game.parent / "other"
        git(self.game, "worktree", "add", "--detach", str(other))
        old = self.put(".git/team-log/2026-01-01.jsonl", days_old=40)
        mine = self.put(".git/team-log/notes.txt", days_old=400)
        theirs = self.put("Saved/TeamLog/2026-01-01.jsonl", days_old=400)
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", "a game with its own TeamLog")
        worklog.note("build", True, 60, other)
        worklog.note("build", False, 600, self.game, errors=["error 12"])
        worklog.note("build", False, 60, self.game, errors=["error 13"])
        self.assertFalse(old.exists())
        self.assertTrue(mine.exists() and theirs.exists())
        self.assertEqual(cleanup.git(self.game, "status", "--porcelain").strip(), "")
        text = "\n".join(line for _, line in worklog.summary(self.game, 7))
        self.assertIn("build: 3 times, 2 failed", text)
        self.assertIn("The same error 2 times: error #", text)

    def test_a_broken_line_or_place_stops_nothing(self):
        self.put(f".git/team-log/{time.strftime('%Y-%m-%d')}.jsonl", "{half\n" + json.dumps({"what": "test", "ok": True}) + "\n")
        self.assertEqual(len(list(worklog.entries(self.game, 1))), 1)
        worklog.note("test", True, root=self.game.parent / "nowhere")


class Settings(GameCase):
    def test_the_page_and_the_script_agree(self):
        self.put(my_team.PAGE, install.build()[my_team.PAGE])
        values, problems = my_team.read(self.game)
        self.assertEqual(problems, [])
        self.assertEqual(values, {name: normal for name, (normal, _) in my_team.SETTINGS.items()})
        page = install.build()[my_team.PAGE]
        for name in my_team.SETTINGS:
            self.assertIn(f"| {name} |", page)

    def test_a_wrong_value_gives_the_normal_one(self):
        self.put(my_team.PAGE, "| Builds kept | 0 |\n| Clean up by itself | sure |\n| Look across games | House style |\n")
        values, problems = my_team.read(self.game)
        self.assertEqual((values["Builds kept"], values["Clean up by itself"], values["Look across games"]), ("2", "list only", "house style"))
        self.assertEqual(len(problems), 3)

    def test_updates_leave_the_owners_answers(self):
        install.install(self.game)
        page = self.game / my_team.PAGE
        page.write_text("| Builds kept | 4 |\n", encoding="utf-8")
        install.install(self.game)
        self.assertEqual(my_team.read(self.game)[0]["Builds kept"], "4")


if __name__ == "__main__":
    unittest.main()
