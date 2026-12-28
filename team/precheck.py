#!/usr/bin/env python3
"""Catch cheap mistakes before any model spends usage checking a branch. Changes nothing.

    .team/run.cmd precheck.py                         check this branch against the main version
    .team/run.cmd precheck.py --allow Source docs     also check it stayed inside these folders
    .team/run.cmd precheck.py --pr 108                before merging: was it checked by someone else, and is it on the board?

FAIL has to be fixed. LOOK needs a person or the Lead to decide. Exit code 1 means at least one FAIL.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from cleanup import git, main_branch, nice, real_size  # noqa: E402
import worklog  # noqa: E402

BIG = 5_000_000
UNREAL = (".uasset", ".umap")
PROOF = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".mp4", ".mov", ".webm", ".avi"}  # fine in the game and its art sources
ART = ("Content/", "ArtSource/", "Source/", "Plugins/")
TEXT = {".md", ".txt", ".py", ".cpp", ".h", ".cs", ".ini", ".json", ".toml", ".yml", ".yaml",
        ".uproject", ".uplugin", ".cmd", ".ps1", ".cjs", ".js", ".ts", ".sh"}
LEFTOVER = re.compile(r"(^|/)TMP_|(^|[/_.-])wip\d*([/_.-]|$)|final_?v\d|\.blend[12]$|\.orig$| - Copy|(^|/)__pycache__/", re.I)
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}|\bsk-[A-Za-z0-9_-]{32,}|\bAKIA[0-9A-Z]{16}\b")


# The line the Lead writes in the pull request once the work is checked.
LINE = re.compile(r"^\W*CHECK:\s*(small|medium|large)\s*\|\s*built by\s+([^|\n]+?)\s*\|\s*checked by\s+([^|\n]+?)\s*\|"
                  r"\s*(PASS|SEND BACK)\s*\|\s*`?([0-9a-f]{7,40})", re.I | re.M)
EXAMPLE = "CHECK: medium | built by Claude Sonnet, thread A | checked by Codex Sol, thread B | PASS | abc1234"


def names(root, *args):
    return [n for n in git(root, *args, "--no-renames", "-z").split("\0") if n]


def check(root, base, allow=()):
    """Returns (problems, changed files). A problem is (FAIL or LOOK, text)."""
    found = []
    branch = git(root, "branch", "--show-current").strip()
    if not base:
        return [("FAIL", "Can't find the main version to compare with. Run: git fetch origin")], []
    if not git(root, "merge-base", base, "HEAD").strip():
        return [("FAIL", f"This branch and {base} share no history here. Fetch more history first.")], []
    if not branch:
        found.append(("FAIL", "Check out the job branch first"))
    if branch in ("main", "master"):
        found.append(("FAIL", "You're on the main version. Work on a branch."))
    status = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    if status.returncode:
        return [("FAIL", "Git couldn't verify the working tree")], []
    loose = status.stdout.splitlines()
    if loose:
        found.append(("FAIL", f"{len(loose)} changed or new files aren't saved to the branch, like {loose[0][3:]}"))
    behind = git(root, "rev-list", "--count", f"HEAD..{base}").strip()
    if behind not in ("", "0"):
        found.append(("LOOK", f"The main version has {behind} newer commits. Bring them in if they touch the same things."))

    changed = names(root, "diff", "--name-only", f"{base}...HEAD")
    alive = [n for n in changed if (root / n).is_file() and (root / n).resolve() == root / n]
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
        if path.stat().st_size > BIG:
            stored = git(root, "cat-file", "-s", f"HEAD:{name}").strip()
            if not stored.isdigit() or int(stored) > BIG or "filter: lfs" not in git(root, "check-attr", "filter", "--", name):
                found.append(("FAIL", f"{name} is {nice(path.stat().st_size)} and isn't in big-file storage (Git LFS)"))
        if path.suffix.lower() in TEXT and path.stat().st_size < BIG:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"^<{7} ", text, re.M) and re.search(r"^>{7} ", text, re.M):
                found.append(("FAIL", f"{name} still has merge conflict marks"))
            if SECRET.search(text):
                found.append(("FAIL", f"{name} looks like it holds a key or password. Don't push it."))

    proof = [(real_size(root / n), n) for n in alive if Path(n).suffix.lower() in PROOF and not n.startswith(ART)]
    if sum(number for number, _ in proof) > BIG:
        found.append(("FAIL", f"{nice(sum(number for number, _ in proof))} of proof pictures and films, like {max(proof)[1]}. Keep them in "
                              "Saved/ and show them in the thread. GitHub's big-file storage is small"))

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


def signed_off(text, head):
    """Problems with the check line in a pull request's text."""
    lines = [line.strip() for line in text.splitlines() if re.match(r"^(?:[-*] )?CHECK:", line.strip(), re.I)]
    if not lines:
        return [("FAIL", f"No check line in the pull request. It looks like this:\n      {EXAMPLE}")]
    match = LINE.fullmatch(lines[-1].rstrip("`"))
    if not match:
        return [("FAIL", "The last CHECK line is incomplete or malformed")]
    size, builder, checker, result, commit = match.groups()

    def identity(name):
        return " ".join(name.casefold().split())

    people = [identity(builder), identity(checker)]
    if size.lower() == "large":
        pair = re.fullmatch(r"tester\s+(.+?)\s+and\s+reviewer\s+(.+)", checker, re.I)
        if not pair:
            return [("FAIL", "A large job needs 'checked by tester <name> and reviewer <name>'")]
        people = [identity(builder), *(identity(name) for name in pair.groups())]
    found = []
    if result.upper() != "PASS":
        found.append(("FAIL", "The last check said SEND BACK"))
    if not all(people) or (size.lower() != "small" and len(set(people)) != len(people)):
        found.append(("FAIL", "Give each participant a distinct name and thread"))
    if not head.startswith(commit.lower()):
        found.append(("FAIL", f"Checked at {commit}. Review changes through {head[:7]} and renew the sign-off"))
    return found


