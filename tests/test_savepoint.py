"""Runs the progress page's own test when Node 24 or newer is here. Python alone still checks that nothing private slipped in."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "team"))
import my_team  # noqa: E402

PAGE = Path(__file__).resolve().parent.parent / "savepoint"


def node():
    found = shutil.which("node")
    version = subprocess.run([found, "--version"], capture_output=True, text=True).stdout if found else ""
    match = re.match(r"v(\d+)\.(\d+)", version)
    return found if match and (int(match[1]), int(match[2])) >= (22, 13) else None


class SavePoint(unittest.TestCase):
    @unittest.skipUnless(node(), "needs Node")
    def test_page(self):
        done = subprocess.run([node(), "--no-warnings", "test.mjs"], cwd=PAGE, capture_output=True, text=True, encoding="utf-8", timeout=90)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    @unittest.skipUnless(node(), "needs Node")
    def test_nothing_private_on_stream(self):
        """Hundreds of made-up projects that change at random, while GitHub answers only now and then."""
        done = subprocess.run([node(), "--no-warnings", "test-private.mjs"], cwd=PAGE, capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    @unittest.skipUnless(node(), "needs Node")
    def test_pictures_and_sounds(self):
        done = subprocess.run([node(), "--no-warnings", "test-media.mjs"], cwd=PAGE, capture_output=True, text=True, encoding="utf-8", timeout=90)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_the_settings_page_knows_the_same_settings(self):
        """It writes the message for the AI, so a name or choice that my_team.py doesn't know would be lost."""
        text = (PAGE / "team-settings.html").read_text(encoding="utf-8")
        groups = json.loads(re.search(r"const TEAM=(.*?);\nconst NEEDS", text, re.S)[1])
        asked = {question[0]: question[3] for _, _, questions in groups for question in questions}
        ranges = {question[0]: question[4]["range"] for _, _, questions in groups for question in questions if len(question) > 4}
        self.assertEqual(set(asked), set(my_team.SETTINGS))
        for name, (normal, allowed) in my_team.SETTINGS.items():
            values = [choice[0].lower() for choice in asked[name] or []]
            self.assertEqual(bool(values), allowed is not None, name)
            if values:
                self.assertEqual(values[0], normal, name)
                if isinstance(allowed[0], int):
                    self.assertTrue(all(allowed[0] <= int(value) <= allowed[1] for value in values), name)
                    self.assertEqual(ranges.get(name, list(allowed)), list(allowed), name)
                else:
                    self.assertEqual(set(values), set(allowed), name)

    def test_the_owners_own_files_stay_out(self):
        for name in ("snapshot.json", "art/x.webp", "data/github.token", "data/savepoint.db"):
            hidden = subprocess.run(["git", "check-ignore", "-q", f"savepoint/{name}"], cwd=PAGE.parent)
            self.assertEqual(hidden.returncode, 0, name)


if __name__ == "__main__":
    unittest.main()
