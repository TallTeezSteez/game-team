"""Checks that the team files are whole, and that install and clean-up can't lose work."""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "team")]
import ask_local  # noqa: E402
import check_setup  # noqa: E402
import cleanup  # noqa: E402
import install  # noqa: E402
import precheck  # noqa: E402
import usage  # noqa: E402
import words  # noqa: E402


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
        git(self.game, "config", "maintenance.auto", "false")  # Git tidies in the background, which changed files during a test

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
            self.assertIn(role["first"], install.FIRST)
            self.assertTrue(role["why"])

    def test_links_to_team_files_exist(self):
        files = install.build()
        for rel, text in files.items():
            for link in re.findall(r"\.team/[\w./-]+\.(?:md|py|cmd|sh)", text):
                self.assertIn(link, files, f"{rel} points at {link}")

    def test_lead_knows_every_role(self):
        lead = (ROOT / "team/shared/lead.md").read_text(encoding="utf-8")
        for path in (ROOT / "team/roles").glob("*.md"):
            self.assertIn(f"| {path.stem} |", lead)

    def test_every_skill_is_named_where_all_agents_read(self):
        block = (ROOT / "team/shared/agents-block.md").read_text(encoding="utf-8")
        for path in (ROOT / "team/skills").glob("*/SKILL.md"):
            if path.parent.name != "team":  # the Lead's own, started by the owner
                self.assertIn(f"`{path.parent.name}`", block)

    def test_job_limits_agree_everywhere(self):
        text = {name: (ROOT / name).read_text(encoding="utf-8") for name in (
            "team/shared/builders.md", "team/shared/lead.md", "team/shared/agents-block.md", "README.md",
            "team/skills/team-swarm/SKILL.md", "team/skills/team-second-pc/SKILL.md")}
        self.assertIn("| Normal | 3 |", text["team/shared/builders.md"])
        self.assertIn("| Swarm | 8, and 12 at most |", text["team/shared/builders.md"])
        for name in ("team/shared/lead.md", "team/shared/agents-block.md"):
            self.assertIn("**Three jobs build at once at most,** over all PCs and games together", text[name])
        self.assertIn("**Up to three jobs** build at once by default, over all PCs and games together", text["README.md"])
        self.assertIn("8 at once unless he names a number, 12 at most", text["team/skills/team-swarm/SKILL.md"])
        self.assertIn("The limit stays 3 for all PCs together", text["team/skills/team-second-pc/SKILL.md"])
        for name, page in text.items():
            self.assertNotRegex(page, r"(?i)one (job builds|thing is built) at a time", name)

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

    def test_every_game_type_has_test_menu_items(self):
        types = (ROOT / "team/shared/game-types.md").read_text(encoding="utf-8").split("## What changes")[0]
        menu = (ROOT / "team/shared/dev-menu.md").read_text(encoding="utf-8").split("| Type | Add")[1].split("\n\n")[0]
        want = [t for t in re.findall(r"^\| ([^|]+?) \|", types, re.M) if t != "Type" and not t.startswith("-")]
        have = [t for row in re.findall(r"^\| ([^|]+?) \|", menu, re.M) for t in row.split(", ")]
        self.assertEqual(sorted(want), sorted(have))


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
        self.assertIn("`.claude/skills/brief/SKILL.md`", (self.game / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertFalse(install.install(self.game)["updated"])

    def test_codex_only_skill_has_a_route_for_claude(self):
        self.put(".agents/skills/brief/SKILL.md", "mine")
        install.install(self.game)
        self.assertIn("`.agents/skills/brief/SKILL.md`", (self.game / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertFalse((self.game / ".claude/skills/brief").exists())

    def test_spoken_idea_uses_game_terms_first_and_keeps_unrelated_matches(self):
        install.install(self.game)
        self.put(".team/my-words.md", "| Words | Meaning |\n| --- | --- |\n| “Feels delayed” | dialogue timing |\n")
        matches = list(words.lookup(self.game / ".team", "It FEELS delayed! Little freezes, laggy and choppy. Decode."))
        self.assertEqual(len(matches), 3)
        self.assertIn("dialogue timing", matches[0])
        self.assertIn("hitch", matches[1])
        self.assertIn("low frame rate", matches[2])
        self.assertNotIn("input lag", str(matches))
        self.assertFalse(list(words.lookup(self.game / ".team", "Decode.")))
        for side in (".agents", ".claude"):
            brief = (self.game / side / "skills/brief/SKILL.md").read_text(encoding="utf-8")
            for step in ("words.py", "pipelines.md", 'wait for "go"', "handoff.md", "DONE WHEN", "builds.md"):
                self.assertIn(step, brief)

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

    def test_new_game_gets_the_starter_but_keeps_what_is_there(self):
        self.put("AGENTS.md", "mine")
        added = install.start(self.game)
        install.install(self.game)
        self.assertEqual((self.game / "AGENTS.md").read_text(encoding="utf-8").split("\n")[0], "mine")
        for rel in (".gitignore", ".gitattributes", "docs/design.md", "docs/assets.md", "PROGRESS.md"):
            self.assertIn(rel, added)
            self.assertTrue((self.game / rel).is_file())
        self.assertFalse(install.start(self.game))
        self.assertFalse(any(install.install(self.game).values()))

    def test_t3_buttons_run_scripts_that_exist_and_belong_to_the_game(self):
        files = install.build()
        for button in json.loads(files["t3.json"])["scripts"]:
            self.assertTrue(button["command"].startswith(".\\.team\\run.cmd "))
            self.assertIn(".team/" + button["command"].split()[1], files)
        self.put("t3.json", "{}")
        install.install(self.game)
        self.assertEqual((self.game / "t3.json").read_text(encoding="utf-8"), "{}")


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
            if os.name != "nt":
                self.skipTest("links not allowed here")
            subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            "New-Item -ItemType Junction -Path Intermediate -Target ../outside"],
                           cwd=self.game, check=True, capture_output=True)
        with mock.patch.object(cleanup, "unreal_open", return_value=False):
            cleanup.remove(self.game, ["build-cache"])
        self.assertTrue((outside / "keep.txt").exists())

    def test_finds_duplicates(self):
        self.put("a.bin", "z" * 60_000)
        self.put("b.bin", "z" * 60_000)
        git(self.game, "add", ".")
        self.assertEqual(cleanup.duplicates(self.game)[0][1], ["a.bin", "b.bin"])

    def test_names_big_folders_in_saved(self):
        self.put("Saved/Flight/Builds/a.zip", "z" * 500)
        self.put("Saved/Flight/small.txt")
        self.put("Saved/Photos/loose.png", "z" * 400)
        self.put("Saved/SaveGames/me.sav", "z" * 900)
        with mock.patch.object(cleanup, "PILE", 300):
            found = {text.split(":")[0]: number for number, text in cleanup.saved_piles(self.game)}
        self.assertEqual(found, {"Saved/Flight/Builds": 500, "Saved/Photos": 400})

    def test_report_changes_nothing(self):
        self.put("Saved/Logs/old.log", days_old=30)
        self.put("one.txt")
        git(self.game, "add", "one.txt")
        git(self.game, "commit", "-m", "x")
        before = sorted(self.game.rglob("*"))
        with mock.patch("builtins.print"):
            cleanup.report(self.game)
        self.assertEqual(before, sorted(self.game.rglob("*")))


class Precheck(GameCase):
    def setUp(self):
        super().setUp()
        self.put("README.md")
        self.put("Content/rock.uasset", "one")
        self.save("start")
        git(self.game, "checkout", "-b", "job")

    def save(self, message):
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", message)

    def result(self, *allow):
        found, _ = precheck.check(self.game, "main", allow)
        return [k for k, _ in found], " ".join(t for _, t in found)

    def test_clean_branch_passes(self):
        self.put("Source/a.py", "print(1)\n")
        self.save("work")
        self.assertEqual(self.result("Source"), ([], ""))

    def test_card_base_excludes_earlier_jobs_in_play(self):
        self.put("Content/bridge.uasset")
        self.save("already in play")
        base = cleanup.git(self.game, "rev-parse", "HEAD").strip()
        self.put("Source/mill.cpp")
        self.save("new job")
        found, paths = precheck.check(self.game, base, ["Source"])
        self.assertEqual(found, [])
        self.assertEqual(paths, ["Source/mill.cpp"])
        self.assertIn("outside", self.result("Source")[1])

    def test_unsaved_work_and_main_fail(self):
        self.put("Source/a.py")
        self.assertIn("aren't saved", self.result()[1])
        git(self.game, "stash", "-u")
        git(self.game, "checkout", "main")
        self.assertIn("main version", self.result()[1])

    def test_outside_folders_fails_even_for_a_similar_name(self):
        self.put("Source2/a.py")
        self.save("work")
        self.assertIn("outside", self.result("Source")[1])

    def test_leftovers_conflicts_and_keys_fail(self):
        self.put("Content/TMP_test.umap")
        self.put("Source/a.py", "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> other\n")
        self.put("Source/b.py", "key = 'ghp_" + "a" * 36 + "'\n")
        self.save("work")
        kinds, text = self.result()
        self.assertEqual(kinds, ["FAIL"] * 3)
        for word in ("Leftover", "conflict", "key or password"):
            self.assertIn(word, text)

    def test_proof_films_stay_on_the_pc(self):
        self.put("docs/captures/walk.mp4", "x" * 3_000_000)
        self.put("docs/captures/run.mp4", "y" * 3_000_000)
        self.put("ArtSource/reference.png", "z" * 4_900_000)
        git(self.game, "add", ".")
        git(self.game, "commit", "-m", "films")
        found = [text for kind, text in precheck.check(self.game, "main")[0] if kind == "FAIL"]
        self.assertEqual(len(found), 1)
        self.assertIn("docs/captures/", found[0])

    def test_big_file_outside_lfs_fails(self):
        self.put("Content/big.bin", "z" * 5_000_001)
        self.save("work")
        self.assertIn("Git LFS", self.result()[1])
        self.put(".gitattributes", "*.bin filter=lfs\n")
        git(self.game, "add", ".gitattributes")
        git(self.game, "commit", "-m", "lfs")
        # Adding a rule after committing a large blob does not migrate its bytes.
        self.assertIn("Git LFS", self.result()[1])

    def test_same_unreal_file_on_another_branch_is_flagged(self):
        self.put("Content/rock.uasset", "mine")
        self.save("mine")
        git(self.game, "checkout", "-b", "theirs", "main")
        self.put("Content/rock.uasset", "theirs")
        self.save("theirs")
        git(self.game, "update-ref", "refs/remotes/origin/theirs", "theirs")
        git(self.game, "checkout", "job")
        kinds, text = self.result()
        self.assertEqual(kinds, ["LOOK"])
        self.assertIn("rock.uasset", text)

    def test_sign_off_line(self):
        head = "abc1234" + "0" * 33

        def kinds(line):
            return [k for k, _ in precheck.signed_off(line, head)]

        self.assertEqual(kinds("All good, trust me"), ["FAIL"])
        self.assertEqual(kinds(precheck.EXAMPLE), [])
        self.assertEqual(kinds("- **CHECK:** small".replace("**", "") + " | built by Lead | checked by Lead | PASS | abc1234"), [])
        self.assertEqual(kinds("CHECK: medium | built by Claude A | checked by claude a | PASS | abc1234"), ["FAIL"])
        self.assertEqual(kinds("CHECK: large | built by A | checked by tester B | PASS | abc1234"), ["FAIL"])
        self.assertEqual(kinds("CHECK: large | built by A | checked by tester B and reviewer C | PASS | `abc1234`"), [])
        self.assertEqual(kinds(precheck.EXAMPLE.replace("PASS", "SEND BACK")), ["FAIL"])
        self.assertEqual(kinds(precheck.EXAMPLE.replace("abc1234", "def5678")), ["FAIL"])
        self.assertEqual(kinds(precheck.EXAMPLE.replace("PASS", "SEND BACK") + "\n" + precheck.EXAMPLE), [])


class Setup(GameCase):
    def found(self):
        return {text: kind for kind, text in check_setup.team_files(self.game)}

    def test_team_files(self):
        self.assertEqual(list(self.found().values()), ["FIX"])
        install.install(self.game)
        self.assertEqual(list(self.found().values()), ["OK"])
        path = self.game / ".team/lead.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(list(self.found().values()), ["OK"])
        self.put(".team/rules.md", "edited")
        (self.game / ".team/lead.md").unlink()
        self.assertEqual(sorted(self.found().values()), ["FIX", "LOOK"])

    def test_upgrade_warns_about_old_build_rules_without_rewriting_them(self):
        for old in ("push, merge into `play` and send a quick build", "A batch from `play` gets one pull request"):
            rules = self.put("AGENTS.md", old + "\n")
            install.install(self.game)
            self.assertIn(old, rules.read_text(encoding="utf-8"))
            self.assertIn("LOOK", self.found().values())
        self.put("AGENTS.md", (ROOT / "starter/AGENTS.md").read_text(encoding="utf-8"))
        install.install(self.game)
        self.assertEqual(list(self.found().values()), ["OK"])

    def test_practice_job_has_the_planted_problems(self):
        folder = self.game / "practice"
        check_setup.practice(folder)
        found, changed = precheck.check(folder, "main", ["game"])
        self.assertEqual([k for k, _ in found], ["FAIL", "FAIL"])
        spot = {}
        exec((folder / "game/cannon.py").read_text(encoding="utf-8"), spot)
        self.assertEqual((spot["damage"](0), spot["damage"](0, rain=True)), (100, 80))
        self.assertLess(spot["damage"](290, rain=True), 0)
        with self.assertRaises(SystemExit):
            check_setup.practice(folder)


class Usage(unittest.TestCase):
    NOW = 1_800_000_000

    def lines(self, used, days):
        return " ".join(usage.describe({10080: (used, self.NOW + days * 86400)}, self.NOW))

    def test_advice(self):
        self.assertIn("Reserve low", self.lines(100, 5))
        self.assertNotIn("push", self.lines(40, 1))
        self.assertIn("60% left", self.lines(40, 5))
        self.assertIn("has reset", self.lines(100, -1))

    def test_reads_newest_numbers_and_skips_broken_lines(self):
        def line(used):
            return json.dumps({"payload": {"type": "token_count", "rate_limits": {
                "primary": {"used_percent": 5, "window_minutes": 300, "resets_at": self.NOW},
                "secondary": {"used_percent": used, "window_minutes": 10080, "resets_at": self.NOW}}}})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sessions/2026/12/16/rollout.jsonl"
            path.parent.mkdir(parents=True)
            path.write_text("\n".join([line(10), line(62), '{"rate_limits" broken', '{"payload": {"rate_limits": null}}']))
            self.assertEqual(usage.latest(Path(temp))[1][10080], (62.0, self.NOW))
            self.assertEqual(usage.latest(Path(temp) / "none"), (None, {}))


class Local(unittest.TestCase):
    def test_picks_the_biggest_that_fits(self):
        models = [{"name": "small", "size": 4e9}, {"name": "good", "size": 8e9}, {"name": "huge", "size": 18e9},
                  {"name": "nomic-embed", "size": 9e9}]
        self.assertEqual(ask_local.pick(models, 10), "good")
        self.assertIsNone(ask_local.pick(models, 1))

    def test_stays_off_while_unreal_is_open_or_unknown(self):
        for state in (True, None):
            with mock.patch.object(ask_local, "unreal_open", return_value=state), \
                    mock.patch.object(sys, "argv", ["x", "hi"]), mock.patch.object(ask_local, "call") as call, \
                    self.assertRaises(SystemExit):
                ask_local.main()
            call.assert_not_called()

    def test_asks_and_frees_the_card(self):
        seen = []

        class Fake(BaseHTTPRequestHandler):
            def reply(self, data):
                body = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self.reply({"models": [{"name": "good", "size": 8e9}]})

            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.reply({"message": {"content": "two errors"}})

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "long.log"
            log.write_text("start" + "x" * 90_000 + "the end")
            with mock.patch.dict(os.environ, {"OLLAMA_HOST": f"127.0.0.1:{server.server_port}", "no_proxy": "127.0.0.1"}), \
                    mock.patch.object(ask_local, "unreal_open", return_value=False), \
                    mock.patch.object(sys, "argv", ["x", "errors?", "--file", str(log)]), mock.patch("builtins.print") as out:
                ask_local.main()
        self.assertIn("two errors", out.call_args[0][0])
        sent = seen[0]
        self.assertEqual((sent["model"], sent["keep_alive"]), ("good", 0))
        text = sent["messages"][1]["content"]
        self.assertTrue("start" in text and text.endswith("the end") and len(text) < 37_000)


if __name__ == "__main__":
    unittest.main()
