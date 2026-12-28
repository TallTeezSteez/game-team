#!/usr/bin/env python3
"""How the building went, in numbers: what got finished, what piles up, where work collides. Looks only, uses no AI usage.

    .team/run.cmd pulse.py                 the last 7 days
    .team/run.cmd pulse.py --days 3
    .team/run.cmd pulse.py --board FILE    read the board from a file instead of from GitHub

The numbers point at a place to look. They don't prove a cause: `team-improve` does that part.
"""
import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
import board  # noqa: E402
import worklog  # noqa: E402
from cleanup import git  # noqa: E402

BATCH = 5  # jobs in play before the full check is due (.team/builds.md)
WAITS = re.compile(r"not fully checked|unchecked|\bsent\b|\bdelivered\b|\bcheck\b.*\blater\b", re.I)
UNTRIED = re.compile(r"not tried|not tested|nobody has (?:seen|looked|been)|never been played", re.I)
SHARED = 4  # branches in one file before it's worth naming


def lines_of(path):
    return path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []


def rows(text, part):
    """The cells of each row under a heading, also when the page isn't quite in order."""
    inside, found = False, []
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line[3:].strip().lower() == part.lower()
        elif inside and line.startswith("|"):
            found.append([cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))])
    return found[2:]


def history(root, days):
    """Commits, merges and the files that different branches changed."""
    since = f"--since={days} days ago"
    commits = len(git(root, "log", "--all", "--no-merges", since, "--format=%h").split())
    merges = len(git(root, "log", "--all", "--merges", since, "--format=%h").split())
    branches = [b for b in git(root, "for-each-ref", "--format=%(refname:short)", "refs/remotes").split() if "/" in b]
    main = next((b for b in ("origin/play", "origin/main", "origin/master") if b in branches), "")
    left = [b for b in git(root, "branch", "-r", "--no-merged", main, "--format=%(refname:short)").split()
            if b != main] if main else []
    touched, name = defaultdict(set), ""
    for line in git(root, "log", "--all", "--no-merges", since, "--source", "--format=@%S", "--name-only").splitlines():
        if line.startswith("@"):
            name = line[1:]
        elif line and not line.endswith(".md"):
            touched[line].add(name)
    busy = Counter({path: len(names) for path, names in touched.items() if len(names) >= SHARED})
    return commits, merges, len(branches), len(left), busy.most_common(5)


def scores(root):
    """(jobs, jobs sent back, jobs without a usage number) from the scoreboard."""
    table = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines_of(root / ".team/scoreboard.md")
             if line.startswith("|")][2:]
    table = [row for row in table if len(row) >= 6]
    return (len(table), sum(not re.match(r"(0|none|no)\b", row[4], re.I) for row in table),
            sum(not re.search(r"\d|low|normal|high", row[5], re.I) for row in table))


def report(root, days, page):
    commits, merges, branches, left, busy = history(root, days)
    yield "OK", f"{commits} saved steps and {merges} merges in {days} days. {branches} branches on GitHub, {left} not joined yet"
    if merges > commits / 2 and merges > 20:
        yield "LOOK", "More than one merge for every two saved steps: jobs may be too small. Bundle them (.team/builders.md)"
    if page is None:
        yield "LOOK", "Couldn't read the board"
    else:
        doing = rows(page, "Doing now")
        waiting = [row for row in doing if WAITS.search(" ".join(row[1:3]))]
        yield "OK", f"{len(doing)} rows under Doing now, {len(rows(page, 'Done'))} under Done"
        if len(waiting) > BATCH:
            yield "LOOK", (f"About {len(waiting)} of them look built but not fully checked. A check is due after {BATCH}: "
                           "faults get harder to trace the longer it waits")
    untried = sum(bool(UNTRIED.search(line)) for line in lines_of(root / "docs/known-issues.md"))
    if untried:
        yield "LOOK" if untried > 10 else "OK", f"{untried} lines in docs/known-issues.md say something was never tried"
    for path, number in busy:
        yield "LOOK", f"{number} branches changed {path}. Give it to one job at a time, or split it"
    jobs, back, unknown = scores(root)
    yield "OK", f"Scoreboard: {jobs} jobs, {back} sent back at least once"
    if unknown:
        yield "LOOK", f"{unknown} of them have no usage number, so nobody can say what was cheap"
    yield from worklog.summary(root, days)
    snags = [line for line in lines_of(root / ".team/lessons.md") if line.startswith("| 20")]
    yield "OK", f"{len(snags)} snags written down in .team/lessons.md"


def main():
    parser = argparse.ArgumentParser(description="How the building went, in numbers.")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--board", type=Path, metavar="FILE", help="a copy of the board, instead of asking GitHub")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days has to be 1 or more")
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or sys.exit("Run this inside a game."))
    if args.board:
        page = args.board.read_text(encoding="utf-8")
    else:
        try:
            page = (board.find(root) or {}).get("body")
        except SystemExit as problem:
            print(problem)
            page = None
    for state, text in report(root, args.days, page):
        print(f"{state:<5} {text}")


if __name__ == "__main__":
    main()