def pull_request(root, number):
    """The pull request's text with its comments, and its newest commit."""
    def ask(path):
        run = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/{path}"], cwd=root, capture_output=True,
                             text=True, encoding="utf-8", errors="replace")
        if run.returncode:
            sys.exit(f"Couldn't read pull request {number}: {run.stderr.strip()[:200]}")
        return json.loads(run.stdout)

    pull = ask(f"pulls/{number}")
    bodies = []

    def collect(records):
        for record in records:
            if record.get("author_association") in {"OWNER", "MEMBER", "COLLABORATOR"}:
                bodies.append(record["body"] or "")

    collect([pull])
    page = 1
    while True:
        comments = ask(f"issues/{number}/comments?per_page=100&page={page}")
        collect(comments)
        if len(comments) < 100:
            break
        page += 1
    return "\n".join(bodies), pull["head"]["sha"], pull["head"].get("ref", "")


def on_board(root, branch, gate=False):
    """Is this branch under Doing now on the game's board? Before a merge (gate), it has to be."""
    import board  # it needs this file first
    try:
        page = board.find(root)
        if page and branch not in [board.branch_of(row) for _, row in board.table(page["body"], "Doing now")]:
            return [("FAIL" if gate else "LOOK", f"{branch} isn't on the board. Add it: .team/run.cmd board.py --take JOB ...")]
    except SystemExit as problem:
        return [("FAIL" if gate else "LOOK", f"Couldn't check the board. {problem}")]
    return [] if page else [("LOOK", "This game has no board yet. Make one with .team/board.md")]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Catch cheap mistakes before anyone reviews a branch.")
    parser.add_argument("--allow", nargs="+", default=[], metavar="FOLDER", help="folders or files this job may change")
    parser.add_argument("--base", help="what to compare with (default: the main version)")
    parser.add_argument("--pr", type=int, metavar="NUMBER", help="only check that this pull request was signed off and is on the board")
    args = parser.parse_args()
    top = git(Path.cwd(), "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("This isn't inside a Git project.")
    root = Path(top).resolve()
    if args.pr:
        text, head, branch = pull_request(root, args.pr)
        found = signed_off(text, head) + on_board(root, branch, gate=True)
        for kind, text in found:
            print(f"{kind}  {text}")
        failed = any(kind == "FAIL" for kind, _ in found)
        print(f"{'FAIL' if failed else 'PASS'}  pull request {args.pr}")
        sys.exit(1 if failed else 0)
    began = time.monotonic()
    found, changed = check(root, args.base or main_branch(root), args.allow)
    branch = git(root, "branch", "--show-current").strip()
    if branch and branch not in ("main", "master"):
        found += on_board(root, branch)
    for kind, text in sorted(found):
        print(f"{kind}  {text}")
    failed = any(kind == "FAIL" for kind, _ in found)
    commit = git(root, "rev-parse", "--short", "HEAD").strip()
    print(f"{'FAIL' if failed else 'PASS'}  commit {commit}, {len(changed)} files changed")
    worklog.note("precheck", not failed, time.monotonic() - began, root, errors=[text for kind, text in found if kind == "FAIL"])
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
