#!/usr/bin/env python3
"""Send a finished build to the owner's play PC over the home network. Doesn't touch GitHub.

    .team/run.cmd share_build.py --folder "\\\\server\\share\\builds"    once on each PC: the folder both PCs can open
    .team/run.cmd share_build.py Game-20260131-154500-abc1234.zip   send this build
    .team/run.cmd share_build.py                                    what's there now

The game's launcher reads latest.txt there: the build's name, its SHA-256 and its size. That file changes last,
so a half-copied build is never offered. Only the newest builds are kept.
"""
import argparse
import hashlib
import os
import re
import shutil
import sys
import time
from pathlib import Path

KEEP = 2
NOTE = Path.home() / ".game-builds"  # one line: the folder. Kept out of Git, because it's different for every home
NAME = re.compile(r"([A-Za-z0-9_]+)-(\d{8}-\d{6}-[0-9a-f]{7,40})\.zip")


def shared():
    if not NOTE.is_file():
        sys.exit('This PC doesn\'t know where builds go yet. Run: .team/run.cmd share_build.py --folder "<folder both PCs can open>"')
    folder = Path(NOTE.read_text(encoding="utf-8-sig").strip())
    if not folder.is_dir():
        sys.exit(f"Can't open {folder}. Is that computer on, and is this PC signed in to it?")
    return folder


def latest(folder):
    """The build on offer as (name, sha256, size), or None."""
    note = folder / "latest.txt"
    found = re.fullmatch(r"(\S+) ([0-9a-f]{64}) (\d+)", note.read_text(encoding="ascii").strip()) if note.is_file() else None
    return found.groups() if found else None


def send(path, folder=None):
    """Copy the build, check the copy, then offer it. Returns the folder it's in."""
    path, began = Path(path), time.monotonic()
    parts = NAME.fullmatch(path.name)
    if not parts or not path.is_file():
        raise ValueError(f"Expected a build called like Game-20260131-154500-abc1234.zip, not {path.name}")
    game, build = parts.groups()
    folder = Path(folder or shared()) / game
    folder.mkdir(exist_ok=True)
    now = latest(folder)
    if now and now[0] > build:
        raise ValueError(f"{now[0]} is newer and already there. The launcher only offers the newest")
    part = folder / (path.name + ".part")
    digest = hashlib.sha256()
    with path.open("rb") as source, part.open("wb") as copy:
        while block := source.read(4 << 20):
            digest.update(block)
            copy.write(block)
    if part.stat().st_size != path.stat().st_size:
        raise OSError("The copy is incomplete. Nothing was offered")
    os.replace(part, folder / path.name)
    note = folder / "latest.part"
    note.write_text(f"{build} {digest.hexdigest()} {path.stat().st_size}\n", encoding="ascii")
    os.replace(note, folder / "latest.txt")
    for old in sorted(p for p in folder.glob(f"{game}-*.zip") if NAME.fullmatch(p.name))[:-KEEP]:
        try:
            old.unlink()
        except OSError:  # someone is still downloading it. The next build clears it
            pass
    log_and_clear(path, began)
    return folder


def log_and_clear(path, began):
    """One line in the building log, then the old builds go if the owner wants that (.team/my-team.md)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # a game's own script may have loaded this one
    import tidy
    import worklog
    worklog.note("send build", True, time.monotonic() - began, path.resolve().parent, detail=path.name)
    tidy.after_send(path)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Send a finished build to the play PC over the home network.")
    parser.add_argument("build", nargs="?", type=Path)
    parser.add_argument("--folder", help="the folder both PCs can open")
    args = parser.parse_args()
    if args.folder:
        if not Path(args.folder).is_dir():
            sys.exit(f"Can't open {args.folder}. Make the folder first, or sign in to that computer in File Explorer.")
        NOTE.write_text(args.folder + "\n", encoding="utf-8")
        print(f"Builds go to {args.folder}")
    if args.build:
        try:
            folder = send(args.build)
        except (ValueError, OSError) as problem:
            sys.exit(str(problem))
        print(f"Sent. The launcher offers {latest(folder)[0]} within a few seconds.")
    elif not args.folder:
        root = shared()
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):
            found = latest(folder)
            print(f"{folder.name}: {found[0] if found else 'no build yet'}, "
                  f"{shutil.disk_usage(root).free / 2**30:.0f} GB free there")


if __name__ == "__main__":
    main()
