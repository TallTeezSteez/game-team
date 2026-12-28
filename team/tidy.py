#!/usr/bin/env python3
"""Clear old builds, test runs and logs in every work copy of this game on this PC. Shows the list only, unless you give it the list's code.

    .team/run.cmd tidy.py         what would go, and what stays and why
    .team/run.cmd tidy.py --do 6951a2c0-1f3e5a7b9c   clear exactly the list that showed this code

Sending a build does this by itself once "Clean up by itself" in .team/my-team.md says yes.

It only looks in the folders the settings page names under "Build folders" (normally Saved). There it knows folders named like
20260131-154500-abc1234 inside Builds, Releases or Friends, this game's zips of them in Delivery, and what's in Runs.
Always stays: the newest builds, the newest checked one (verified.txt), what the board still names, what is running, a build
whose keep.txt still counts, and anything with saved games in it unless the settings page says "clear". No answer about the board or the open programs? Then every
build stays. Saved games, autosaves and folders of other projects are never looked at.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from collections import namedtuple
from pathlib import Path

sys.dont_write_bytecode = True
import cleanup  # noqa: E402
import my_team  # noqa: E402
import worklog  # noqa: E402
from cleanup import DAY, clean_env, git, is_link, look, nice  # noqa: E402

NAME = re.compile(r"\d{8}-\d{6}-([0-9a-f]{7,40})(?:-dirty)?")
KINDS = ("Builds", "Releases", "Friends")
NEVER = {"savegames", "autosaves", "backup", "config"}  # the player's and the owner's own things, wherever they are
FRESH = 6 * 3600  # seconds. A younger build may still be in the making
NOTED = 14  # days a test run with a keep.txt stays
Item = namedtuple("Item", "path why seen")  # seen: how it looked when it was listed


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
    """Where every open program of this user was started and from which folder. None if the PC won't say or isn't clear."""
    if sys.platform.startswith("linux"):
        return running_linux()
    if os.name == "nt":  # as plain letters, or a path with other letters than English would arrive broken
        ask = ["powershell", "-NoProfile", "-Command",
               "[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(((Get-Process).Path -join [char]10)))"]
    else:  # lsof gives real places on a Mac. ps would only repeat what was typed, like ./Game
        ask = ["lsof", "-a", "-w", "-u", str(os.getuid()), "-d", "txt,cwd", "-Fn"]
    try:
        told = subprocess.run(ask, capture_output=True, timeout=60, env={**os.environ, "LC_ALL": "en_US.UTF-8"})
        text = (base64.b64decode(told.stdout.strip(), validate=True) if os.name == "nt" else told.stdout).decode("utf-8")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    if told.returncode or not text.strip() or (os.name != "nt" and "\\x" in text):  # lsof writes letters it can't show as \x..
        return None
    return text.splitlines()


def running_linux(proc=Path("/proc")):
    found = []
    try:
        programs = [p for p in proc.iterdir() if p.name.isdigit()]
    except OSError:
        return None
    for program in programs:
        try:
            if program.stat().st_uid != os.getuid():
                continue
            typed = (program / "cmdline").read_bytes().decode("utf-8").split("\0")
            try:
                places = [os.readlink(program / "exe"), os.readlink(program / "cwd")]
            except PermissionError:  # a password keeper hides its place. A full path to a real program is good enough
                if not (typed[0].startswith("/") and Path(typed[0]).is_file()):
                    return None
                places = []
            found += [*typed, *places]
        except (FileNotFoundError, ProcessLookupError):  # it just closed
            continue
        except (OSError, ValueError):
            return None
    return found or None


def note(folder, name):
    """The note with this name in the folder, also when somebody wrote Keep.txt or KEEP.TXT. None if there isn't one."""
    return next((p for p in sorted(folder.iterdir()) if p.name.lower() == name), None) if folder.is_dir() else None


def held(root, stage, commit):
    """Does its keep.txt still count? Until the build's change is in play, or in main if the note starts with "batch"."""
    keep = note(stage, "keep.txt")
    if keep is None:
        return False
    first = (keep.read_text(encoding="utf-8-sig", errors="replace").split() or [""])[0].lower().strip(":,.")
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


