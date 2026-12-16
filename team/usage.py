#!/usr/bin/env python3
"""Show how much Codex usage is left, from the logs Codex keeps on this PC. Uses no usage itself.

    python .team/usage.py

It reads only the limit numbers, never sign-in files. Claude doesn't write its limits to a log,
so type /usage-limits in a Claude thread in T3 Code for those.
"""
import json
import os
import sys
import time
from pathlib import Path

WEEK = 7 * 24 * 60


def sessions(home):
    files = [p for p in (home / "sessions").rglob("*.jsonl")] if (home / "sessions").is_dir() else []
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[:15]


def latest(home):
    """Newest limits Codex wrote down: (when, {window minutes: (percent used, reset time)})."""
    for path in sessions(home):
        best = None
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if '"rate_limits"' not in line:
                continue
            try:
                limits = (json.loads(line).get("payload") or {}).get("rate_limits") or {}
            except (ValueError, AttributeError):
                continue
            windows = {}
            for key in ("primary", "secondary"):
                part = limits.get(key) or {}
                if part.get("used_percent") is None or not part.get("window_minutes"):
                    continue
                reset = part.get("resets_at")
                if reset is None and part.get("resets_in_seconds") is not None:
                    reset = path.stat().st_mtime + part["resets_in_seconds"]
                windows[int(part["window_minutes"])] = (float(part["used_percent"]), reset)
            best = windows or best
        if best:
            return path.stat().st_mtime, best
    return None, {}


def describe(windows, now):
    for minutes, (used, reset) in sorted(windows.items()):
        name = "This week" if minutes >= WEEK else f"{minutes // 60}-hour window"
        if reset and reset <= now:
            yield f"  {name}: has reset since the last Codex job, so it should be full again"
            continue
        left = max(0.0, 100 - used)
        text = f"  {name}: {left:.0f}% left"
        if reset:
            days = (reset - now) / 86400
            text += f", resets {time.strftime('%a %b %d %H:%M', time.localtime(reset))}"
            if minutes >= WEEK:
                if left < 10:
                    text += ". Use Claude until then"
                elif days <= 2 and left >= 25:
                    text += ". Time for the end-of-week push"
                else:
                    text += f" ({left / max(days, 0.5):.0f}% a day to use)"
        yield text


def main():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    when, windows = latest(home)
    print("Codex")
    if not windows:
        print("  No limit numbers found on this PC. Type /usage-limits in a Codex thread.")
    else:
        for line in describe(windows, time.time()):
            print(line)
        print(f"  (from the last Codex job here, {(time.time() - when) / 3600:.0f} hours ago)")
    print("Claude\n  Type /usage-limits in a Claude thread.")


if __name__ == "__main__":
    sys.exit(main())
