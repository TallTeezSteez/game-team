#!/usr/bin/env python3
"""Clear old builds, test runs and logs in every work copy of this game on this PC. Shows the list only, unless you say --do.

    .team/run.cmd tidy.py         what would go, and what stays and why
    .team/run.cmd tidy.py --do    clear it

Sending a build does this by itself once "Clean up by itself" in .team/my-team.md says yes.

It only looks in the folders the settings page names under "Build folders" (normally Saved). There it knows folders named like
20260131-154500-abc1234 inside Builds, Releases or Friends, this game's zips of them in Delivery, and what's in Runs.
Always stays: the newest builds, the newest checked one (verified.txt), what the board still names, what is running, a build
whose keep.txt still counts, and a build with saved games in it. No answer about the board or the open programs? Then every
build stays. Saved games, autosaves and folders of other projects are never looked at.
"""
import argparse
import json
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
from cleanup import DAY, clean_env, git, is_link, newest, nice, size  # noqa: E402

NAME = re.compile(r"\d{8}-\d{6}-([0-9a-f]{7,40})(?:-dirty)?")
KINDS = ("Builds", "Releases", "Friends")
NEVER = {"savegames", "autosaves", "backup", "config"}  # the player's and the owner's own things, wherever they are
FRESH = 6 * 3600  # seconds. A younger build may still be in the making
NOTED = 14  # days a test run with a keep.txt stays


