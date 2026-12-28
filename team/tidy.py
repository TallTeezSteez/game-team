#!/usr/bin/env python3
"""Clear old builds, test runs and logs in every work copy of this game on this PC. Shows the list only, unless you say --do.

    .team/run.cmd tidy.py         what would go, and what stays and why
    .team/run.cmd tidy.py --do    clear it

Sending a build does this by itself once "Clean up by itself" in .team/my-team.md says yes.

It only knows folders in Saved named like 20260131-154500-abc1234 inside Builds, Releases or Friends, their zips in Delivery, and
what's in Runs. Always stays: the newest builds, the newest checked one (verified.txt), what the board still names, what
is running, and a build whose keep.txt still counts. No answer about the board or the open programs? Then every build stays.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import cleanup  # noqa: E402
import my_team  # noqa: E402
import worklog  # noqa: E402
from cleanup import DAY, git, is_link, nice, size  # noqa: E402

NAME = re.compile(r"\d{8}-\d{6}-([0-9a-f]{7,40})(?:-dirty)?")
KINDS = ("Builds", "Releases", "Friends")
FRESH = 6 * 3600  # seconds. A younger build may still be in the making
NOTED = 14  # days a test run with a keep.txt stays


def copies(root):
    """Every work copy of this game on this PC, the main one first."""
    found = []
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = Path(line[9:])
            if path.is_dir() and not is_link(path):
                found.append(path.resolve())
    return found


def on_board(root):
    """The commits the board still talks about, or None if it can't be read. Finished jobs don't count."""
    import board
    try:
        text = (board.find(root) or {}).get("body")
    except (SystemExit, OSError, ValueError):
        return None
    if not text:
        return None
    text = re.sub(r"^## Done\s*$.*?(?=^## |\Z)", "", text.replace("\r\n", "\n"), flags=re.M | re.S)
    text = re.sub(r"^- \[x\].*$", "", text, flags=re.M | re.I)
    return set(re.findall(r"\b[0-9a-f]{7,40}\b", text))


def running():
    """The command or path of every open program in small letters, or None if the PC won't say."""
    ask = (["powershell", "-NoProfile", "-Command", "(Get-Process).Path"] if os.name == "nt" else ["ps", "-A", "-o", "args="])
    try:
        told = subprocess.run(ask, capture_output=True, text=True, errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return told.stdout.lower().splitlines() if told.returncode == 0 and told.stdout.strip() else None


def held(root, stage, commit):
    """Does its keep.txt still count? Until the build's change is in play, or in main if the note starts with "batch"."""
    note = stage / "keep.txt"
    if not note.exists():
        return False
    first = (note.read_text(encoding="utf-8-sig", errors="replace").split() or [""])[0].lower().strip(":,.")
    if first == "always":
        return True
    target = cleanup.main_branch(root) if first == "batch" else "origin/play"
    return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, target or "origin/main"],
                          capture_output=True).returncode != 0


def spots(copy, names):
    """Folders with these names in Saved, or one level down in it. Never through a link."""
    saved = copy / "Saved"
    if not saved.is_dir() or is_link(saved):
        return []
    tops = [p for p in saved.iterdir() if p.is_dir() and not is_link(p)]
    return [p for top in tops for p in ([top] if top.name in names else [top / n for n in names])
            if p.is_dir() and not is_link(p)]


def age(name):
    try:
        return time.time() - time.mktime(time.strptime(name[:15], "%Y%m%d-%H%M%S"))
    except (ValueError, OverflowError):
        return 0


