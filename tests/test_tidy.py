"""The clean-up only takes what it may, in every work copy, and the building log and settings can't stop a job."""
import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from contextlib import redirect_stdout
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


class Tidy(GameCase):
    def setUp(self):
        super().setUp()
        self.put(".gitignore", "Saved/\n__pycache__/\n")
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
        return self.game / place / name

    def going(self):
        return {str(path.relative_to(self.game)).replace("\\", "/") for path, _ in tidy.plan(self.game)[0]}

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
            os.utime(run, (time.time() - days * 86400,) * 2)
            self.assertEqual(f"Saved/Runs/{name}" not in self.going(), stays, name)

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
        freed, stayed = tidy.clear(self.game, [(kept, "old test run")])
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

    def test_a_broken_clean_up_never_stops_the_sending(self):
        self.put(my_team.PAGE, "| Clean up by itself | yes | |\n")
        parcel = self.put(f"Saved/Delivery/Game-20260101-000001-{self.merged}.zip")
        with mock.patch.object(tidy, "plan", side_effect=RuntimeError("no")):
            self.assertIn("stopped", quiet(tidy.after_send, parcel))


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

    def test_one_log_for_all_copies_outside_git_that_clears_itself(self):
        self.put("a")
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", "a")
        other = self.game.parent / "other"
        git(self.game, "worktree", "add", "--detach", str(other))
        old = self.put("Saved/TeamLog/2026-01-01.jsonl", days_old=40)
        mine = self.put("Saved/TeamLog/notes.txt", days_old=400)
        (self.game / "Saved/TeamLog/.gitignore").write_text("*\n")
        worklog.note("build", True, 60, other)
        worklog.note("build", False, 600, self.game, errors=["error 12"])
        worklog.note("build", False, 60, self.game, errors=["error 13"])
        self.assertFalse(old.exists())
        self.assertTrue(mine.exists())
        self.assertEqual(cleanup.git(self.game, "status", "--porcelain").strip(), "")
        text = "\n".join(line for _, line in worklog.summary(self.game, 7))
        self.assertIn("build: 3 times, 2 failed", text)
        self.assertIn("The same error 2 times: error #", text)

    def test_a_broken_line_or_place_stops_nothing(self):
        self.put(f"Saved/TeamLog/{time.strftime('%Y-%m-%d')}.jsonl", "{half\n" + json.dumps({"what": "test", "ok": True}) + "\n")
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
