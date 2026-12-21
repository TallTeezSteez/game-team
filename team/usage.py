#!/usr/bin/env python3
"""Show how much Codex usage is left, from the logs Codex keeps on this PC. Uses no usage itself.

    .team/run.cmd usage.py            what's left
    .team/run.cmd usage.py --chats    what each Codex chat and helper on this PC used in the last day

It reads only the numbers and folder names, never sign-in files or what was said. Claude doesn't write its limits to a log,
so type /usage-limits in a Claude thread in T3 Code for those.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

WEEK = 7 * 24 * 60


def sessions(home):
    files = [p for p in (home / "sessions").rglob("*.jsonl")] if (home / "sessions").is_dir() else []
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[:15]


def latest(home):
    """Newest limits Codex wrote down: (when, {window minutes: (percent used, reset time)})."""
    best = (None, {})
    for path in sessions(home):
        modified = path.stat().st_mtime
        if best[0] and modified < best[0]:
            break
        with path.open(encoding="utf-8", errors="ignore") as stream:
            best = read_limits(stream, modified, best)
    return best


def read_limits(stream, modified, best):
    for line in stream:
        if '"rate_limits"' not in line:
            continue
        try:
            event = json.loads(line)
            limits = (event.get("payload") or {}).get("rate_limits") or {}
            stamp = event.get("timestamp")
            when = datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp() if stamp else modified
        except (ValueError, AttributeError, TypeError, OverflowError, OSError):
            continue
        if not isinstance(limits, dict) or (best[0] and when < best[0]):
            continue
        windows = {}
        for key in ("primary", "secondary"):
            part = limits.get(key) or {}
            if not isinstance(part, dict) or part.get("used_percent") is None or not part.get("window_minutes"):
                continue
            try:
                reset = part.get("resets_at")
                if reset is None and part.get("resets_in_seconds") is not None:
                    reset = when + float(part["resets_in_seconds"])
                windows[int(part["window_minutes"])] = (float(part["used_percent"]), float(reset) if reset else None)
            except (TypeError, ValueError, OverflowError):
                continue
        if windows:
            best = when, windows
    return best


def describe(windows, now):
    for minutes, (used, reset) in sorted(windows.items()):
        name = "This week" if minutes >= WEEK else f"{minutes // 60}-hour window"
        if reset and reset <= now:
            yield f"  {name}: has reset since this reading. Current amount unknown"
            continue
        left = max(0.0, 100 - used)
        text = f"  {name}: {left:.0f}% left"
        if reset:
            text += f", resets {time.strftime('%a %b %d %H:%M', time.localtime(reset))}"
        if left <= 10:
            text += ". Reserve low. Check capacity before starting more work"
        yield text


def chat(stream):
    """What one Codex chat used, from its log: calls, tokens, clean-ups of its memory and the model."""
    used = {"calls": 0, "input": 0, "cached": 0, "output": 0, "compacted": 0, "model": "?", "effort": "", "where": ""}
    names = {"input": "input_tokens", "cached": "cached_input_tokens", "output": "output_tokens"}
    before = dict.fromkeys(names, 0)
    for line in stream:
        if not any(mark in line for mark in ('"token_count"', '"turn_context"', '"session_meta"', '"compacted"')):
            continue
        try:
            event = json.loads(line)
            kind, part = event.get("type"), event.get("payload") or {}
            if kind == "compacted":
                used["compacted"] += 1
            elif kind == "session_meta":
                used["where"] = used["where"] or re.split(r"[\\/]", part.get("cwd") or "")[-1]
            elif kind == "turn_context":
                used["model"], used["effort"] = part.get("model") or used["model"], part.get("effort") or used["effort"]
            elif part.get("type") == "token_count" and part.get("info"):
                total = part["info"]["total_token_usage"]
                now = {key: int(total[name]) for key, name in names.items()}
                if now == before:  # the same reading, written down twice
                    continue
                fresh = now["input"] < before["input"]  # the count started again
                for key in names:
                    used[key] += now[key] - (0 if fresh else before[key])
                before = now
                used["calls"] += 1
        except (ValueError, KeyError, AttributeError, TypeError):
            continue
    return used


def chats(home, hours=24):
    folder = home / "sessions"
    files = [p for p in folder.rglob("*.jsonl") if time.time() - p.stat().st_mtime < hours * 3600] if folder.is_dir() else []
    rows = []
    for path in files:
        with path.open(encoding="utf-8", errors="ignore") as stream:
            row = chat(stream)
        if row["calls"]:
            rows.append((path.stem[-8:], row))
    return sorted(rows, key=lambda r: r[1]["input"], reverse=True)


def show_chats(home):
    rows = chats(home)
    print("Codex chats used in the last day, each counted from its start. M = million tokens")
    if not rows:
        print("  None on this PC.")
    for name, row in rows[:20]:
        size = row["input"] / row["calls"] / 1000
        print(f"  {name}  {row['input'] / 1e6:6.1f}M in, {row['output'] / 1e6:.2f}M out, {row['calls']} calls of {size:.0f}K, "
              f"{row['compacted']} memory clean-ups, {row['model']} {row['effort']}, {row['where']}")
    if rows and rows[0][1]["compacted"] >= 2:
        print("  The top chat has grown long. Time for a fresh one: see \"Keeping it going\" in .team/lead.md.")


def main():
    parser = argparse.ArgumentParser(description="Show how much Codex usage is left.")
    parser.add_argument("--chats", action="store_true", help="what each chat and helper used in the last day")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if parser.parse_args().chats:
        return show_chats(home)
    when, windows = latest(home)
    print("Codex")
    if not windows:
        print("  No limit numbers found on this PC. Type /usage-limits in a Codex thread.")
    else:
        for line in describe(windows, time.time()):
            print(line)
        print(f"  (local reading, {(time.time() - when) / 3600:.1f} hours ago)")
    print("Claude\n  Type /usage-limits in a Claude thread.")


if __name__ == "__main__":
    sys.exit(main())
