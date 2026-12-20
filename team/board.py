#!/usr/bin/env python3
"""Read and update the game's board: one pinned GitHub issue that says where the game is right now.

    python .team/board.py                              show it
    python .team/board.py --edit C:/temp/board.md      copy it to a file outside the game, then change your rows
    python .team/board.py --save C:/temp/board.md --by "Spells thread"
    python .team/board.py --new                        make and pin it, once per game

Saving stops if someone else changed the board after you copied it, so nobody's update is lost.
How to keep the board is in .team/board.md.
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
from cleanup import git  # noqa: E402
from precheck import SECRET  # noqa: E402

TITLE = "BOARD |"
PARTS = ("Goal", "Waiting on Wyatt", "Doing now", "Next", "Done", "Watch out")
LIMIT = 12_000
STAMP = re.compile(r"^Last updated:.*$", re.M)
GUIDE = Path(__file__).resolve().with_name("board.md")


def gh(root, *args, text=None):
    try:
        run = subprocess.run(["gh", *args], cwd=root, input=text, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as problem:
        sys.exit(f"GitHub didn't answer: {problem}")
    if run.returncode:
        sys.exit(f"GitHub said no: {run.stderr.strip()}")
    return run.stdout


def tidy(text):
    return text.lstrip("\ufeff").replace("\r\n", "\n").strip() + "\n"


def find(root):
    """The open board issue as {number, title, url, body}, or None."""
    listed = json.loads(gh(root, "issue", "list", "--state", "open", "--limit", "1000", "--json", "number,title"))
    boards = [issue["number"] for issue in listed if issue["title"].startswith(TITLE)]
    if len(boards) > 1:
        sys.exit(f"There is more than one board: {', '.join(f'#{n}' for n in boards)}. Keep one and close the rest.")
    if not boards:
        return None
    board = json.loads(gh(root, "issue", "view", str(boards[0]), "--json", "number,title,url,body"))
    board["body"] = tidy(board["body"])
    return board


def need(root):
    return find(root) or sys.exit("This game has no board yet. Make one with: python .team/board.py --new")


def section(text, name):
    match = re.search(rf"^## {re.escape(name)}[ \t]*\n(.*?)(?=^## |^---[ \t]*$|\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def problems(text):
    """Why this text can't be the board. An empty list means it's fine."""
    found = [f"The part called '## {part}' is missing" for part in PARTS if not re.search(rf"^## {part}[ \t]*$", text, re.M)]
    if not STAMP.search(text):
        found.append("The 'Last updated:' line is missing")
    if len(text) > LIMIT:
        found.append(f"It's {len(text):,} characters, over {LIMIT:,}. Move details to each job's own issue")
    if SECRET.search(text):
        found.append("It looks like it holds a key or password")
    rows = [[cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            for line in section(text, "Doing now").splitlines() if line.strip().startswith("|")]
    if rows and "Branch" in rows[0]:
        column, seen = rows[0].index("Branch"), set()
        for row in rows[2:]:
            branch = row[column].strip("`") if len(row) == len(rows[0]) else None
            if branch is None:
                found.append(f"This row doesn't have {len(rows[0])} cells: {' | '.join(row)[:60]}")
            elif branch and branch in seen:
                found.append(f"Two jobs are on the branch {branch}. One job, one branch")
            seen.add(branch)
    return found


def outside(root, path):
    path = path.resolve()
    if path.is_relative_to(root.resolve()):
        sys.exit("Put the working copy outside the game's folder, so it never ends up in a branch.")
    return path


def start_of(path):
    return path.with_name(path.name + ".start")


def edit(root, path):
    path = outside(root, path)
    board = need(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(board["body"], encoding="utf-8", newline="\n")
    start_of(path).write_text(board["body"], encoding="utf-8", newline="\n")
    print(f"Copied board #{board['number']} to {path}. Change only your own rows, then use --save.")


def save(root, path, by):
    path = outside(root, path)
    if not path.is_file() or not start_of(path).is_file():
        sys.exit("Copy the board first with --edit, then change that file.")
    before, mine = tidy(start_of(path).read_text(encoding="utf-8")), tidy(path.read_text(encoding="utf-8-sig"))
    if mine == before:
        print("Nothing changed, so nothing was saved.")
        return
    stamp = f"Last updated: {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by {' '.join(by.split())}"
    mine = STAMP.sub(lambda _: stamp, mine, count=1)
    wrong = problems(mine)
    if wrong:
        sys.exit("Not saved:\n" + "\n".join(f"  {line}" for line in wrong))
    board = need(root)
    if board["body"] != before:
        theirs = difflib.unified_diff(before.splitlines(), board["body"].splitlines(), "when you copied it", "now", "", "", 0, "")
        sys.exit("Not saved: someone changed the board after you copied it. Copy it again with --edit and redo your rows.\n"
                 + "\n".join(theirs))
    gh(root, "issue", "edit", str(board["number"]), "--body-file", "-", text=mine)
    if need(root)["body"] != mine:
        sys.exit("The board doesn't match what you saved. Someone may have saved at the same moment. Look at it again.")
    start_of(path).write_text(mine, encoding="utf-8", newline="\n")
    print(f"Saved. {board['url']}")


def template():
    return re.search(r"^```markdown\n(.*?)^```", GUIDE.read_text(encoding="utf-8"), re.M | re.S).group(1)


def new(root):
    board = find(root)
    if board:
        sys.exit(f"This game already has a board: {board['url']}")
    url = gh(root, "issue", "create", "--title", f"{TITLE} Start here: goal, doing now, next, done",
             "--body-file", "-", text=template()).strip()
    print(f"Made {url}")
    gh(root, "issue", "pin", url.rsplit("/", 1)[-1])
    print("Pinned it. Now fill it in with --edit and --save.")


def main():
    parser = argparse.ArgumentParser(description="Read and update the game's board.")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--edit", type=Path, metavar="FILE", help="copy the board to this file")
    what.add_argument("--save", type=Path, metavar="FILE", help="put the changed file back")
    what.add_argument("--new", action="store_true", help="make and pin the board")
    parser.add_argument("--by", help="who is saving: the thread's name")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    top = git(Path.cwd(), "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("Run this inside the game's folder.")
    root = Path(top)
    if args.save:
        if not args.by or not args.by.strip():
            parser.error("--save needs --by with the thread's name")
        save(root, args.save, args.by)
    elif args.edit:
        edit(root, args.edit)
    elif args.new:
        new(root)
    else:
        board = need(root)
        print(f"{board['title']}\n{board['url']}\n\n{board['body']}")


if __name__ == "__main__":
    main()
