#!/usr/bin/env python3
"""Put the game team into a game, or update it.

    python install.py <game folder>            install or update
    python install.py <game folder> --check    show what would change, change nothing
    python install.py <game folder> --new      also add the starter files a brand-new game needs

Needs Python 3.9 or newer and nothing else. It never overwrites a file it didn't make,
or one of its own files that was edited inside the game. It lists those instead.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEAM = HERE / "team"
MANIFEST = ".team/manifest.json"
SEEDS = (".team/my-words.md", ".team/tools.md", ".team/scoreboard.md", "t3.json")  # made once, then they're the game's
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
    path.write_bytes(text.encode("utf-8"))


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
            "The game's own AGENTS.md wins where they differ. Report back to the Lead, not to Wyatt.")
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
            "", "The Lead picks with the steps in `.team/lead.md`. This table is only the first guess, for when the",
            "scoreboard has no winner yet and both sides have usage.", "",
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
    files[".team/run.cmd"] = read(TEAM / "run.cmd")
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


def agents_md(current):
    """AGENTS.md with our marked part added or refreshed. The rest stays as it is."""
    block = f"{BEGIN}\n{read(TEAM / 'shared' / 'agents-block.md').strip()}\n{END}"
    if current.count(BEGIN) != current.count(END) or current.count(BEGIN) > 1:
        sys.exit("AGENTS.md has a broken game-team section. Fix the begin/end markers first. Nothing was changed.")
    if BEGIN in current:
        start, end = current.index(BEGIN), current.index(END)
        if end < start:
            sys.exit("AGENTS.md has its game-team markers in the wrong order. Nothing was changed.")
        return current[:start] + block + current[end + len(END):]
    return (current.rstrip() + "\n\n" if current.strip() else "") + block + "\n"


def start(game, check=False):
    """Add the starter files a new game doesn't have yet. Returns the ones added."""
    added = []
    for path in sorted(p for p in STARTER.rglob("*") if p.is_file()):
        rel = path.relative_to(STARTER).as_posix()
        rel = RENAME.get(rel, rel)
        if not (game / rel).exists():
            added.append(rel)
            if not check:
                write(game / rel, read(path))
    return added


def install(game, check=False):
    """Returns {'added': [...], 'updated': [...], 'removed': [...], 'kept': [...]}."""
    result = {"added": [], "updated": [], "removed": [], "kept": []}
    manifest_path = game / MANIFEST
    old = json.loads(read(manifest_path))["files"] if manifest_path.exists() else {}
    files = build()

    # A skill the game already has, on either side, stays the only one with that name.
    own_skills = set()
    for rel in files:
        parts = rel.split("/")
        if "/skills/" in rel and (game / rel).exists() and rel not in old:
            if read(game / rel) != files[rel]:
                own_skills.add(parts[2])
                result["kept"].append(rel)

    new = {}
    for rel, text in files.items():
        parts, target = rel.split("/"), game / rel
        if "/skills/" in rel and parts[2] in own_skills:
            continue
        if rel in SEEDS:
            if not target.exists():
                result["added"].append(rel)
                if not check:
                    write(target, text)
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
        if not check:
            write(target, text)

    # Files an older version made that the team no longer has.
    for rel, known in old.items():
        if rel in new or rel in result["kept"]:
            continue
        target = game / rel
        if not target.resolve().is_relative_to(game.resolve()) or not target.is_file():
            continue
        if digest(read(target)) == known:
            result["removed"].append(rel)
            if not check:
                target.unlink()
                if not any(target.parent.iterdir()):
                    target.parent.rmdir()
        else:
            result["kept"].append(rel)

    agents = game / "AGENTS.md"
    before = read(agents) if agents.exists() else ""
    after = agents_md(before)
    if after != before:
        result["updated" if agents.exists() else "added"].append("AGENTS.md")
        if not check:
            write(agents, after)
    claude = game / "CLAUDE.md"
    if not claude.exists():
        result["added"].append("CLAUDE.md")
        if not check:
            write(claude, "Read AGENTS.md first.\n")

    if not check:
        version = read(HERE / "VERSION").strip()
        write(manifest_path, json.dumps({"version": version, "files": dict(sorted(new.items()))}, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description="Put the game team into a game, or update it.")
    parser.add_argument("game", type=Path, help="the game's folder")
    parser.add_argument("--check", action="store_true", help="only show what would change")
    parser.add_argument("--new", action="store_true", help="also add the starter files for a brand-new game")
    args = parser.parse_args()
    game = args.game.resolve()
    if not game.is_dir():
        sys.exit(f"There is no folder at {game}")
    if game == HERE:
        sys.exit("That's the team's own folder. Point it at a game.")
    if not (game / ".git").exists():
        sys.exit("That folder isn't a Git project, so changes couldn't be undone. Point it at the game's main folder.")

    started = start(game, args.check) if args.new else []
    result = install(game, args.check)
    result["added"] += [rel for rel in started if rel not in result["added"]]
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


if __name__ == "__main__":
    main()
