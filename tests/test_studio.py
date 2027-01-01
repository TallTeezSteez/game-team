import json
import os
import re
import subprocess
import unittest
from unittest import mock

from test_team import GameCase, ROOT, check_setup, cleanup, git, install, precheck, usage
import card


class Upgrade(GameCase):
    def test_new_connects_only_after_install_and_retries_even_without_file_changes(self):
        note = self.put("launcher-note", json.dumps({"autoAdd": True, "tool": str(ROOT / "launcher/launcher.py")}))

        def run(command, **kwargs):
            self.assertTrue((self.game / install.MANIFEST).is_file())
            self.assertTrue((self.game / command[-2]).is_file())
            self.assertEqual(kwargs["cwd"], self.game)
            if command[-1] == "--ensure":
                raise subprocess.CalledProcessError(1, command)  # no origin yet

        args = ["install.py", str(self.game)]
        with mock.patch.dict(os.environ, LAUNCHER_NOTE=str(note)), mock.patch("builtins.print"), \
                mock.patch.object(subprocess, "run", side_effect=run) as called:
            for flags in (["--new", "--check"], [], ["--new"], ["--new"]):
                with mock.patch("sys.argv", args + flags):
                    install.main()
            self.assertEqual([call.args[0][-2:] for call in called.call_args_list],
                             [[".team/board.py", "--ensure"], [".team/launcher.py", "add"]] * 2)

    def test_launcher_requires_explicit_opt_in_and_a_working_tool(self):
        note = self.game / "launcher-note"
        tool = str(ROOT / "launcher/launcher.py")
        with mock.patch.dict(os.environ, LAUNCHER_NOTE=str(note)), mock.patch("builtins.print"), \
                mock.patch.object(subprocess, "run") as called:
            for config in ({"tool": tool}, {"tool": tool, "autoAdd": "true"}, {"autoAdd": True},
                           {"tool": str(self.game / "missing"), "autoAdd": True}, None):
                note.write_text(json.dumps(config) if config else "{", encoding="utf-8")
                install.connect_game(self.game, [])
                called.assert_called_once()
                self.assertEqual(called.call_args.args[0][-1], "--ensure")
                called.reset_mock()

    def test_invalid_manifests_report_fix(self):
        for content in ("{", "{}", '{"version":"1","files":{"../other":"abc"}}'):
            self.put(install.MANIFEST, content)
            self.assertEqual(list(check_setup.team_files(self.game))[0][0], "FIX")

    def test_broken_rules_stop_even_a_fresh_install_before_writes(self):
        self.put("AGENTS.md", install.BEGIN)
        for check in (True, False):
            with self.assertRaises(SystemExit):
                install.install(self.game, check, fresh=True)
            self.assertEqual({p.name for p in self.game.iterdir()}, {".git", "AGENTS.md"})

    def test_preview_matches_install_and_does_not_copy_dependencies(self):
        preview = install.install(self.game, check=True, fresh=True)
        self.assertEqual(preview, install.install(self.game, fresh=True))
        self.assertEqual(preview["added"].count("AGENTS.md"), 1)
        self.assertIn(".team/art-check/check.cjs", preview["added"])
        self.assertFalse(any("node_modules" in name for name in preview["added"]))
        self.assertIn(b"\r\n", (self.game / ".team/run.cmd").read_bytes())
        self.assertFalse(any(install.install(self.game, fresh=True).values()))

    def test_manifest_cannot_retire_an_unrelated_file(self):
        mine = self.put("Source/mine.cpp")
        self.put(install.MANIFEST, json.dumps({"files": {"Source/mine.cpp": install.digest("x")}}))
        with self.assertRaises(SystemExit):
            install.install(self.game)
        self.assertTrue(mine.exists())
        self.assertFalse((self.game / ".team/lead.md").exists())

    def test_redirected_folder_stops_install(self):
        outside = self.game.parent / "outside"
        outside.mkdir()
        link = self.game / ".agents"
        if os.name == "nt":
            subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            "New-Item -ItemType Junction -Path .agents -Target ../outside"],
                           cwd=self.game, check=True, capture_output=True)
        else:
            link.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(SystemExit):
            install.install(self.game)
        self.assertFalse(list(outside.iterdir()))
        self.assertFalse((self.game / ".team").exists())

    def test_cleanup_stops_when_git_cannot_check(self):
        item = self.put("Saved/Logs/old.log", days_old=30)
        with mock.patch.object(cleanup, "unreal_open", return_value=False), \
                mock.patch.object(subprocess, "run", return_value=mock.Mock(returncode=1)), \
                self.assertRaises(SystemExit):
            cleanup.remove(self.game, ["logs"])
        self.assertTrue(item.exists())

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_launcher_preserves_script_failure(self):
        run = subprocess.run([str(ROOT / "team/run.cmd"), "../install.py"], capture_output=True)
        self.assertEqual(run.returncode, 2)

    def test_setup_check_shows_where_the_big_programs_are(self):
        for folder in ("Blender Foundation/Blender 5.3", "Blender Foundation/Blender 5.10"):
            self.put(f"{folder}/blender.exe")
        homes = {"ProgramFiles": str(self.game), "USERPROFILE": str(self.game / "nobody")}
        with mock.patch.dict(os.environ, homes), mock.patch.object(check_setup.shutil, "which", return_value=None), \
                mock.patch.object(check_setup.socket, "create_connection", side_effect=OSError), \
                mock.patch.object(check_setup.sys, "platform", "win32"):
            found = dict((text.split(":")[0].split(" ")[0], (kind, text)) for kind, text in check_setup.programs())
        self.assertEqual(found["Blender"][0], "OK")
        self.assertIn("Blender 5.10", found["Blender"][1])  # the newest, not the last in the alphabet
        self.assertEqual((found["Unreal"][0], found["No"][0]), ("LOOK", "LOOK"))

    def test_skills_match_both_providers(self):
        files = install.build()
        for name in ("team-slice", "team-netplay"):
            path = f"skills/{name}/SKILL.md"
            self.assertEqual(files[".agents/" + path], files[".claude/" + path])


    def test_every_skill_is_installed_well_and_gets_used(self):
        files = install.build()
        names = {path.parent.name for path in (ROOT / "team/skills").glob("*/SKILL.md")}
        block = (ROOT / "team/shared/agents-block.md").read_text(encoding="utf-8")
        for name in names:
            text = files[f".claude/skills/{name}/SKILL.md"]
            self.assertEqual(text, files[f".agents/skills/{name}/SKILL.md"])
            self.assertRegex(text, rf"\A---\nname: {name}\ndescription: .{{40,}}\n---\n")
            if name != "team":  # the Lead's own start, which lead.md already covers
                self.assertIn(f"`{name}`", block)
        for rel, text in files.items():  # no page points to a skill that isn't there
            if rel.endswith((".md", ".toml")) and isinstance(text, str):
                self.assertLessEqual(set(re.findall(r"`(team-[\w-]+)`", text)), names, rel)
                self.assertNotIn("ue-*", text, rel)


