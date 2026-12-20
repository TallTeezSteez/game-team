#!/usr/bin/env python3
"""The model book: check that approved models are still there unchanged, and compare a variation with its original.

    .team/run.cmd model_book.py                              every page: are its files there, with the same content?
    .team/run.cmd model_book.py --measure FILE               print a model's numbers, to fill in a new page
    .team/run.cmd model_book.py --compare PAGE FILE          is this variation at least as detailed as the original?
    .team/run.cmd model_book.py --sheet OUT.png PAGE FILE    both models, same camera, same light, four sides
    .team/run.cmd model_book.py --sheet OUT.png PAGE         only the original, for its page

PAGE is a folder in docs/models. FILE is a .blend, .fbx or .glb. --part Hat looks at one part only, --part "Boot*"
at every part that starts with it. Was the part renamed? Use --part Hat=HatWinter. --resized allows another
size, when the owner asked for one.
The last three open Blender in the background. How the book works is in .team/model-book.md.
"""
import argparse
import fnmatch
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from check_setup import find_program  # noqa: E402
from cleanup import git  # noqa: E402

BOOK = "docs/models"
KEEP = 0.9  # a variation keeps at least this share of the original's detail
SIZE = 0.1  # and stays within this share of its size
PART = {"detail": (int, float), "materials": int, "texture": int, "uv": bool, "size_cm": list}


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def waiting(path):
    """Git LFS left a small note in place of the big file: it hasn't been downloaded yet."""
    with path.open("rb") as file:
        return file.read(40).startswith(b"version https://git-lfs")


def read(folder):
    """A page's model.json, or a stop that says what's wrong with it."""
    path = folder / "model.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for field, kind in (("name", str), ("approved", str), ("files", dict), ("model", str), ("parts", dict)):
            if not isinstance(data.get(field), kind) or not data[field]:
                raise ValueError(f"{field} is missing")
        if data["model"] not in data["files"]:
            raise ValueError("model has to be one of the files")
        for name, part in data["parts"].items():
            for field, kind in PART.items():
                if not isinstance(part, dict) or not isinstance(part.get(field), kind):
                    raise ValueError(f"{field} is missing from part {name}. Fill it in with --measure")
            if len(part["size_cm"]) != 3 or not all(isinstance(side, (int, float)) for side in part["size_cm"]):
                raise ValueError(f"size_cm of part {name} needs three numbers")
    except (OSError, ValueError, AttributeError) as problem:
        sys.exit(f"Can't use {path}: {problem}")
    return data


def original(root, data):
    """The approved file, only when it's really here and unchanged."""
    path = root / data["model"]
    if not path.is_file():
        sys.exit(f"The approved file isn't in this folder: {data['model']}. It is kept at: {data.get('kept', 'not written down')}")
    if waiting(path):
        sys.exit(f"The approved file isn't downloaded yet: {data['model']}. Run git lfs pull first.")
    if sha(path) != data["files"][data["model"]]:
        sys.exit(f"The approved file was changed: {data['model']}. Restore it first.")
    return path


def check(root):
    """(level, text) for every page in the book."""
    pages = sorted(path.parent for path in (root / BOOK).glob("*/model.json"))
    if not pages:
        yield "LOOK", f"No pages in {BOOK} yet. How to make one is in .team/model-book.md"
    for folder in pages:
        data = read(folder)
        missing = [name for name in data["files"] if not (root / name).is_file()]
        later = [name for name in data["files"] if name not in missing and waiting(root / name)]
        changed = [name for name, known in data["files"].items() if name not in missing + later and sha(root / name) != known]
        tracked = set(git(root, "ls-files", "--", *data["files"]).splitlines())
        alone = [name for name in data["files"] if name not in tracked]
        if not (folder / "README.md").is_file():
            yield "FIX", f"{data['name']}: README.md is missing"
        if changed:
            yield "FIX", f"{data['name']}: {len(changed)} approved files were changed, like {changed[0]}. Restore them, never approve by overwriting"
        if missing:
            yield "FIX" if set(missing) & tracked else "LOOK", \
                f"{data['name']}: {len(missing)} files aren't in this folder, like {missing[0]}. They are kept at: {data.get('kept', 'not written down')}"
        if later:
            yield "LOOK", f"{data['name']}: {len(later)} files aren't downloaded yet, like {later[0]}. Run git lfs pull"
        if alone and not missing:
            yield "LOOK", f"{data['name']}: {len(alone)} files are only on this PC, outside Git, like {alone[0]}"
        if not missing + later + changed:
            yield "OK", f"{data['name']}: all {len(data['files'])} approved files are here, unchanged"


