#!/usr/bin/env python3
"""The owner's launcher, from inside a game. Every command is explained by --help.

    .team/run.cmd launcher.py test <finished build>                    into the launcher on all of the owner's PCs. A new game is added by itself
    .team/run.cmd launcher.py official <finished build> --number 1.0   for everybody. Only when the owner said so for this version
    .team/run.cmd launcher.py add --check                              does this game fit?
    .team/run.cmd launcher.py list                                     what is out there

The launcher itself lies in the game-team repo, in the folder launcher. Its setup wrote down where, once for each PC.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

NOTE = Path(os.environ.get("LAUNCHER_NOTE") or Path.home() / ".game-launcher")
GAME = Path(__file__).resolve().parent.parent


def retry_board():
    """The first Test can be the first time a new game has its GitHub origin."""
    try:
        import board
        if (GAME / ".git").exists() and board.pending_board(GAME).is_file():
            board.ensure(GAME)
    except (ImportError, AttributeError, OSError, SystemExit, ValueError, subprocess.SubprocessError) as problem:
        print(f"Test sent. The board can wait. {problem} Retry with .team/run.cmd board.py --ensure.")


def main(words):
    if not words or words[0] in ("-h", "--help") and not NOTE.is_file():
        sys.exit(__doc__)
    if not NOTE.is_file():
        sys.exit("There is no launcher on this PC yet. In the game-team repo, folder launcher: python launcher.py setup --name \"River Games Launcher\"\n"
                 "Does the owner have one from before, in a repo of its own? Then use its own commands (.team/launcher.md).")
    tool = Path(json.loads(NOTE.read_text(encoding="utf-8-sig"))["tool"])
    if not tool.is_file():
        sys.exit(f"{tool} is gone. Was the game-team repo moved? Run its launcher/launcher.py setup once more, it keeps everything.")
    began = time.monotonic()
    done = subprocess.run([sys.executable, str(tool), *words, *([] if "--game" in words or words[0] in ("setup", "build", "release", "list", "heard", "fingerprint", "look", "private") else ["--game", str(GAME)])])
    if words[0] in ("test", "official"):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import tidy
        import worklog
        worklog.note("send build", not done.returncode, time.monotonic() - began, GAME, detail=words[0])
        sent = next((Path(one) for one in words[1:] if Path(one).is_dir()), None)
        if sent and not done.returncode:
            tidy.after_send(sent)
        if words[0] == "test" and not done.returncode and "--game" not in words:
            retry_board()
    return done.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
