#!/usr/bin/env python3
"""Find junk in an Unreal game folder. Looks only, unless you name a group to remove.

    .team/run.cmd cleanup.py                       list what's there
    .team/run.cmd cleanup.py --remove logs crashes remove those groups

Only the groups in REMOVABLE can be removed here, and never a file Git is tracking.
"""
import argparse
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from collections import defaultdict, namedtuple
from pathlib import Path

DAY = 86400
PILE = 300_000_000  # a folder in Saved is worth naming from here
SKIP = {".git", "Intermediate", "DerivedDataCache", "Binaries", "Saved", "Backups", "node_modules"}
REMOVABLE = {
    "logs": "Unreal log files older than 7 days",
    "crashes": "Crash reports older than 14 days, without saved games in them",
    "pycache": "Python leftovers (made again by themselves)",
    "build-cache": "Unreal's build files and cache. Made again, but the next open or build is slow. Only if space is short",
}


def clean_env():
    """Without what a Git hook sets, or Git would answer about the hook's project instead of the folder we ask about."""
    return {name: value for name, value in os.environ.items()
            if name not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_PREFIX")}


# mark: this very file or folder. newest: when anything in it last changed. holds: why it may be more than old output
# print: every name, date and size in it, and what its notes say
Look = namedtuple("Look", "mark newest bytes holds print")
NOTES = ("keep.txt", "verified.txt")


def git(root, *args):
    run = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", env=clean_env())
    return run.stdout if run.returncode == 0 else ""


def is_link(path):
    if os.name == "nt" and path.exists():
        return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return path.is_symlink()


def size(path):
    if is_link(path):
        return 0
    if path.is_file():
        return path.stat().st_size
    total = 0
    for folder, names, files in os.walk(path):
        names[:] = [n for n in names if not is_link(Path(folder, n))]
        for name in files:
            try:
                total += os.lstat(Path(folder, name)).st_size
            except OSError:
                pass
    return total


def nice(number):
    for unit in ("B", "KB", "MB"):
        if number < 1024:
            return f"{number:.0f} {unit}"
        number /= 1024
    return f"{number:.1f} GB"


def look(path):
    """What it is right now. Two looks are equal only if nothing in it was added, changed or replaced in between."""
    mark, last, total, holds, seen = "", 0, 0, "", []
    top = Path(path)
    todo = [Path(path)]
    try:
        while todo:
            here = todo.pop()
            info = here.lstat()
            mark = mark or f"{stat.S_IFMT(info.st_mode)}-{info.st_dev}-{info.st_ino}"
            last, total = max(last, info.st_mtime), total + info.st_size
            seen.append(repr((here.relative_to(top).as_posix(), info.st_mode, info.st_ino, info.st_mtime_ns, info.st_size,
                              here.read_bytes() if here.name.lower() in NOTES and here.is_file() else "")))
            if here.is_dir() and not is_link(here):
                inside = list(here.iterdir())
                if inside and here.name.lower() in ("savegames", "autosaves"):
                    holds = holds or "saved games"
                todo += inside
            if here.name.lower() == ".git":
                holds = "a Git project"
    except OSError:
        last, holds = time.time(), "something that can't be read"
    return Look(mark, last, total, holds, hashlib.sha256("\n".join(sorted(seen)).encode("utf-8", "replace")).hexdigest())


def older(folder, days, now=None):
    if not folder.is_dir() or is_link(folder) or is_link(folder.parent):
        return []
    limit = (now or time.time()) - days * DAY
    return [p for p in folder.iterdir() if not is_link(p) and look(p).newest < limit]


def walk(root):
    """Files in the project, without build folders or links."""
    for folder, names, files in os.walk(root):
        names[:] = [n for n in names if n not in SKIP and not is_link(Path(folder, n))]
        for name in files:
            yield Path(folder, name)


def removable(root, days=7, now=None, saves=False):
    """What may go, in groups. Crash reports with saved games in them only if saves says so."""
    caches = [root / "Intermediate", root / "DerivedDataCache"]
    if (root / "Plugins").is_dir():
        caches += [p for p in (root / "Plugins").rglob("Intermediate") if p.is_dir()]
    return {
        "logs": [p for p in older(root / "Saved" / "Logs", days, now) if p.is_file() and p.suffix == ".log"],
        "crashes": [p for p in older(root / "Saved" / "Crashes", max(14, days), now)
                    if p.is_dir() and (saves or not look(p).holds)],
        "pycache": sorted({p.parent for p in walk(root) if p.parent.name == "__pycache__"}),
        "build-cache": [p for p in caches if p.is_dir() and not is_link(p)],
    }


def real_size(path):
    """Size of a tracked file, also when only its Git LFS pointer is here."""
    try:
        number = path.stat().st_size
        if number < 400:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if text.startswith("version https://git-lfs"):
                return int(text.split("size ")[1].split()[0])
        return number
    except (OSError, IndexError, ValueError):
        return 0


def duplicates(root):
    same = defaultdict(list)
    for line in git(root, "ls-files", "-s", "-z").split("\0"):
        if "\t" in line:
            info, name = line.split("\t", 1)
            same[info.split()[1]].append(name)
    found = []
    for names in same.values():
        if len(names) > 1:
            each = real_size(root / names[0])
            if each > 50_000:
                found.append((each * (len(names) - 1), names))
    return sorted(found, reverse=True)


def main_branch(root):
    head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip()
    return head or next((b for b in ("origin/main", "origin/master", "main", "master")
                         if git(root, "rev-parse", "--verify", "--quiet", b)), "")


def github_big_files(root):
    """Bytes this game holds in GitHub's big-file storage: every version on every branch this PC knows."""
    units = {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9}
    found = re.findall(r"^([0-9a-f]{64}) .* \(([\d.]+) ([KMG]?B)\)$", git(root, "lfs", "ls-files", "--all", "--long", "--size"), re.M)
    return sum(float(number) * units[unit] for number, unit in {name: (n, u) for name, n, u in found}.values())


def work_copies(root):
    main, found = main_branch(root), []
    for number, part in enumerate(git(root, "worktree", "list", "--porcelain").strip().split("\n\n")):
        info = dict(line.split(" ", 1) for line in part.splitlines() if " " in line)
        path = Path(info.get("worktree", ""))
        if number == 0 or path.resolve() == root or not path.is_dir():
            continue
        dirty = bool(git(path, "status", "--porcelain").strip())
        merged = bool(main) and subprocess.run(
            ["git", "-C", str(root), "merge-base", "--is-ancestor", info.get("HEAD", ""), main],
            capture_output=True).returncode == 0
        state = "has unsaved work, keep" if dirty else "already in the main version" if merged else \
            "not in the main version, look first"
        found.append((size(path), f"{path}  ({info.get('branch', 'no branch').replace('refs/heads/', '')}: {state})"))
    return sorted(found, reverse=True)


def saved_piles(root):
    """Big folders in Saved, where builds and test pictures pile up unseen. Two levels deep, so it says which one."""
    found = []
    for top in (p for p in (root / "Saved").glob("*") if p.is_dir() and not is_link(p)):
        if top.name in ("Logs", "Crashes", "Autosaves", "SaveGames"):
            continue
        inside = [(size(p), p) for p in top.iterdir() if p.is_dir() and not is_link(p)]
        big = [(n, p) for n, p in inside if n > PILE]
        rest = size(top) - sum(n for n, _ in big)
        found += big + ([(rest, top)] if rest > PILE else [])
    return [(n, f"{p.relative_to(root).as_posix()}: builds or test output, last changed "
             f"{time.strftime('%Y-%m-%d', time.localtime(p.stat().st_mtime))}") for n, p in found]


def shared_caches():
    """What Unreal keeps for all games together, outside every game folder. Windows only: that's where it piles up."""
    local, roaming = os.environ.get("LOCALAPPDATA"), os.environ.get("APPDATA")
    spots = [(local, "UnrealEngine/Common/DerivedDataCache", "Unreal's cache for all games. Made again, but slowly"),
             (local, "UnrealEngine/Common/Zen/Data", "Unreal's newer cache for all games. Made again, but slowly"),
             (roaming, "Unreal Engine/AutomationTool/Logs", "Logs of every packaging run")]
    return [(size(Path(base, rel)), f"{Path(base, rel)}: {text}") for base, rel, text in spots if base and Path(base, rel).is_dir()]


def report(root):
    print(f"Looking in {root}. Nothing is changed.\n\nSAFE TO REMOVE (by name, with --remove)")
    for name, paths in removable(root).items():
        print(f"  {name:<12} {nice(sum(map(size, paths))):>8}  {REMOVABLE[name]}")

    print("\nLOOK FIRST (not removed by this script)")
    files = list(walk(root))
    look = [(size(root / "Saved" / "Autosaves"), "Saved/Autosaves: Unreal's own safety copies"),
            (size(root / "Backups"), "Backups: old full copies of the project"),
            (sum(p.stat().st_size for p in files if p.suffix in (".blend1", ".blend2")), "Blender's older saves (.blend1)"),
            (sum(p.stat().st_size for p in files if p.name.startswith("TMP_")), "Temporary test files (TMP_...)")]
    shown = [item for item in look + saved_piles(root) + shared_caches() if item[0]]
    for number, text in sorted(shown, reverse=True):
        print(f"  {nice(number):>8}  {text}")
    copies = work_copies(root)
    for number, text in copies:
        print(f"  {nice(number):>8}  Work copy: {text}")
    doubles = duplicates(root)
    for number, names in doubles[:15]:
        print(f"  {nice(number):>8}  Same file {len(names)} times: {' = '.join(names)}")
    if not (shown or copies or doubles):
        print("  Nothing.")

    untracked = [root / n for n in git(root, "ls-files", "-o", "--exclude-standard", "-z").split("\0") if n]
    big = sorted(((real_size(p), p) for p in untracked if real_size(p) > 5_000_000), reverse=True)
    if big:
        print("\nBIG FILES NOT SAVED TO GITHUB (could be work in progress)")
        for number, path in big[:15]:
            print(f"  {nice(number):>8}  {path.relative_to(root)}")

    tracked = [n for n in git(root, "ls-files", "-z").split("\0") if n]
    print("\nOld builds, test runs and logs in all work copies together: run tidy.py")
    print("\nSIZE CHECK")
    print(f"  {nice(sum(real_size(root / n) for n in tracked)):>8}  the project itself ({len(tracked)} files)")
    common = git(root, "rev-parse", "--git-common-dir").strip()
    if common:
        lfs = size((root / common) / "lfs")
        print(f"  {nice(lfs):>8}  older big-file versions kept on this PC ('git lfs prune' clears ones already on GitHub)")
    print(f"  {nice(github_big_files(root)):>8}  big files on GitHub, every version. A free account holds 10 GB for all games together")
    print(f"  {nice(shutil.disk_usage(root).free):>8}  free on this drive")


def unreal_open():
    """True, False, or None if it couldn't be checked."""
    command = ["tasklist"] if os.name == "nt" else ["ps", "-A", "-o", "comm"]
    try:
        run = subprocess.run(command, capture_output=True, text=True, errors="replace")
    except OSError:
        return None
    return "unrealeditor" in run.stdout.lower() if run.returncode == 0 else None


def remove(root, names):
    state = unreal_open()
    if state is not False:
        sys.exit("Unreal is open. Close it and run this again." if state else
                 "Couldn't check whether Unreal is open, so nothing was removed.")
    groups, total = removable(root), 0
    for name in dict.fromkeys(names):
        for path in groups[name]:
            if path.resolve() != path or not path.is_relative_to(root) or is_link(path):
                print(f"Skipped, it's outside the project: {path}")
                continue
            tracked = subprocess.run(["git", "-C", str(root), "--literal-pathspecs", "ls-files", "-z",
                                      "--", str(path.relative_to(root))], capture_output=True)
            if tracked.returncode:
                sys.exit("Git couldn't verify the remaining files. Stopped clean-up.")
            if tracked.stdout:
                print(f"Skipped, Git is tracking it: {path.relative_to(root)}")
                continue
            seen = look(path)
            if seen.holds and name != "build-cache":
                print(f"Skipped, it holds {seen.holds}: {path.relative_to(root)}")
                continue
            number = seen.bytes
            try:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
                total += number
            except OSError as error:
                print(f"Couldn't fully remove {path.relative_to(root)}: {error.strerror}")
        print(f"Finished: {name}")
    print(f"Space back: {nice(total)}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Find junk in the game folder.")
    parser.add_argument("--remove", nargs="+", choices=list(REMOVABLE), metavar="GROUP",
                        help="remove these groups: " + ", ".join(REMOVABLE))
    args = parser.parse_args()
    top = git(Path(__file__).resolve().parent, "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("This isn't inside a Git project.")
    root = Path(top).resolve()
    if args.remove and not list(root.glob("*.uproject")):
        sys.exit("No Unreal project here, so nothing was removed.")
    remove(root, args.remove) if args.remove else report(root)


if __name__ == "__main__":
    main()
