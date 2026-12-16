#!/usr/bin/env python3
"""Catch cheap mistakes before any model spends usage checking a branch. Changes nothing.

    python .team/precheck.py                         check this branch against the main version
    python .team/precheck.py --allow Source docs     also check it stayed inside these folders

FAIL has to be fixed. LOOK needs a person or the Lead to decide. Exit code 1 means at least one FAIL.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from cleanup import git, main_branch, nice  # noqa: E402

BIG = 5_000_000
UNREAL = (".uasset", ".umap")
TEXT = {".md", ".txt", ".py", ".cpp", ".h", ".cs", ".ini", ".json", ".toml", ".yml", ".yaml", ".uproject", ".uplugin", ".cmd", ".ps1"}
LEFTOVER = re.compile(r"(^|/)TMP_|(^|[/_.-])wip\d*([/_.-]|$)|final_?v\d|\.blend[12]$|\.orig$| - Copy|(^|/)__pycache__/", re.I)
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}|\bsk-[A-Za-z0-9_-]{32,}|\bAKIA[0-9A-Z]{16}\b")


def names(root, *args):
    return [n for n in git(root, *args, "-z").split("\0") if n]


def check(root, base, allow=()):
    """Returns (problems, changed files). A problem is (FAIL or LOOK, text)."""
    found = []
    branch = git(root, "branch", "--show-current").strip()
    if not base:
        return [("FAIL", "Can't find the main version to compare with. Run: git fetch origin")], []
    if not git(root, "merge-base", base, "HEAD").strip():
        return [("FAIL", f"This branch and {base} share no history here. Fetch more history first.")], []
    if branch in ("main", "master"):
        found.append(("FAIL", "You're on the main version. Work on a branch."))
    loose = git(root, "status", "--porcelain").splitlines()
    if loose:
        found.append(("FAIL", f"{len(loose)} changed or new files aren't saved to the branch, like {loose[0][3:]}"))
    behind = git(root, "rev-list", "--count", f"HEAD..{base}").strip()
    if behind not in ("", "0"):
        found.append(("LOOK", f"The main version has {behind} newer commits. Bring them in if they touch the same things."))

    changed = names(root, "diff", "--name-only", f"{base}...HEAD")
    alive = [n for n in changed if (root / n).is_file()]
    if not changed:
        found.append(("FAIL", "Nothing has changed on this branch."))
    if allow:
        spots = [a.replace("\\", "/").strip("/") for a in allow]
        outside = [n for n in changed if not any(n == s or n.startswith(s + "/") for s in spots)]
        if outside:
            found.append(("FAIL", f"{len(outside)} files are outside this job's folders: {', '.join(outside[:5])}"))
    leftover = [n for n in alive if LEFTOVER.search(n)]
    if leftover:
        found.append(("FAIL", f"Leftover files: {', '.join(leftover[:5])}"))
    for name in alive:
        path = root / name
        if path.stat().st_size > BIG and "filter: lfs" not in git(root, "check-attr", "filter", "--", name):
            found.append(("FAIL", f"{name} is {nice(path.stat().st_size)} and isn't in big-file storage (Git LFS)"))
        if path.suffix.lower() in TEXT and path.stat().st_size < BIG:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"^<{7} ", text, re.M) and re.search(r"^>{7} ", text, re.M):
                found.append(("FAIL", f"{name} still has merge conflict marks"))
            if SECRET.search(text):
                found.append(("FAIL", f"{name} looks like it holds a key or password. Don't push it."))

    # Two branches can't both change the same Unreal file: one side's work would be lost.
    mine = {n for n in changed if n.endswith(UNREAL)}
    if mine:
        refs = git(root, "for-each-ref", "--format=%(refname:short)", f"--no-merged={base}", "refs/remotes").split()
        for other in refs:
            if other in (base, f"origin/{branch}") or other.endswith("/HEAD"):
                continue
            both = mine & set(names(root, "diff", "--name-only", f"{base}...{other}"))
            if both:
                found.append(("LOOK", f"{other} also changes {len(both)} of the same Unreal files, like {sorted(both)[0]}"))
    return found, changed


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Catch cheap mistakes before anyone reviews a branch.")
    parser.add_argument("--allow", nargs="+", default=[], metavar="FOLDER", help="folders or files this job may change")
    parser.add_argument("--base", help="what to compare with (default: the main version)")
    args = parser.parse_args()
    top = git(Path.cwd(), "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("This isn't inside a Git project.")
    root = Path(top).resolve()
    found, changed = check(root, args.base or main_branch(root), args.allow)
    for kind, text in sorted(found):
        print(f"{kind}  {text}")
    failed = any(kind == "FAIL" for kind, _ in found)
    commit = git(root, "rev-parse", "--short", "HEAD").strip()
    print(f"{'FAIL' if failed else 'PASS'}  commit {commit}, {len(changed)} files changed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