def blender(*jobs):
    """Run blender_model.py in the background. Returns what it measured."""
    program = find_program("Blender")
    if not program:
        sys.exit("Blender isn't on this PC, or not in the usual folder.")
    with tempfile.TemporaryDirectory() as folder:
        order, answer = Path(folder, "order.json"), Path(folder, "answer.json")
        order.write_text(json.dumps({"jobs": jobs, "answer": str(answer)}), encoding="utf-8")
        run = subprocess.run([str(program), "--background", "--factory-startup", "-t", "2", "--python-exit-code", "1", "--python",
                              str(Path(__file__).with_name("blender_model.py")), "--", str(order)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if run.returncode or not answer.is_file():
            sys.exit("Blender couldn't do it:\n" + "\n".join((run.stdout + run.stderr).strip().splitlines()[-12:]))
        return json.loads(answer.read_text(encoding="utf-8"))


def measure(path, parts=None):
    if not path.is_file():
        sys.exit(f"{path} isn't there")
    found = blender({"do": "measure", "file": str(path.resolve())})[0]
    if parts:
        chosen = {name: [name] if name in found else fnmatch.filter(found, name) for name in parts}
        gone = [name for name, hits in chosen.items() if not hits]
        if gone:
            sys.exit(f"{path.name} has no part called {', '.join(gone)}. It has: {', '.join(sorted(found))}")
        found = {hit: found[hit] for hits in chosen.values() for hit in hits}
    return found


def weaker(name, old, new, resized=False):
    """Every way the new part falls short of the old one, in plain words."""
    if new["detail"] < old["detail"] * KEEP:
        yield f"{name}: less detail. {new['detail']:.0f} triangles per 100 square cm, the original has {old['detail']:.0f}"
    if new["materials"] < old["materials"]:
        yield f"{name}: {new['materials']} materials, the original has {old['materials']}"
    if new["texture"] < old["texture"]:
        yield f"{name}: largest texture {new['texture']} pixels, the original has {old['texture']}"
    if old["uv"] and not new["uv"]:
        yield f"{name}: no texture layout (UV map)"
    for axis, before, after in zip(("wide", "deep", "high"), old["size_cm"], new["size_cm"]):
        if not resized and abs(after - before) > max(before * SIZE, 0.5):
            yield f"{name}: {after:.1f} cm {axis}, the original is {before:.1f}. Use --resized if the owner asked for that"


def pairs(data, wanted):
    """{original part: variation part} from --part, or every part of the page."""
    chosen = {}
    for text in wanted or ["*"]:
        old, _, new = text.partition("=")
        chosen |= {old: new} if new else {name: name for name in fnmatch.filter(data["parts"], old) or [old]}
    unknown = [name for name in chosen if name not in data["parts"]]
    if unknown:
        sys.exit(f"The page has no part called {', '.join(unknown)}. It has: {', '.join(data['parts'])}")
    return chosen


def compare(root, folder, path, wanted=(), resized=False):
    data = read(folder)
    chosen = pairs(data, wanted)
    original(root, data)  # numbers on a page prove nothing when the model they came from is gone or changed
    found = measure(path, list(chosen.values()))
    return [line for old, new in chosen.items() for line in weaker(old, data["parts"][old], found[new], resized)]


def sheet(root, out, folder, path=None, wanted=()):
    data = read(folder)
    chosen = pairs(data, wanted)
    approved = original(root, data)
    if out.suffix.lower() != ".png":  # Blender adds it by itself, and could then land on an older picture
        sys.exit(f"The picture's name has to end in .png, like {out.name}.png")
    if out.exists():
        sys.exit(f"{out} already exists. Give a new name.")
    rows = [{"label": f"Approved: {data['name']}", "file": str(approved.resolve()), "parts": list(chosen)}]
    if path:
        rows.append({"label": f"Variation: {path.stem}", "file": str(path.resolve()), "parts": list(chosen.values())})
    blender({"do": "sheet", "out": str(out.resolve()), "rows": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--measure", type=Path, metavar="FILE")
    what.add_argument("--compare", type=Path, nargs=2, metavar=("PAGE", "FILE"))
    what.add_argument("--sheet", type=Path, nargs="+", metavar=("OUT PAGE", "FILE"))
    parser.add_argument("--part", action="append", default=[], metavar="NAME[=NEW]")
    parser.add_argument("--resized", action="store_true")
    args = parser.parse_args()
    if args.sheet and len(args.sheet) not in (2, 3):
        parser.error("--sheet needs a new picture's name and a page, then the variation's file if there is one")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    top = git(Path.cwd(), "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("Run this inside the game's folder.")
    root = Path(top)
    if args.measure:
        print(json.dumps(measure(args.measure, args.part), indent=2))
    elif args.compare:
        worse = compare(root, *args.compare, args.part, args.resized)
        print("\n".join(f"FAIL {line}" for line in worse) or "PASS at least as detailed as the original")
        print("Numbers can't judge looks. Make the --sheet, look at it, then show the owner.")
        sys.exit(1 if worse else 0)
    elif args.sheet:
        sheet(root, *args.sheet, wanted=args.part)
        print(f"Saved {args.sheet[0]}")
    else:
        results = list(check(root))
        for level, text in results:
            print(f"{level:<5}{text}")
        sys.exit(1 if any(level == "FIX" for level, _ in results) else 0)


if __name__ == "__main__":
    main()
