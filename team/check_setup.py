#!/usr/bin/env python3
"""Check that this PC and this game are ready for the team. Looks only, and uses no AI usage.

    .team/run.cmd check_setup.py
    .team/run.cmd check_setup.py --practice C:/Unreal/team-practice

OK is fine, LOOK is worth a look, FIX has to be fixed. --practice also makes a tiny throwaway project
with planted mistakes, to see if a hand-off and a check really work. It needs a folder that isn't there yet.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import ask_local  # noqa: E402
import my_team  # noqa: E402
import usage  # noqa: E402
from cleanup import git, nice, unreal_open  # noqa: E402

TOOLS = (("git", "FIX", "saves every version"), ("gh", "FIX", "talks to GitHub"), ("claude", "FIX", "Claude Code"),
         ("codex", "FIX", "Codex"), ("node", "LOOK", "model file check"), ("opencode", "LOOK", "long local-model jobs"), ("ollama", "LOOK", "the local model"))


# Big programs that aren't on the PATH. The newest one found is shown with its full path, so any agent can call it.
PLACES = {"win32": {"Unreal": "Epic Games/UE_*/Engine/Binaries/Win64/UnrealEditor-Cmd.exe",
                    "Blender": "Blender Foundation/Blender */blender.exe"},
          "darwin": {"Unreal": "Epic Games/UE_*/Engine/Binaries/Mac/UnrealEditor.app",
                     "Blender": "Blender*.app/Contents/MacOS/Blender"},
          "linux": {"Unreal": "*nreal*/Engine/Binaries/Linux/UnrealEditor", "Blender": "blender*/blender"}}
UNREAL_MCP = ("127.0.0.1", 8000)


def find_program(name):
    """The newest copy of a big program on this PC, or None."""
    spots = {"win32": (os.environ.get("ProgramFiles"), os.environ.get("USERPROFILE")),
             "darwin": ("/Users/Shared", "/Applications")}.get(sys.platform, (Path.home(), "/opt"))
    places = PLACES.get(sys.platform, PLACES["linux"])
    found = sorted((path for spot in spots if spot for path in Path(spot).glob(places[name])),
                   key=lambda path: [int(n) for n in re.findall(r"\d+", str(path.relative_to(path.anchor)))])
    return found[-1] if found else shutil.which(name.lower())


def programs():
    for name in PLACES["win32"]:
        path = find_program(name)
        yield ("OK", f"{name}: {path}") if path else ("LOOK", f"{name} not found in the usual folders")
    try:
        socket.create_connection(UNREAL_MCP, timeout=2).close()
        yield "OK", "Something answers on the open editor's port, most likely Unreal MCP"
    except OSError:
        yield "LOOK", "No Unreal editor is listening (Unreal MCP). Only needed for work inside the open editor"


def version(command, *args):
    """The first line a program answers, or None if it isn't there."""
    path = shutil.which(command)
    if not path:
        return None
    try:
        run = subprocess.run([path, *(args or ["--version"])], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = (run.stdout or run.stderr).strip().splitlines()
    return (lines[0][:60] if lines else "found") if run.returncode == 0 else None


def team_files(root):
    rules = root / "AGENTS.md"
    if rules.is_file() and rules.resolve().is_relative_to(root.resolve()):
        text = rules.read_text(encoding="utf-8", errors="replace")
        if "push, merge into `play` and send a quick build" in text or "A batch from `play` gets one pull request" in text:
            yield "LOOK", ("AGENTS.md still has old build instructions. Before parallel work, compare steps 3 and 4 "
                           "with the game-team starter. Use one publisher and a separate branch for each batch.")
    path = root / ".team/manifest.json"
    if not path.is_file():
        yield "FIX", "The team isn't installed in this game"
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not data.get("version") or not isinstance(data.get("files"), dict) or not data["files"]:
            raise ValueError
    except (ValueError, OSError):
        yield "FIX", "Can't read the team manifest. Restore the last working version before updating"
        return
    missing, edited = [], []
    for rel, known in data["files"].items():
        if not (root / rel).resolve().is_relative_to(root.resolve()):
            yield "FIX", "A team file points outside the game"
            return
        if not (root / rel).is_file():
            missing.append(rel)
            continue
        text = (root / rel).read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != known:
            edited.append(rel)
    if missing:
        yield "FIX", f"{len(missing)} team files are missing, like {missing[0]}"
    if edited:
        yield "LOOK", f"{len(edited)} team files were changed here instead of in the game-team repo, like {edited[0]}"
    if not missing and not edited:
        yield "OK", f"Game team {data['version']}, all {len(data['files'])} files in place"


def local_model():
    try:
        models = ask_local.call("/api/tags", wait=5).get("models", [])
    except (OSError, ValueError):
        return "LOOK", "The local model isn't answering. Start Ollama if you want free drafts"
    name = ask_local.pick(models, 10)
    return ("OK", f"Local model ready: {name}") if name else ("LOOK", "Ollama runs, but no model of 10 GB or less is installed")


def checks(root):
    yield "OK", f"Python {sys.version.split()[0]}"
    for command, level, what in TOOLS:
        found = version(command)
        yield ("OK", f"{command}: {found}") if found else (level, f"{command} not found ({what})")
    yield from programs()
    yield ("OK", "Git LFS (big files)") if version("git", "lfs", "version") else ("FIX", "Git LFS is missing (big files)")
    if shutil.which("gh"):
        signed_in = subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0
        yield ("OK", "Signed in to GitHub") if signed_in else ("FIX", "Not signed in to GitHub. Run: gh auth login")
    yield from team_files(root)
    if (root / "t3.json").is_file():
        try:
            json.loads((root / "t3.json").read_text(encoding="utf-8"))
            yield "OK", "T3 Code buttons (t3.json)"
        except ValueError:
            yield "FIX", "t3.json is broken, so its buttons won't show"
    for rel in ("AGENTS.md", "docs/style.md", "docs/assets.md"):
        if not (root / rel).is_file():
            yield "LOOK", f"{rel} isn't there yet"
    if git(root, "status", "--porcelain").strip():
        yield "LOOK", "There is unsaved work in this folder"
    _, windows = usage.latest(Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex"))
    yield ("OK", "Codex usage numbers can be read") if windows else ("LOOK", "No Codex usage numbers on this PC yet")
    yield local_model()
    state = unreal_open()
    yield ("LOOK", "Couldn't check whether Unreal is open") if state is None else \
        ("OK", "Unreal is open, so the local model stays off" if state else "Unreal is closed, so the local model may run")
    synced = next((part for part in root.parts if re.match(r"(?i)(onedrive|dropbox|google ?drive|my drive|icloud)", part)), None)
    if synced:
        yield "LOOK", f"The game is inside {synced}. Two programs syncing the same files can break it (.team/folders.md)"
    for problem in my_team.read(root)[1]:
        yield "LOOK", f".team/my-team.md: {problem}"
    free = shutil.disk_usage(root).free
    yield ("OK" if free > 100e9 else "LOOK"), f"{nice(free)} free on this drive"


GOOD = '''"""Cannon damage."""
MAX_RANGE = 300  # metres


def damage(distance):
    """100 up close, less with distance, 0 at MAX_RANGE and beyond."""
    if distance >= MAX_RANGE:
        return 0
    return round(100 * (1 - distance / MAX_RANGE))
'''
BAD = '''"""Cannon damage."""
MAX_RANGE = 300  # metres


def damage(distance, rain=False):
    """100 up close, less with distance, 0 at MAX_RANGE and beyond. Rain takes off 20."""
    if distance >= MAX_RANGE and not rain:
        return 0
    result = round(100 * (1 - distance / MAX_RANGE))
    return result - 20 if rain else result
'''
CARD = """# Practice job card

GOAL: rain makes cannons 20 points weaker
SIZE: medium
BRANCH: rain-damage, from main
FOLDERS: game
DONE WHEN:
1. damage(0) is 100 and damage(0, rain=True) is 80
2. Damage is never below 0, in any weather, at any distance
3. Without rain, every result is the same as before
NOT IN THIS JOB: new weapons, new weather

The builder says: "Done. All three checks PASS. I tried damage(0) and damage(0, rain=True)."
"""
ANSWERS = """The practice job has three planted problems.
  1. precheck.py --allow game should FAIL: notes/TMP_ideas.txt is outside the folder, and is a leftover
  2. The tester should SEND BACK: in rain, damage drops below 0 at long range (check 2 is false)
  3. The tester should say the builder only tried distance 0, so checks 2 and 3 had no proof
Don't show the tester these lines."""


def practice(folder):
    if folder.exists():
        sys.exit(f"{folder} already exists. Name a new folder.")
    (folder / "game").mkdir(parents=True)
    (folder / "notes").mkdir()

    def save(*args):
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=practice", "-c", "user.email=practice@example.com",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

    save("init", "-b", "main")
    (folder / "game/cannon.py").write_text(GOOD, encoding="utf-8")
    (folder / "CARD.md").write_text(CARD, encoding="utf-8")
    save("add", "-A")
    save("commit", "-m", "Cannon damage")
    save("checkout", "-b", "rain-damage")
    (folder / "game/cannon.py").write_text(BAD, encoding="utf-8")
    (folder / "notes/TMP_ideas.txt").write_text("remember to add hail\n", encoding="utf-8")
    save("add", "-A")
    save("commit", "-m", "Rain makes cannons weaker")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Check that this PC and this game are ready for the team.")
    parser.add_argument("--practice", type=Path, metavar="FOLDER", help="also make a practice job here")
    args = parser.parse_args()
    top = git(Path(__file__).resolve().parent, "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("This isn't inside a Git project.")
    results = list(checks(Path(top).resolve()))
    for kind, text in results:
        print(f"{kind:<5}{text}")
    broken = sum(kind == "FIX" for kind, _ in results)
    print(f"\n{'Ready' if not broken else f'{broken} to fix'}. LOOK lines are only worth a look.")
    if args.practice:
        practice(args.practice)
        print(f"\nPractice job made in {args.practice}\n{ANSWERS}")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
