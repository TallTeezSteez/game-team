#!/usr/bin/env python3
"""A small log of how the building goes: what ran, how long it took, and the first real error. It writes itself and clears itself.

    .team/run.cmd worklog.py                              the last 7 days in a few lines
    .team/run.cmd worklog.py run build -- Game.cmd quick  run something, show its output as always, and log it

It lives in Saved/TeamLog of the game's main folder, one for all work copies on this PC, and never goes to GitHub.
Checks, sent builds and clean-ups log themselves. A game's own script can do: import worklog; worklog.note("cook", True, 412)
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
import my_team  # noqa: E402
from cleanup import git, is_link  # noqa: E402

DAY = 86400
FULL = 2_000_000  # bytes a day. More than that is a loop, not a log
OURS = re.compile(r"\d{4}-\d\d-\d\d\.jsonl")
ERROR = re.compile(r"\berror\b|\bfatal\b|\bexception\b|\btraceback\b|\bfailed\b", re.I)
FINE = re.compile(r"\b(?:0|no) (?:errors?|failed|fatal)|errors?: 0\b|failed: 0\b", re.I)
SECRET = re.compile(r"(?i)(token|password|passwd|secret|api[-_ ]?key|authorization)(\W+(?:bearer\s+)?)\S+|\bgh[pousr]_\w+|\bsk-[\w-]+")


def folder(root):
    """The log's folder in the main copy, or None outside a game."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(common).parent / "Saved/TeamLog" if common and Path(common).name == ".git" else None


def plain(text):
    """Without this PC's user name, and without anything that looks like a key."""
    text = SECRET.sub(lambda m: f"{m[1]}{m[2]}(hidden)" if m[1] else "(hidden)", text.strip())
    return re.sub(re.escape(str(Path.home())), "~", text, flags=re.I)[:200]


def clear(here, days):
    """Removes days that are too old. Only files this script made."""
    gone = 0
    for path in here.glob("*.jsonl"):
        if OURS.fullmatch(path.name) and not is_link(path) and path.stat().st_mtime < time.time() - days * DAY:
            path.unlink(missing_ok=True)
            gone += 1
    return gone


def note(what, ok, seconds=0, root=None, errors=(), detail=""):
    """One line in the log. It never stops the job it writes about."""
    try:
        root = Path(root or Path.cwd())
        here = folder(root)
        if here is None or is_link(here):
            return
        if not here.is_dir():
            here.mkdir(parents=True)
            (here / ".gitignore").write_text("*\n", encoding="ascii")
        today = here / time.strftime("%Y-%m-%d.jsonl")
        if not today.exists():
            clear(here, int(my_team.read(root)[0]["Building log kept, days"]))
        elif today.stat().st_size > FULL:
            return
        line = {"at": time.strftime("%H:%M:%S"), "what": str(what)[:40], "ok": bool(ok), "seconds": round(seconds),
                "branch": git(root, "branch", "--show-current").strip(), "copy": Path(git(root, "rev-parse", "--show-toplevel").strip()).name}
        if errors:
            line["errors"] = [plain(text) for text in list(errors)[:3]]
        if detail:
            line["detail"] = plain(str(detail))
        with today.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(line, ensure_ascii=False) + "\n")
    except (OSError, ValueError):
        pass


def run(what, command):
    """Runs it with its output on the screen as always. Returns its own exit code."""
    began, errors = time.monotonic(), []
    program = shutil.which(command[0]) or command[0]
    try:
        job = subprocess.Popen([program, *command[1:]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as problem:
        note(what, False, 0, errors=[f"Couldn't start: {problem.strerror}"])
        sys.exit(f"Couldn't start {command[0]}: {problem.strerror}")
    code = 1
    try:
        for raw in job.stdout:
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()
            text = raw.decode("utf-8", "replace")
            if len(errors) < 3 and ERROR.search(text) and not FINE.search(text):
                errors.append(text)
        code = job.wait()
    except KeyboardInterrupt:
        job.wait()
        errors = ["Stopped by hand"]
    job.stdout.close()
    note(what, code == 0, time.monotonic() - began, errors=errors if code else ())
    return code


def entries(root, days):
    here = folder(root)
    for path in sorted(here.glob("*.jsonl")) if here and here.is_dir() else ():
        if not OURS.fullmatch(path.name) or path.stem < time.strftime("%Y-%m-%d", time.localtime(time.time() - (days - 1) * DAY)):
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                entry = json.loads(line)
                if isinstance(entry, dict) and entry.get("what"):
                    yield entry
            except ValueError:  # two copies wrote at the same moment
                continue


def long(seconds):
    return f"{seconds / 60:.0f} min" if seconds >= 90 else f"{seconds:.0f} s"


def summary(root, days):
    """Lines for people: (state, text)."""
    kinds, same = defaultdict(list), Counter()
    for entry in entries(root, days):
        kinds[entry["what"]].append(entry)
        # The same fault has other numbers and folders each time.
        same.update({re.sub(r"\d+", "#", text)[:120] for text in entry.get("errors", ())[:1]})
    if not kinds:
        yield "LOOK", "The building log is empty. Run builds through worklog.py, so there is something to learn from"
        return
    for what, all_of in sorted(kinds.items(), key=lambda kind: -sum(e.get("seconds", 0) for e in kind[1])):
        failed = sum(not e.get("ok") for e in all_of)
        times = [e.get("seconds", 0) for e in all_of]
        yield ("LOOK" if failed > len(all_of) / 3 and failed > 1 else "OK"), (
            f"{what}: {len(all_of)} times, {failed} failed, usually {long(median(times))}, longest {long(max(times))}, {long(sum(times))} together")
    for text, number in same.most_common(3):
        if number > 1:
            yield "LOOK", f"The same error {number} times: {text}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:2] == ["run"]:
        if len(sys.argv) < 5 or sys.argv[3] != "--":
            sys.exit("Like this: worklog.py run build -- Game.cmd quick")
        sys.exit(run(sys.argv[2], sys.argv[4:]))
    parser = argparse.ArgumentParser(description="How the building went, from this PC's own log.")
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    for state, text in summary(Path.cwd(), max(1, args.days)):
        print(f"{state:<5} {text}")
    print(f"\nThe log: {folder(Path.cwd())}")


if __name__ == "__main__":
    main()
