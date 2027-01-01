#!/usr/bin/env python3
"""Put the game team into a game, or update it.

    python install.py <game folder>            install or update
    python install.py <game folder> --check    show what would change, change nothing
    python install.py <game folder> --new      add starter files, a GitHub board and optional private launcher entry

Needs Python 3.9 or newer and nothing else. It never overwrites a file it didn't make,
or one of its own files that was edited inside the game. It lists those instead.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEAM = HERE / "team"
MANIFEST = ".team/manifest.json"
SEEDS = (".team/my-words.md", ".team/tools.md", ".team/lessons.md", ".team/my-team.md", "t3.json")  # made once, then they're the game's
STARTER = HERE / "starter"
RENAME = {"gitignore.txt": ".gitignore", "gitattributes.txt": ".gitattributes"}
BEGIN = "<!-- game-team:begin -->"
END = "<!-- game-team:end -->"
FIRST = {"claude": "Claude", "codex": "Codex", "either": "either", "local": "local draft", "other": "the other side"}
CONFIG_NOTE = "Made by the game-team repo. Change it there, not here."


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".cmd":
        text = text.replace("\n", "\r\n")
    path.write_bytes(text.encode("utf-8"))


def checked_path(game, rel):
    """Reject redirected paths, including Windows junctions on Python 3.9."""
    target = game
    for part in rel.split("/"):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", part) or part in (".", ".."):
            sys.exit(f"Invalid team path: {rel}")
        target = target / part
        try:
            info = target.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            sys.exit(f"Team path goes through a link: {rel}")
        if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
            sys.exit(f"Team file has multiple links: {rel}")
    if target.exists() and not target.is_file():
        sys.exit(f"Expected a file at {rel}")
    return target


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def claude_agent(role, level):
    lines = ["---", f"name: {role['name']}", f"description: {json.dumps(role['description'])}",
             f"model: {level['claude']['model']}"]
    if level["claude"]["effort"]:
        lines.append(f"effort: {level['claude']['effort']}")
    blocked = ["Agent"] if role["edits"] else ["Agent", "Write", "Edit", "NotebookEdit"]
    lines += [f"disallowedTools: {', '.join(blocked)}", "---", "", instructions(role), ""]
    return "\n".join(lines)


def codex_agent(role, level):
    return "\n".join([
        f"# {CONFIG_NOTE}",
        f"name = {json.dumps(role['name'].replace('-', '_'))}",
        f"description = {json.dumps(role['description'])}",
        f"model = {json.dumps(level['codex']['model'])}",
        f"model_reasoning_effort = {json.dumps(level['codex']['effort'])}",
        f"developer_instructions = {json.dumps(instructions(role))}",
        "",
    ])


def instructions(role):
    text = (f"First read `.team/roles/{role['name']}.md` and `.team/rules.md`, then follow them. "
            "The game's own AGENTS.md wins where they differ. Report back to the Lead, not to the owner.")
    if not role["edits"]:
        text += " Read and look only: don't change any file."
    return text


def models_page(roster):
    def cell(side):
        return side["model"] + (f", {side['effort']} effort" if side["effort"] else "")

    out = ["# Which model does what", "", CONFIG_NOTE, "",
           "| Level | Use it for | Claude | Codex |", "|---|---|---|---|"]
    for name, level in roster["levels"].items():
        out.append(f"| {name} | {level['use_for']} | {cell(level['claude'])} | {cell(level['codex'])} |")
    out += ["| free | First drafts, lists, names, shortening logs | local model | local model |",
            "", "The Lead picks with the steps in `.team/lead.md`. This table is the first guess, for when both",
            "sides have usage.", "",
            "| Role | Level | First try | Why |", "|---|---|---|---|",
            "| lead | best | either | Whichever has usage; the repo holds the memory |"]
    out += [f"| {r['name']} | {r['level']} | {FIRST[r['first']]} | {r['why']} |" for r in roster["roles"]]
    out += ["",
            "- One failed try: same model with high effort. Still failing: one level up, or the other side. Say so.",
            "- The step-by-step part of a best-level job (placing, importing, renaming) drops to standard.",
            "- The local model never edits code or Unreal files, and never runs on a PC where Unreal is open.",
            "- If a model name stops working, change it once in `team/roster.json` in the game-team repo.", ""]
    return "\n".join(out)


def build():
    """Every file the team puts in a game: {path: text}."""
    roster = json.loads(read(TEAM / "roster.json"))
    files = {}
    for path in sorted((TEAM / "shared").glob("*.md")):
        if path.name != "agents-block.md":
            files[f".team/{path.name}"] = read(path)
    files[".team/models.md"] = models_page(roster)
    for path in sorted(TEAM.glob("*.py")):
        files[f".team/{path.name}"] = read(path)
    for name in ("run.cmd", "run.sh"):
        files[f".team/{name}"] = read(TEAM / name)
    for name in ("package.json", "package-lock.json", "check.cjs", ".gitignore"):
        files[f".team/art-check/{name}"] = read(TEAM / "art-check" / name)
    files["t3.json"] = read(TEAM / "t3.json")
    for role in roster["roles"]:
        level = roster["levels"][role["level"]]
        files[f".team/roles/{role['name']}.md"] = read(TEAM / "roles" / f"{role['name']}.md")
        files[f".claude/agents/{role['name']}.md"] = claude_agent(role, level)
        files[f".codex/agents/{role['name']}.toml"] = codex_agent(role, level)
    for path in sorted((TEAM / "skills").glob("*/SKILL.md")):
        for side in (".claude", ".agents"):
            files[f"{side}/skills/{path.parent.name}/SKILL.md"] = read(path)
    return files


def agents_md(current, overrides=()):
    """AGENTS.md with our marked part added or refreshed. The rest stays as it is."""
    block = f"{BEGIN}\n{read(TEAM / 'shared' / 'agents-block.md').strip()}\n"
    for path in sorted(overrides):
        block += f"- Both providers use this game's `{path.split('/')[2]}` from `{path}`.\n"
    block += END
    if current.count(BEGIN) != current.count(END) or current.count(BEGIN) > 1:
        sys.exit("AGENTS.md has a broken game-team section. Fix the begin/end markers first. Nothing was changed.")
    if BEGIN in current:
        start, end = current.index(BEGIN), current.index(END)
        if end < start:
            sys.exit("AGENTS.md has its game-team markers in the wrong order. Nothing was changed.")
        return current[:start] + block + current[end + len(END):]
    return current + ("\n\n" if current else "") + block + "\n"


def starter_files(game):
    added = {}
    for path in sorted(p for p in STARTER.rglob("*") if p.is_file()):
        rel = path.relative_to(STARTER).as_posix()
        rel = RENAME.get(rel, rel)
        if not checked_path(game, rel).exists():
            added[rel] = read(path)
    return added


def start(game, check=False):
    added = starter_files(game)
    if not check:
        for rel, text in added.items():
            write(game / rel, text)
    return list(added)


def install(game, check=False, fresh=False):
    """Returns {'added': [...], 'updated': [...], 'removed': [...], 'kept': [...]}."""
    result = {"added": [], "updated": [], "removed": [], "kept": []}
    manifest_path = checked_path(game, MANIFEST)
    old = json.loads(read(manifest_path))["files"] if manifest_path.exists() else {}
    files = build()
    pending = starter_files(game) if fresh else {}
    agents = checked_path(game, "AGENTS.md")
    before = read(agents) if agents.exists() else pending.get("AGENTS.md", "")
    # A game-owned skill stays in place. Point both clients at a one-sided override.
    own_skills = {}
    for rel in files:
        checked_path(game, rel)
        if "/skills/" in rel and (game / rel).exists() and rel not in old:
            if read(game / rel) != files[rel]:
                own_skills.setdefault(rel.split("/")[2], []).append(rel)
                result["kept"].append(rel)
    after = agents_md(before, [v[0] for v in own_skills.values() if len(v) == 1])
    if after != before:
        pending["AGENTS.md"] = after
        if agents.exists():
            result["updated"].append("AGENTS.md")
    if not checked_path(game, "CLAUDE.md").exists():
        pending["CLAUDE.md"] = "Read AGENTS.md first.\n"
    result["added"].extend(rel for rel in pending if not (game / rel).exists())
    new = {}
    for rel, text in files.items():
        parts, target = rel.split("/"), game / rel
        if "/skills/" in rel and parts[2] in own_skills:
            continue
        if rel in SEEDS:
            if not target.exists():
                result["added"].append(rel)
                pending[rel] = text
            continue
        if not target.exists():
            result["added"].append(rel)
        else:
            current = read(target)
            if current == text:
                new[rel] = digest(text)
                continue
            if rel not in old or digest(current) != old[rel]:
                result["kept"].append(rel)
                if rel in old:
                    new[rel] = old[rel]
                continue
            result["updated"].append(rel)
        new[rel] = digest(text)
        pending[rel] = text

    # Files an older version made that the team no longer has.
    for rel, known in old.items():
        if rel in new or rel in result["kept"] or rel in files:
            continue
        if not re.fullmatch(r"(?:\.team/art-check/(?:package(?:-lock)?\.json|check\.cjs|\.gitignore)|"
                            r"\.team/(?:roles/)?[\w-]+\.(?:md|py|cmd|sh)|\.claude/agents/[\w-]+\.md|"
                            r"\.codex/agents/[\w-]+\.toml|\.(?:claude|agents)/skills/[\w-]+/SKILL\.md)", rel):
            sys.exit(f"Unexpected file in team manifest: {rel}")
        target = checked_path(game, rel)
        if not target.is_file():
            continue
        if digest(read(target)) == known:
            result["removed"].append(rel)
        else:
            result["kept"].append(rel)

    if not check:
        version = read(HERE / "VERSION").strip()
        for rel, text in pending.items():
            write(game / rel, text)
        for rel in result["removed"]:
            target = game / rel
            target.unlink()
            if not any(target.parent.iterdir()):
                target.parent.rmdir()
        write(manifest_path, json.dumps({"version": version, "files": dict(sorted(new.items()))}, indent=2) + "\n")
    return result


def connect_game(game, kept):
    """Run only after --new has finished writing the local files. Either setup can wait."""
    def run(name, action):
        retry = f"Run python .team/{name} {action} in the game to retry."
        if f".team/{name}" in kept or (name == "board.py" and any(
                path.startswith(".team/") and path.endswith((".py", "/board.md")) for path in kept)):
            print(f"Skipped {name} because the game has its own team files. {retry}")
            return
        try:
            subprocess.run([sys.executable, "-B", f".team/{name}", action], cwd=game, check=True, timeout=120,
                           stdin=subprocess.DEVNULL, env=dict(os.environ, GH_PROMPT_DISABLED="1"))
        except (OSError, subprocess.SubprocessError):
            print(f"Left {name} for later. {retry}")

    run("board.py", "--ensure")
    note = Path(os.environ.get("LAUNCHER_NOTE") or Path.home() / ".game-launcher")
    if not note.is_file():
        return
    try:
        config = json.loads(note.read_text(encoding="utf-8-sig"))
        if not isinstance(config, dict) or config.get("autoAdd") is not True:
            return
        # The bundled launcher prepares its game files together in 'new'. An early
        # partial launcher.json would block that step. Other tools can list a bare game.
        if config.get("needsDefinition") and not (game / "launcher.json").is_file():
            print("The launcher will add this game during launcher.py new or its first Test build.")
            return
        tool = config.get("tool")
        if not isinstance(tool, str) or not Path(tool).is_absolute() or not Path(tool).is_file():
            print("The launcher tool is missing. Run launcher setup and try --new again.")
            return
    except (OSError, ValueError):
        print("Could not read the launcher settings. Run launcher setup and try --new again.")
        return
    run("launcher.py", "add")


def main():
    parser = argparse.ArgumentParser(description="Put the game team into a game, or update it.")
    parser.add_argument("game", type=Path, help="the game's folder")
    parser.add_argument("--check", action="store_true", help="only show what would change")
    parser.add_argument("--new", action="store_true", help="add starter files, GitHub board and optional private launcher entry")
    args = parser.parse_args()
    game = args.game.resolve()
    if not game.is_dir():
        sys.exit(f"There is no folder at {game}")
    if game == HERE:
        sys.exit("That's the team's own folder. Point it at a game.")
    if not (game / ".git").exists():
        sys.exit("That folder isn't a Git project, so changes couldn't be undone. Point it at the game's main folder.")

    result = install(game, args.check, args.new)
    print("Nothing was changed. This is what would happen:" if args.check else "Done.")
    labels = {"added": "New", "updated": "Updated", "removed": "Removed (no longer used)",
              "kept": "Left alone (the game has its own version)"}
    for key, label in labels.items():
        if result[key]:
            print(f"\n{label}: {len(result[key])}")
            for rel in sorted(set(result[key])):
                print(f"  {rel}")
    if not any(result.values()):
        print("Already up to date.")
    if args.new and not args.check:
        connect_game(game, result["kept"])


if __name__ == "__main__":
    main()