def plan(root, sending=""):
    """[(path, why it may go)], [notes]. Changes nothing."""
    values, notes = my_team.read(root)
    git(root, "fetch", "-q", "origin")
    named, active = on_board(root), running()
    sure = named is not None and active is not None
    if not sure:
        notes.append("Couldn't read the board or the open programs, so every build stays this time")
    going, limit = [], time.time() - int(values["Test runs kept, days"]) * DAY
    for copy in copies(root):
        busy = any(str(copy / "Saved").lower() in line for line in active or ())
        if busy:
            notes.append(f"{copy.name}: something from here is running, so its builds and test runs stay")
        found = {}  # kind: {name: [paths]}
        for place in spots(copy, KINDS):
            for stage in place.iterdir():
                if stage.is_dir() and not is_link(stage) and NAME.fullmatch(stage.name):
                    found.setdefault(place, {}).setdefault(stage.name, []).append(stage)
        for place in spots(copy, ("Delivery",)):
            for parcel in place.glob("*.zip"):
                name = re.search(NAME.pattern + r"(?=\.zip$)", parcel.name)
                if name and not is_link(parcel):
                    home = next((builds for builds in found.values() if name[0] in builds), None)
                    (found.setdefault(place, {}) if home is None else home).setdefault(name[0], []).append(parcel)
        for builds in found.values() if sure and not busy else ():
            # One that failed halfway is only a log. It doesn't take the place of a real build.
            real = [n for n, paths in builds.items() if any(p.is_file() or any(q.is_dir() for q in p.iterdir()) for p in paths)]
            stay = set(sorted(real)[-int(values["Builds kept"]):]) | {sending}
            stay |= set(sorted(n for n, paths in builds.items() if any((p / "verified.txt").exists() for p in paths))[-1:])
            for name, paths in sorted(builds.items()):
                commit = NAME.fullmatch(name)[1]
                if (name in stay or age(name) < FRESH or any(commit.startswith(c) or c.startswith(commit) for c in named)
                        or any(held(root, p, commit) for p in paths)):
                    continue
                going += [(p, "old build") for p in paths]
        for place in spots(copy, ("Runs",)) if not busy and active is not None else ():
            for test in place.iterdir():
                last = time.time() - NOTED * DAY if (test / "keep.txt").exists() else limit
                if test.is_dir() and not is_link(test) and test.stat().st_mtime < min(last, limit):
                    going.append((test, "old test run"))
        old = cleanup.removable(copy, int(values["Unreal logs kept, days"]))
        going += [(p, "old log") for p in old["logs"]] + [(p, "old crash report") for p in old["crashes"]]
        going += [(p, "Python leftovers") for p in old["pycache"]]
    return going, notes


def tracked(copy, path):
    """True when Git knows something in it, or won't say."""
    told = subprocess.run(["git", "-C", str(copy), "--literal-pathspecs", "ls-files", "-z", "--", str(path)], capture_output=True)
    return bool(told.returncode or told.stdout)


def clear(root, going):
    """Removes them. Returns (bytes, [what stayed after all])."""
    homes, freed, stayed = sorted(copies(root), key=lambda p: -len(str(p))), 0, []
    for path, _ in going:
        copy = next((c for c in homes if path.is_relative_to(c)), None)
        if copy is None or path.resolve() != path or tracked(copy, path):
            stayed.append(f"{path}: not ours to remove")
            continue
        number = size(path)
        try:
            if path.is_dir():
                # Windows won't rename a folder with something open in it, so a running build never loses half its files.
                last = path.with_name(path.name + ".going")
                path.rename(last)
                shutil.rmtree(last)
            else:
                path.unlink()
            freed += number
        except OSError as problem:
            stayed.append(f"{path}: {problem.strerror}")
    return freed, stayed


def leftovers(root):
    """Folders an earlier clean-up couldn't finish."""
    return [(p, "half cleared before") for copy in copies(root) for place in spots(copy, (*KINDS, "Runs"))
            for p in place.glob("*.going") if p.is_dir() and not is_link(p)]


def after_send(parcel):
    """Called when a build has been sent. It never stops or fails the sending."""
    began = time.monotonic()
    try:
        parcel = Path(parcel).resolve()
        top = git(parcel.parent, "rev-parse", "--show-toplevel").strip()
        if not top or my_team.read(top)[0]["Clean up by itself"] != "yes":
            return
        root = Path(top).resolve()
        name = re.search(NAME.pattern, parcel.name)
        going, notes = plan(root, name[0] if name else "")
        freed, stayed = clear(root, [item for item in leftovers(root) + going if item[0] != parcel])
        for text in notes + stayed:
            print(f"Clean-up: {text}")
        print(f"Clean-up: {nice(freed)} of old builds, test runs and logs gone")
        worklog.note("clean-up", not stayed, time.monotonic() - began, root, detail=f"{nice(freed)} back")
    except Exception as problem:  # noqa: BLE001  the build is already with the owner
        print(f"The clean-up stopped: {problem}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Clear old builds, test runs and logs in every work copy of this game.")
    parser.add_argument("--do", action="store_true", help="clear them. Without it, only the list")
    args = parser.parse_args()
    top = git(Path(__file__).resolve().parent, "rev-parse", "--show-toplevel").strip() or sys.exit("This isn't inside a Git project.")
    root = Path(top).resolve()
    began = time.monotonic()
    going, notes = plan(root)
    going = leftovers(root) + going
    for path, why in going:
        print(f"  {nice(size(path)):>8}  {why:<18} {path}")
    for text in notes:
        print(f"LOOK  {text}")
    if not going:
        print("Nothing old to clear.")
    elif args.do:
        freed, stayed = clear(root, going)
        for text in stayed:
            print(f"Stayed: {text}")
        print(f"Space back: {nice(freed)}")
        worklog.note("clean-up", not stayed, time.monotonic() - began, root, detail=f"{nice(freed)} back")
    else:
        print(f"\n{nice(sum(size(p) for p, _ in going))} could go. Nothing was changed. Clear it with --do")


if __name__ == "__main__":
    main()
