import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "team"))
import share_build  # noqa: E402


def name(minute, game="Bell"):
    return f"{game}-20260131-15{minute:02}00-abc1234.zip"


class Share(unittest.TestCase):
    def setUp(self):
        spot = tempfile.TemporaryDirectory()
        self.addCleanup(spot.cleanup)
        self.here, self.there = Path(spot.name, "here"), Path(spot.name, "there")
        self.here.mkdir()
        self.there.mkdir()

    def build(self, minute, data=b"game"):
        path = self.here / name(minute)
        path.write_bytes(data)
        return path

    def test_offers_the_exact_file(self):
        folder = share_build.send(self.build(1, b"one"), self.there)
        self.assertEqual((folder / name(1)).read_bytes(), b"one")
        self.assertEqual(share_build.latest(folder), ("20260131-150100-abc1234", hashlib.sha256(b"one").hexdigest(), "3"))
        self.assertEqual({p.name for p in folder.iterdir()}, {name(1), "latest.txt"})

    def test_never_goes_back_to_an_older_build(self):
        folder = share_build.send(self.build(5), self.there)
        with self.assertRaises(ValueError):
            share_build.send(self.build(4), self.there)
        self.assertEqual(share_build.latest(folder)[0], "20260131-150500-abc1234")

    def test_a_broken_copy_is_not_offered(self):
        folder = share_build.send(self.build(1), self.there)
        with mock.patch.object(share_build.os, "replace", side_effect=OSError("gone")), self.assertRaises(OSError):
            share_build.send(self.build(2), self.there)
        self.assertEqual(share_build.latest(folder)[0], "20260131-150100-abc1234")

    def test_keeps_the_newest_and_leaves_other_files_alone(self):
        (self.there / "Bell").mkdir()
        for other in ("Bell-notes.zip", "mine.txt"):
            (self.there / "Bell" / other).write_text("keep")
        for minute in range(8):
            folder = share_build.send(self.build(minute), self.there)
        self.assertEqual({p.name for p in folder.iterdir()},
                         {name(m) for m in range(3, 8)} | {"latest.txt", "Bell-notes.zip", "mine.txt"})

    def test_refuses_other_names(self):
        path = self.here / "Bell.zip"
        path.write_bytes(b"x")
        with self.assertRaises(ValueError):
            share_build.send(path, self.there)

    def test_says_what_to_do_without_a_folder(self):
        with mock.patch.object(share_build, "NOTE", self.here / "none"), self.assertRaises(SystemExit) as stop:
            share_build.shared()
        self.assertIn("--folder", str(stop.exception))


if __name__ == "__main__":
    unittest.main()