def same_letters(text):
    """Big or small, and é as one letter or as e with an accent: the same place."""
    return unicodedata.normalize("NFC", str(text)).lower()


def busy_with(copy, active):
    saved = same_letters(copy / "Saved")
    return any(saved in same_letters(line) for line in active)


def age(name, now):
    try:
        return now - time.mktime(time.strptime(name[:15], "%Y%m%d-%H%M%S"))
    except (ValueError, OverflowError):
        return 0


def plan(root, sending="", now=None):
    """[Item], [notes]. Removes nothing. It does ask GitHub what is merged. now: count ages from this moment."""
    now = now or time.time()
    values, notes = my_team.read(root)
    git(root, "fetch", "-q", "origin")
    named, active = on_board(root), running()
    sure = named is not None and active is not None
    if not sure:
        notes.append("Couldn't read the board or the open programs, so every build stays this time")
    bases, wrong = build_folders(values["Build folders"])
    notes += wrong
    going, limit = [], now - int(values["Test runs kept, days"]) * DAY
    saves_too = values["Saves in old builds"] == "clear"

    def add(why, paths, before=None):
        """All of them or none: a build goes together with its zip."""
        seen = [look(p) for p in paths]
        if before and any(s.newest >= before for s in seen):
            return
        own = {s.holds for s in seen} - {""} - ({"saved games"} if saves_too else set())
        if own:
            notes.append(f"{paths[0]}: stays, because it holds {' and '.join(sorted(own))}")
        else:
            going.extend(Item(p, why, s) for p, s in zip(paths, seen))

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
            stay |= set(sorted(n for n, paths in builds.items() if any(note(p, "verified.txt") for p in paths))[-1:])
            for name, paths in sorted(builds.items()):
                commit = NAME.fullmatch(name)[1]
                if (name in stay or age(name, now) < FRESH or any(commit.startswith(c) or c.startswith(commit) for c in named)
                        or any(held(root, p, commit) for p in paths)):
                    continue
                add("old build", paths, now - FRESH)
        for place in spots(copy, ("Runs",), bases) if not busy and active is not None else ():
            for test in place.iterdir():
                last = now - NOTED * DAY if note(test, "keep.txt") else limit
                if (test.is_dir() and not is_link(test) and test.name.lower() not in NEVER and not test.name.endswith(".going")):
                    add("old test run", [test], min(last, limit))
        if sure and not busy:
            for path in halves(root):
                if path.is_relative_to(copy):
                    add("half cleared before", [path])
        old = cleanup.removable(copy, int(values["Unreal logs kept, days"]), now, saves=True)
        for group, why in (("logs", "old log"), ("crashes", "old crash report"), ("pycache", "Python leftovers")):
            for path in old[group]:
                add(why, [path])
    return going, notes


def tracked(copy, path):
    """True when Git knows something in it, or won't say."""
    told = subprocess.run(["git", "-C", str(copy), "--literal-pathspecs", "ls-files", "-z", "--", str(path)],
                          capture_output=True, env=clean_env())
    return bool(told.returncode or told.stdout)


def notebook(root, make=False):
    """Where the clean-up writes which folders it renamed itself. In the Git folder, so nothing else can end up in it."""
    here = worklog.folder(root, make)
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
    book, told = notebook(root, make=True), renamed(root)
    if number is None:
        told.pop(str(path), None)
    else:
        told[str(path)] = number
    try:
        book.write_text(json.dumps(told), encoding="utf-8")
        return True
    except (AttributeError, OSError):
        return False


def halves(root):
    """Folders an earlier clean-up renamed and couldn't finish. A name that ends in .going proves nothing by itself."""
    found = []
    for name, number in renamed(root).items():
        path = Path(name)
        if path.is_dir() and not is_link(path) and path.name.endswith(".going") and look(path).mark == number:
            found.append(path)
    return found


