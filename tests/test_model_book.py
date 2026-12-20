import json
import subprocess
from unittest import mock

import test_team
from test_team import install
import model_book

HAT = {"triangles": 46000, "detail": 800.0, "materials": 11, "texture": 2048, "uv": True, "size_cm": [40.0, 38.0, 35.0]}


class ModelBook(test_team.unittest.TestCase):
    def setUp(self):
        folder = test_team.tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = test_team.Path(folder.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.art, self.page = self.root / "ArtSource/hat.blend", self.root / "docs/models/hat"
        self.art.parent.mkdir()
        self.page.mkdir(parents=True)
        self.art.write_bytes(b"approved")
        (self.page / "README.md").write_text("# Hat\n", encoding="utf-8")
        self.write()

    def write(self, **changes):
        data = {"name": "Hat", "approved": "2026-01-31", "kept": "the other PC", "model": "ArtSource/hat.blend",
                "files": {"ArtSource/hat.blend": model_book.sha(self.art)}, "parts": {"Hat": HAT, "Pin": HAT}}
        (self.page / "model.json").write_text(json.dumps(data | changes), encoding="utf-8")

    def found(self):
        return list(model_book.check(self.root))

    def stopped(self, what, *args):
        with self.assertRaises(SystemExit) as stop:
            what(*args)
        return str(stop.exception)

    def track(self):
        subprocess.run(["git", "-C", str(self.root), "add", "ArtSource"], check=True, capture_output=True)

    def test_installed(self):
        self.assertTrue({".team/model_book.py", ".team/blender_model.py", ".team/model-book.md"} <= set(install.build()))

    def test_unchanged_files_pass_and_say_when_only_this_pc_has_them(self):
        self.assertEqual([level for level, _ in self.found()], ["LOOK", "OK"])
        self.track()
        self.assertEqual([level for level, _ in self.found()], ["OK"])

    def test_a_changed_or_lost_approved_file_is_a_fix(self):
        self.track()
        self.art.write_bytes(b"saved over")
        self.assertEqual([level for level, _ in self.found()], ["FIX"])
        self.art.unlink()
        level, text = self.found()[0]
        self.assertEqual(level, "FIX")
        self.assertIn("the other PC", text)

    def test_files_kept_elsewhere_are_only_mentioned(self):
        self.write(files={"ArtSource/hat.blend": model_book.sha(self.art), "Saved/hat.fbx": "0"})
        self.track()
        self.assertEqual([level for level, _ in self.found()], ["LOOK"])

    def test_a_broken_page_says_what_is_missing(self):
        for changes, words in (({"parts": {}}, "parts is missing"), ({"model": "other.blend"}, "one of the files"), ({"name": 3}, "name is missing")):
            self.write(**changes)
            self.assertIn(words, self.stopped(self.found))
        for part in (HAT | {"materials": None}, {"detail": 1.0}, HAT | {"size_cm": [1, 2]}, HAT | {"size_cm": [1, 2, "3"]}, 5):
            self.write(parts={"Hat": part})
            self.assertIn("part Hat", self.stopped(self.found))
        (self.page / "model.json").write_text("[]", encoding="utf-8")
        self.assertIn("Can't use", self.stopped(self.found))

    def test_every_way_a_variation_can_be_worse_is_named(self):
        self.assertEqual(list(model_book.weaker("Hat", HAT, HAT)), [])
        for change, words in (({"detail": 700.0}, "less detail"), ({"materials": 10}, "10 materials"), ({"texture": 1024}, "1024 pixels"),
                              ({"uv": False}, "UV map"), ({"size_cm": [40.0, 38.0, 50.0]}, "50.0 cm high")):
            worse = list(model_book.weaker("Hat", HAT, HAT | change))
            self.assertEqual(len(worse), 1)
            self.assertIn(words, worse[0])
        self.assertEqual(list(model_book.weaker("Hat", HAT, HAT | {"size_cm": [80.0, 76.0, 70.0]}, True)), [])

    def test_compare_takes_the_chosen_or_renamed_parts(self):
        new = self.root / "new.blend"
        new.write_bytes(b"x")
        with mock.patch.object(model_book, "blender", return_value=[{"HatWinter": HAT | {"materials": 2}, "Pin": HAT}]):
            self.assertIn("no part called Hat", self.stopped(model_book.compare, self.root, self.page, new))
            self.assertEqual(model_book.compare(self.root, self.page, new, ["Pin"]), [])
            self.assertEqual(len(model_book.compare(self.root, self.page, new, ["Hat=HatWinter", "Pin"])), 1)
            self.assertIn("no part called Boots", self.stopped(model_book.compare, self.root, self.page, new, ["Boots"]))

    def test_measure_takes_a_pattern_too(self):
        with mock.patch.object(model_book, "blender", return_value=[{"BootLeft": HAT, "BootRight": HAT, "Hat": HAT}]):
            self.assertEqual(list(model_book.measure(self.art, ["Boot*"])), ["BootLeft", "BootRight"])
            self.assertEqual(list(model_book.measure(self.art, ["Hat", "Boot*"])), ["Hat", "BootLeft", "BootRight"])
            self.assertIn("no part called Glove*", self.stopped(model_book.measure, self.art, ["Glove*"]))

    def test_compare_stops_without_the_real_original(self):
        new = self.root / "new.blend"
        new.write_bytes(b"x")
        with mock.patch.object(model_book, "blender", return_value=[{"Hat": HAT, "Pin": HAT}]):
            self.assertEqual(model_book.compare(self.root, self.page, new), [])
            for content, words in ((b"saved over", "was changed"), (b"version https://git-lfs.github.com/spec/v1\n", "git lfs pull")):
                self.art.write_bytes(content)
                self.assertIn(words, self.stopped(model_book.compare, self.root, self.page, new))
            self.art.unlink()
            self.assertIn("the other PC", self.stopped(model_book.compare, self.root, self.page, new))

    def test_a_file_git_lfs_has_not_downloaded_is_not_called_changed(self):
        self.track()
        self.art.write_bytes(b"version https://git-lfs.github.com/spec/v1\noid sha256:0\n")
        (level, text), = self.found()
        self.assertEqual(level, "LOOK")
        self.assertIn("git lfs pull", text)

    def test_a_sheet_needs_the_real_original_and_never_overwrites(self):
        out, new = self.root / "sheet.png", self.root / "new.blend"
        new.write_bytes(b"x")
        with mock.patch.object(model_book, "blender") as blender:
            model_book.sheet(self.root, out, self.page, new)
            self.assertEqual([row["parts"] for row in blender.call_args[0][0]["rows"]], [["Hat", "Pin"]] * 2)
            model_book.sheet(self.root, out, self.page, wanted=["P*"])
            self.assertEqual([row["parts"] for row in blender.call_args[0][0]["rows"]], [["Pin"]])
            out.write_bytes(b"old picture")
            self.assertIn("already exists", self.stopped(model_book.sheet, self.root, out, self.page, new))
            self.assertIn("end in .png", self.stopped(model_book.sheet, self.root, self.root / "sheet", self.page, new))
            self.art.write_bytes(b"saved over")
            self.assertIn("was changed", self.stopped(model_book.sheet, self.root, self.root / "b.png", self.page, new))
            self.assertEqual(blender.call_count, 2)


if __name__ == "__main__":
    test_team.unittest.main()
