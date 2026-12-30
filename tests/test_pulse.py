import os
import subprocess
import unittest
from unittest import mock

from test_team import GameCase, ROOT, check_setup, git, install
import pulse

BOARD = """## Doing now

| Job | Where it stands | Next step | Branch | Thread |
|---|---|---|---|---|
| Doors | In play, not fully checked at abc1234 | Batch | jobs/doors | Lead |
| Trees | Sent abc1234. | Check speed later. | jobs/trees | Lead |
| Sails | Halfway | Finish the rope | jobs/sails | Lead |

## Done

| When | What | Where |
|---|---|---|
| Monday | Sand | #3 |
"""


class Pulse(GameCase):
    def look(self, page=BOARD, days=7):
        return list(pulse.report(self.game, days, page))

    def test_counts_only_rows_that_wait_for_a_check(self):
        waiting = [r for r in pulse.rows(BOARD, "Doing now") if pulse.WAITS.search(" ".join(r[1:3]))]
        self.assertEqual([r[0] for r in waiting], ["Doors", "Trees"])
        self.assertIn(("OK", "3 rows under Doing now, 0 waiting for a test, 1 under Done"), self.look())
        self.assertFalse([t for s, t in self.look() if "not fully checked" in t])

    def test_build_session_does_not_call_for_a_check_after_five(self):
        page = "**Session:** Building since 2026-01-31 09:05\n" + BOARD
        row = next(line for line in page.splitlines() if line.startswith("| Doors"))
        self.assertFalse(any("due after" in t for _, t in self.look(page.replace(row, "\n".join([row] * 6)))))

    def test_a_pile_of_unchecked_jobs_is_named(self):
        row = "| Doors | In play, not fully checked at abc1234 | Batch | jobs/doors | Lead |\n"
        texts = [t for s, t in self.look(BOARD.replace(row, row * 6)) if s == "LOOK"]
        self.assertTrue(any(t.startswith("About 7 jobs") for t in texts), texts)

    def test_jobs_in_their_own_waiting_part_count_too(self):
        part = "## Waiting for test\n\n| Job | A | B | C | D |\n|---|---|---|---|---|\n" + "| Mill | Any words | x | b | Lead |\n" * 4
        texts = self.look(BOARD.replace("## Done", part + "\n## Done"))
        self.assertIn(("OK", "3 rows under Doing now, 4 waiting for a test, 1 under Done"), texts)
        self.assertTrue(any(t.startswith("About 6 jobs") for _, t in texts), texts)

    def test_empty_game_and_missing_board_still_answer(self):
        self.assertIn(("LOOK", "Couldn't read the board"), self.look(None))

    def test_a_scoreboard_from_before_stays_with_the_game(self):
        self.put(".team/scoreboard.md", "mine")
        install.install(self.game)
        self.assertEqual((self.game / ".team/scoreboard.md").read_text(encoding="utf-8"), "mine")
        self.assertIn(("OK", "0 snags written down in .team/lessons.md"), self.look())

    def test_a_file_many_branches_changed_is_named(self):
        git(self.game, "commit", "--allow-empty", "-m", "start")
        base = "main"
        for number in range(pulse.SHARED):
            git(self.game, "checkout", "-q", "-b", f"job{number}", base)
            self.put("Source/shared.cpp", str(number))
            self.put(f"Source/own{number}.cpp", "x")
            git(self.game, "add", "Source")
            git(self.game, "commit", "-m", f"job {number}")
        busy = pulse.history(self.game, 7)[4]
        self.assertEqual(busy, [("Source/shared.cpp", pulse.SHARED)])

    def test_lessons_belong_to_the_game(self):
        install.install(self.game)
        self.put(".team/lessons.md", "mine")
        self.assertFalse(any(install.install(self.game).values()))


class Platforms(GameCase):
    @unittest.skipIf(os.name == "nt", "Mac and Linux launcher")
    def test_run_sh_starts_a_script_and_passes_its_answer_on(self):
        install.install(self.game)
        script = self.game / ".team/run.sh"
        self.assertNotIn(b"\r", script.read_bytes())
        good = subprocess.run(["sh", str(script), "pulse.py", "--help"], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn("--days", good.stdout)
        self.assertEqual(subprocess.run(["sh", str(script), "pulse.py", "--days", "0"], capture_output=True).returncode, 2)
        self.assertEqual(subprocess.run(["sh", str(script)], capture_output=True).returncode, 2)

    def test_newest_program_is_found_on_linux(self):
        for name in ("UnrealEngine-5.8", "UnrealEngine-5.10"):
            self.put(f"{name}/Engine/Binaries/Linux/UnrealEditor", "x")
        with mock.patch.object(check_setup.sys, "platform", "linux"), \
                mock.patch.object(check_setup.Path, "home", return_value=self.game):
            self.assertIn("5.10", str(check_setup.find_program("Unreal")))

    def test_every_system_has_the_same_programs(self):
        self.assertEqual({tuple(p) for p in check_setup.PLACES.values()}, {("Unreal", "Blender")})

    def test_starter_asks_for_platforms(self):
        self.assertIn("Platforms:", (ROOT / "starter/AGENTS.md").read_text(encoding="utf-8"))