def common(path):
    """The Git folder all work copies of a game share, if this path is the top of one. Otherwise None."""
    told = git(path, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir").splitlines()
    return Path(told[1]).resolve() if len(told) == 2 and Path(told[0]).resolve() == Path(path).resolve() else None


def copies(root):
    """Every work copy of this game on this PC, the main one first. Git also lists places that hold something else by now."""
    found, ours = [], common(root)
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = Path(line[9:])
            if ours and path.is_dir() and not is_link(path) and common(path) == ours:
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
    """Where every open program of this user was started and from which folder, in small letters. None if the PC won't say."""
    if sys.platform.startswith("linux"):
        return running_linux()
    # lsof gives real places on a Mac. ps would only repeat what was typed, like ./Game
    ask = (["powershell", "-NoProfile", "-Command", "(Get-Process).Path"] if os.name == "nt"
           else ["lsof", "-a", "-w", "-u", str(os.getuid()), "-d", "txt,cwd", "-Fn"])
    try:
        told = subprocess.run(ask, capture_output=True, text=True, errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return told.stdout.lower().splitlines() if told.returncode == 0 and told.stdout.strip() else None


def running_linux():
    found = []
    try:
        programs = [p for p in Path("/proc").iterdir() if p.name.isdigit()]
    except OSError:
        return None
    for program in programs:
        try:
            if program.stat().st_uid != os.getuid():
                continue
            typed = (program / "cmdline").read_bytes().decode("utf-8", "replace").replace("\0", " ").strip()
            found.append(typed)
            for link in ("exe", "cwd"):
                found.append(os.readlink(program / link))
        except PermissionError:
            if not typed.startswith("/"):  # it hides its place, and what was typed doesn't tell either
                return None
        except OSError:  # it just closed
            continue
    return [line.lower() for line in found] or None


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
                          capture_output=True, env=clean_env()).returncode != 0


def spots(copy, names, bases=("Saved",)):
    """Folders with these names, only directly in the build folders the settings page names. Never through a link."""
    found = []
    for base in bases:
        for name in names:
            place = copy / base / name
            if place.is_dir() and not is_link(place) and place.resolve() == place:
                found.append(place)
    return found


def build_folders(text):
    """(["Saved", "Saved/Foundation"], [problems]) from the settings page."""
    good, problems = [], []
    for part in text.replace("\\", "/").split(","):
        steps = part.strip().strip("/").split("/")
        if steps[0] != "Saved" or any(s in ("", ".", "..") or ":" in s or s.lower() in NEVER for s in steps):
            problems.append(f"Build folders: '{part.strip()}' isn't a folder in Saved that may be cleared. Skipped")
        else:
            good.append("/".join(steps))
    return good, problems


def inside(path):
    """What makes a folder more than old output: "saved games" or "a Git project". Empty if neither."""
    for folder, names, files in os.walk(path):
        if ".git" in names or ".git" in files:
            return "a Git project"
        if Path(folder).name.lower() == "savegames" and (names or files):
            return "saved games"
    return ""


def busy_with(copy, active):
    return any(str(copy / "Saved").lower() in line for line in active)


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
    bases, wrong = build_folders(values["Build folders"])
    notes += wrong
    going, limit = [], time.time() - int(values["Test runs kept, days"]) * DAY
    for copy in copies(root):
        busy = busy_with(copy, active or ())
        if busy:
            notes.append(f"{copy.name}: something from here is running, so its builds and test runs stay")
        found = {}  # kind: {name: [paths]}
        games = [p.stem for p in copy.glob("*.uproject")]  # Game.uproject sends Game-<build>.zip
        for place in spots(copy, KINDS, bases):
            for stage in place.iterdir():
                if stage.is_dir() and not is_link(stage) and NAME.fullmatch(stage.name):
                    found.setdefault(place, {}).setdefault(stage.name, []).append(stage)
        for place in spots(copy, ("Delivery",), bases):
            for parcel in place.iterdir():
                name = next((n for n in (NAME.fullmatch(parcel.name[len(game) + 1:-4]) for game in games
                                         if parcel.name.startswith(game + "-") and parcel.suffix == ".zip") if n), None)
                if name and parcel.is_file() and not is_link(parcel):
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
                own = next(filter(None, map(inside, paths)), "")
                if own:
                    notes.append(f"{copy.name}, build {name}: stays, because it holds {own}")
                elif all(newest(p) < time.time() - FRESH for p in paths):
                    going += [(p, "old build") for p in paths]
        for place in spots(copy, ("Runs",), bases) if not busy and active is not None else ():
            for test in place.iterdir():
                last = time.time() - NOTED * DAY if (test / "keep.txt").exists() else limit
                if (test.is_dir() and not is_link(test) and test.name.lower() not in NEVER and not test.name.endswith(".going")
                        and newest(test) < min(last, limit) and inside(test) != "a Git project"):
                    going.append((test, "old test run"))
        if sure and not busy:
            going += [(p, "half cleared before") for p in halves(root) if p.is_relative_to(copy)]
        old = cleanup.removable(copy, int(values["Unreal logs kept, days"]))
        going += [(p, "old log") for p in old["logs"]] + [(p, "old crash report") for p in old["crashes"]]
        going += [(p, "Python leftovers") for p in old["pycache"]]
    return going, notes


def tracked(copy, path):
    """True when Git knows something in it, or won't say."""
    told = subprocess.run(["git", "-C", str(copy), "--literal-pathspecs", "ls-files", "-z", "--", str(path)],
                          capture_output=True, env=clean_env())
    return bool(told.returncode or told.stdout)


def notebook(root):
    """Where the clean-up writes which folders it renamed itself. In the Git folder, so nothing else can end up in it."""
    here = worklog.folder(root, make=True)
    return here / "half-cleared.json" if here and not is_link(here / "half-cleared.json") else None


def renamed(root):
    """{path: its number on the disk} of folders this script renamed to clear them."""
    book = notebook(root)
    try:
        told = json.loads(book.read_text(encoding="utf-8")) if book and book.is_file() else {}
    except (OSError, ValueError):
        return {}
    return told if isinstance(told, dict) else {}


def remember(root, path, number):
    """Write it down before the renaming, or take it off the list with number None. False if that didn't work."""
    book, told = notebook(root), renamed(root)
    if number is None:
        told.pop(str(path), None)
    else:
        told[str(path)] = number
    try:
        book.write_text(json.dumps(told), encoding="utf-8")
        return True
    except (AttributeError, OSError):
        return False


def mark(path):
    """The same folder keeps this when it's renamed. Another folder with the same name has a different one."""
    info = path.stat()
    return f"{info.st_dev}-{info.st_ino}"


def halves(root):
    """Folders an earlier clean-up renamed and couldn't finish. A name that ends in .going proves nothing by itself."""
    found = []
    for name, number in renamed(root).items():
        path = Path(name)
        if path.is_dir() and not is_link(path) and path.name.endswith(".going") and mark(path) == number:
            found.append(path)
    return found


def refused(root, path, why):
    """Why it may not go after all, asked again right before it goes. Empty if it may."""
    copy = next((c for c in sorted(copies(root), key=lambda p: -len(str(p))) if path.is_relative_to(c)), None)
    if (copy is None or path.resolve() != path or is_link(path) or tracked(copy, path)
            or NEVER & {part.lower() for part in path.relative_to(copy).parts}):
        return "not ours to remove"
    if path.is_dir() and why in ("old build", "old test run", "half cleared before"):
        active = running()
        if active is None or busy_with(copy, active):
            return "something from there may be running"
    return ""


def clear(root, going):
    """Removes them. Returns (bytes, [what stayed after all])."""
    freed, stayed = 0, []
    for path, why in going:
        problem = refused(root, path, why)
        if problem:
            stayed.append(f"{path}: {problem}")
            continue
        number = size(path)
        try:
            if path.is_dir():
                last = path
                if why != "half cleared before":
                    # Windows won't rename a folder with something open in it, so a running build never loses half its files.
                    last = path.with_name(path.name + ".going")
                    if last.exists() or not remember(root, last, mark(path)):
                        stayed.append(f"{path}: couldn't write down that it's being cleared")
                        continue
                    path.rename(last)
                shutil.rmtree(last)
                remember(root, last, None)
            else:
                path.unlink()
            freed += number
        except OSError as wrong:
            stayed.append(f"{path}: {wrong.strerror}")
    return freed, stayed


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
        freed, stayed = clear(root, [item for item in going if item[0] != parcel])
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