class Handoff(GameCase):
    def setUp(self):
        super().setUp()
        self.put("notes/home.md")
        self.save("start")
        git(self.game, "switch", "-c", "job")
        self.data = dict(card.TEMPLATE, role="game-designer", goal="Prove a risky route",
                         branch="job", base=self.head(), folders=["docs"], read=["notes/home.md"],
                         exclude="New map", checks=[dict(expect=goal, result="PASS", proof="docs/test.md")
                                                    for goal in ("Choice", "Loss", "Retry")])
        self.put("docs/test.md")
        self.save("route")
        self.data["commit"] = self.head()

    def head(self):
        return cleanup.git(self.game, "rev-parse", "HEAD").strip()

    def save(self, message):
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", message)

    def test_card_and_evidence(self):
        self.assertIn("3. Retry", card.render(self.data))
        self.assertIn("SKILLS: none", card.render(self.data))
        self.assertIn("\nJOB: #12\n", card.render(dict(self.data, job="#12")))
        self.assertIn("SKILLS: team-netplay\n", card.render(dict(self.data, skills=["team-netplay"])))
        old = {key: value for key, value in self.data.items() if key not in ("job", "skills")}
        self.assertIn("SKILLS: none", card.render(old))
        self.assertEqual([], card.verify(self.game, self.data))
        for change in ({"role": "ghost"}, {"skills": ["ghost"]}, {"skills": "brief"}, {"folders": ["../bad"]}, {"checks": []},
                       {"goal": "word " * 260}, {"base": "main"}):
            with self.assertRaises(ValueError):
                card.render(dict(self.data, **change))
        for change in ({"branch": "other"}, {"commit": self.data["base"]}):
            with self.assertRaises(ValueError):
                card.verify(self.game, dict(self.data, **change))
        for change in ({"result": "NOT TESTED"}, {"proof": " "}):
            self.data["checks"][0].update(result="PASS", proof="docs/test.md")
            self.data["checks"][0].update(change)
            with self.assertRaises(ValueError):
                card.verify(self.game, self.data)

    def test_moving_an_out_of_scope_file_fails(self):
        git(self.game, "mv", "notes/home.md", "docs/home.md")
        self.save("move")
        self.data["commit"] = self.head()
        self.assertIn("outside", card.verify(self.game, self.data)[0][1])