def refused(root, path, why, seen):
    """Why it may not go after all, asked again right before it goes. Empty if it may."""
    copy = next((c for c in sorted(copies(root), key=lambda p: -len(str(p))) if path.is_relative_to(c)), None)
    if (copy is None or path.resolve() != path or is_link(path) or tracked(copy, path)
            or NEVER & {part.lower() for part in path.relative_to(copy).parts}):
        return "not ours to remove"
    if path.is_dir() and why in ("old build", "old test run", "half cleared before"):
        active = running()
        if active is None or busy_with(copy, active):
            return "something from there may be running"
    if look(path) != seen or (why == "half cleared before" and renamed(root).get(str(path)) != seen.mark):
        return "it changed since the list was made"
    return ""


def clear(root, going):
    """Removes them. Returns (bytes, [what stayed after all])."""
    freed, stayed, kept = 0, [], set()
    for path, why, seen in going:
        build = NAME.search(path.name) if why == "old build" else None
        problem = "its build stays" if build and build[0] in kept else refused(root, path, why, seen)
        if problem:
            kept |= {build[0]} if build else set()
            stayed.append(f"{path}: {problem}")
            continue
        try:
            if path.is_dir():
                last = path
                if why != "half cleared before":
                    # Windows won't rename a folder with something open in it, so a running build never loses half its files.
                    last = path.with_name(path.name + ".going")
                    if last.exists() or not remember(root, last, seen.mark):
                        stayed.append(f"{path}: couldn't write down that it's being cleared")
                        continue
                    try:
                        path.rename(last)
                    except OSError:
                        remember(root, last, None)
                        kept |= {build[0]} if build else set()
                        raise
                    if look(last) != seen:  # something slipped in during the last moment
                        last.rename(path)
                        remember(root, last, None)
                        kept |= {build[0]} if build else set()
                        stayed.append(f"{path}: it changed since the list was made")
                        continue
                shutil.rmtree(last)
                remember(root, last, None)
            else:
                path.unlink()
            freed += seen.bytes
        except OSError as wrong:
            stayed.append(f"{path}: {wrong.strerror}")
    return freed, stayed


def code(going, now):
    """Stands for exactly this list: when it was made, and what every item looked like."""
    lines = sorted(repr((str(item.path), item.why, item.seen.mark, item.seen.print)) for item in going)
    return f"{int(now):x}-{hashlib.sha256(chr(10).join(lines).encode('utf-8', 'replace')).hexdigest()[:10]}"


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
        freed, stayed = clear(root, [item for item in going if item.path != parcel])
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
    parser.add_argument("--do", metavar="CODE", help="clear the list that showed this code. Anything else gives a new list")
    args = parser.parse_args()
    top = git(Path(__file__).resolve().parent, "rev-parse", "--show-toplevel").strip() or sys.exit("This isn't inside a Git project.")
    root = Path(top).resolve()
    began, now = time.monotonic(), int(time.time())
    if args.do:
        made = re.fullmatch(r"([0-9a-f]{8})-[0-9a-f]{10}", args.do)
        if not made or not 0 <= now - int(made[1], 16) <= DAY:
            sys.exit("Nothing was removed. A code comes from a list that is less than a day old. Run tidy.py for a new one.")
        now = int(made[1], 16)  # so nothing that got old in the meantime comes along
    going, notes = plan(root, now=now)
    same = args.do == code(going, now)
    if args.do and not same:
        now = int(time.time())
        going, notes = plan(root, now=now)
    for path, why, seen in going:
        print(f"  {nice(seen.bytes):>8}  {why:<18} {path}")
    for text in notes:
        print(f"LOOK  {text}")
    if not going:
        print("Nothing old to clear.")
    elif same:
        freed, stayed = clear(root, going)
        for text in stayed:
            print(f"Stayed: {text}")
        print(f"Space back: {nice(freed)}")
        worklog.note("clean-up", not stayed, time.monotonic() - began, root, detail=f"{nice(freed)} back")
    else:
        print(f"\n{nice(sum(item.seen.bytes for item in going))} could go. Nothing was removed."
              + (" Something changed since the list with your code, so this is a new one." if args.do else "")
              + f"\nThe owner says yes to this list? Then: tidy.py --do {code(going, now)}")


if __name__ == "__main__":
    main()
