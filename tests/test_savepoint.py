"""Runs the progress page's own test when Node 24 or newer is here. Python alone still checks that nothing private slipped in."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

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

    def test_the_owners_own_files_stay_out(self):
        for name in ("snapshot.json", "art/x.webp", "data/github.token", "data/savepoint.db"):
            hidden = subprocess.run(["git", "check-ignore", "-q", f"savepoint/{name}"], cwd=PAGE.parent)
            self.assertEqual(hidden.returncode, 0, name)


if __name__ == "__main__":
    unittest.main()
