#!/usr/bin/env python3
"""The owner's own settings for the team, from .team/my-team.md. Looks only.

    .team/run.cmd my_team.py          show them, and what can't be read
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from cleanup import git  # noqa: E402

PAGE = ".team/my-team.md"
# name: (normal value, what is allowed). Numbers are (lowest, highest).
SETTINGS = {
    "Look across games": ("its own", ("its own", "house style", "ask me")),
    "House style page": ("none", None),
    "Answers": ("short", ("short", "teach me", "full")),
    "Decide for me": ("small things", ("small things", "most things", "ask me everything")),
    "Jobs at once": ("3", (1, 3)),
    "Folders": ("keep mine", ("keep mine", "developer folder")),
    "Smallest PC": ("typical", ("small", "typical", "strong")),
    "Progress page": ("none", ("none", "this pc", "home server")),
    "Second copy": ("none", None),
    "Also copy": ("none", None),
    "Clean up by itself": ("list only", ("list only", "yes")),
    "Saves in old builds": ("keep", ("keep", "clear")),
    "Build folders": ("Saved", None),
    "Builds kept": ("2", (2, 20)),
    "Test runs kept, days": ("3", (1, 60)),
    "Unreal logs kept, days": ("7", (1, 90)),
    "Building log kept, days": ("30", (7, 365)),
}


def read(root):
    """({setting: value}, [problems]). A missing page or a value nobody understands gives the normal one."""
    values, problems = {name: normal for name, (normal, _) in SETTINGS.items()}, []
    page = Path(root) / PAGE
    text = page.read_text(encoding="utf-8-sig", errors="replace") if page.is_file() else ""
    known = {name.lower(): name for name in SETTINGS}
    for line in text.splitlines():
        cells = [cell.strip().strip("*`") for cell in line.strip().strip("|").split("|")]
        name = known.get(cells[0].lower()) if line.startswith("|") and len(cells) > 1 else None
        if not name:
            continue
        value, allowed = cells[1], SETTINGS[name][1]
        if allowed is None:
            values[name] = value or SETTINGS[name][0]
        elif isinstance(allowed[0], int):
            if re.fullmatch(r"\d{1,3}", value) and allowed[0] <= int(value) <= allowed[1]:
                values[name] = str(int(value))
            else:
                problems.append(f"{name}: '{value}' has to be a number from {allowed[0]} to {allowed[1]}. Using {values[name]}")
        elif value.lower() in allowed:
            values[name] = value.lower()
        else:
            problems.append(f"{name}: '{value}' isn't one of: {', '.join(allowed)}. Using {values[name]}")
    if values["Look across games"] == "house style" and values["House style page"].lower() == "none":
        problems.append("House style is on, but no page is named under 'House style page'")
    return values, problems


def main():
    root = git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or sys.exit("Run this inside a game.")
    values, problems = read(root)
    for name, value in values.items():
        print(f"{name:<26}{value}")
    for problem in problems:
        print(f"LOOK  {problem}")
    print(f"\nChange them in {PAGE}, or tell your AI what you want different.")


if __name__ == "__main__":
    main()