class Review(unittest.TestCase):
    head = "abc1234" + "0" * 33

    def test_large_requires_distinct_reviewers(self):
        for pair in ("tester A and reviewer C", "tester B and reviewer b", "B + C"):
            line = f"CHECK: large | built by A | checked by {pair} | PASS | abc1234"
            self.assertEqual(precheck.signed_off(line, self.head)[0][0], "FAIL")

    def test_bad_last_line_cannot_reuse_an_old_pass(self):
        for tail in ("CHECK: SEND BACK", precheck.EXAMPLE + "xyz"):
            self.assertEqual(precheck.signed_off(precheck.EXAMPLE + "\n" + tail, self.head)[0][0], "FAIL")

    def test_only_team_signoffs_and_all_pages(self):
        first = {"body": precheck.EXAMPLE, "author_association": "OWNER", "head": {"sha": self.head}}
        reject = {"body": precheck.EXAMPLE.replace("PASS", "SEND BACK"), "author_association": "COLLABORATOR"}
        outsider = {"body": precheck.EXAMPLE, "author_association": "NONE"}
        responses = [mock.Mock(returncode=0, stdout=json.dumps(v)) for v in (first, [first] * 100, [reject, outsider])]
        with mock.patch.object(subprocess, "run", side_effect=responses):
            self.assertIn("SEND BACK", precheck.signed_off(*precheck.pull_request(ROOT, 1)[:2])[0][1])

    def test_chat_adds_up_and_ignores_repeats(self):
        def count(given, cached, output):
            return json.dumps({"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
                "input_tokens": given, "cached_input_tokens": cached, "output_tokens": output}}}})

        lines = [json.dumps({"type": "session_meta", "payload": {"cwd": "C:\\Dev\\my-game"}}),
                 json.dumps({"type": "turn_context", "payload": {"model": "big", "effort": "high"}}),
                 count(100, 0, 5), count(100, 0, 5), count(300, 150, 9), '{"type":"compacted","payload":{}}',
                 "broken token_count", count(50, 10, 1)]
        used = usage.chat(lines)
        self.assertEqual((used["calls"], used["input"], used["cached"], used["output"]), (3, 350, 160, 10))
        self.assertEqual((used["compacted"], used["model"], used["effort"], used["where"]), (1, "big", "high", "my-game"))

    def test_usage_prefers_measured_time(self):
        def sample(time, used):
            return json.dumps({"timestamp": time, "payload": {"rate_limits": {"primary": {
                "used_percent": used, "window_minutes": 300, "resets_in_seconds": 60}}}})

        lines = [sample("2026-01-01T00:01:00Z", 45), sample("2026-01-01T00:00:00Z", 10)]
        stamp, windows = usage.read_limits(lines, 0, (None, {}))
        self.assertEqual(windows[300], (45, stamp + 60))
        self.assertIn("unknown", next(usage.describe(windows, stamp + 61)))
