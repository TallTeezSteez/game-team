#!/usr/bin/env python3
"""What of this game exists only on this PC, and a second copy of it. Looks only, unless you add --copy.

    .team/run.cmd second_copy.py          list it
    .team/run.cmd second_copy.py --copy   copy what's new or changed to the "Second copy" folder in .team/my-team.md

GitHub already holds what's committed and pushed. This finds the rest, in every work copy of the game on this PC: saved steps that
weren't pushed, changed and new files, and editable art that Git was told to ignore. "Also copy" on the settings page adds folders
from outside the game, like filmed movements. Not looked at: Saved, Intermediate and other output, and links.
It never deletes. A file that is about to be replaced moves to "older" in the second copy first. ".second-copy.json" there remembers
what was copied. The list goes by size and date. --copy also reads every file on both sides, so no change and no damage is missed.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import time
from collections import namedtuple
from pathlib import Path

sys.dont_write_bytecode = True
import my_team  # noqa: E402
import precheck  # noqa: E402
import tidy  # noqa: E402
import worklog  # noqa: E402
from cleanup import SKIP, git, is_link, nice, walk  # noqa: E402

ART = {".blend", ".fbx", ".glb", ".gltf", ".obj", ".usd", ".usdc", ".usda", ".usdz", ".abc", ".spp", ".sbs", ".sbsar", ".ztl", ".zpr",
       ".psd", ".kra", ".xcf", ".clip", ".svg", ".exr", ".hdr", ".tga", ".tif", ".tiff", ".wav", ".flac", ".aif", ".aiff", ".rpp", ".flp",
       ".mp4", ".mov", ".mkv", ".uasset", ".umap", ".docx", ".md"}
# Keys and sign-ins stay home. Rather one file too many left out, and named in the list, than one key copied.
KEYS = re.compile(r"(?i)^[._](env|npmrc|yarnrc|pypirc|netrc|pgpass|my\.cnf|git-credentials|htpasswd|dockercfg|s3cfg|boto|vault)"
                  r"|^id_(rsa|dsa|ed25519|ecdsa)|\.(pem|key|p8|pfx|p12|ppk|keystore|jks|kdbx|gpg|asc|ovpn)$")
KEY_FOLDERS = {".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker", ".gcloud"}
# Only in names that aren't art: a secret door is fine. "keys.json" and "ApiKey.txt", not "keyframes.json" or "monkey.txt"
WORDS = re.compile(r"(?i)secret|passw|credential|token|service.?account|(api|access|private|signing|auth).?keys?|(?<![a-z])keys?(?![a-z])")
# Keys that show by themselves. Every repeat in here has an end or can't start twice, so a long file takes no longer than its length
INSIDE = re.compile(precheck.SECRET.pattern + r"|_authToken\s{0,9}=|\bglpat-[\w-]{16}|\bxox[a-z]-[\w-]{10}|\bAIza[\w-]{30}"
                    r"|(?i:\bbearer[ \t]{1,9}[\w.~+/-]{12})|://[^\s/:@\"'<>]{0,64}:[^\s/@\"'<>$({]{1,128}@"
                    r"|(?i:[\"']auth[\"']\s{0,9}:\s{0,9}[\"'][\w+/=]{8})")
# "api_key": "...", ClientSecret=..., password: ... The value is looked at by gives_away()
NAMED = re.compile(r"(?i)(?P<word>(?:(?:api|access|auth|signing|client)[ _-]?|(?:secret|private|encryption|license)[_-]?)(?:keys?|tokens?|secrets?)|passw(?:or)?d|passphrase"
                   r"|credentials?|(?P<weak>token|secret))(?:[_-]?\d{1,4}|[_-](?:prod|live|dev|test|main|value|id))?"
                   r"(?:\\?[\"'`]|\*\*)?(?:\s{0,9}[:=]\s{0,9}(?:\*\*[ \t]{0,3})?[\[(]?\s{0,9}|>|[\"']?\s{1,9}value\s{0,3}=\s{0,3})")
# What isn't a key yet: a place where one is filled in, or nothing
EMPTY = re.compile(r"(?i)\$\{\{.*\}\}|\$\{[^{}]*\}|\{\{.*\}\}|\{[\w.]*\}|<[^<>]*>|%\w+%|\*+|\.{3}|null|none|nil|true|false|yes|no|undefined|~|[{\[(]*|")
CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp", ".inl", ".java", ".kt", ".go", ".rs", ".lua",
        ".rb", ".php", ".swift", ".gd", ".ps1", ".psm1", ".usf", ".ush", ".hlsl", ".glsl", ".css", ".html"}
PROSE = {".md", ".txt", ".rst"}
Found = namedtuple("Found", "path place bytes when")  # place: where it goes in the second copy. when: as exact as the disk has it
LOOK_IN = 8 << 20  # a settings file is never bigger
RECORD = ".second-copy.json"  # a name of our own. Anything else that has it is left alone


def short(text):
    return re.sub(r"[^\w.-]+", "-", text).strip("-.") or "pc"


def label(folder):
    """The folder's name and a bit of its full place, so two folders with one name don't end up in each other."""
    return f"{short(folder.name)}-{hashlib.sha256(str(folder).encode('utf-8', 'replace')).hexdigest()[:6]}"


def unpushed(root, copies):
    """[(branch or work copy, number of saved steps GitHub doesn't have, as far as this PC knows)]."""
    names = [(name, name) for name in git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()]
    names += [(f"{copy.name}, no branch", git(copy, "rev-parse", "HEAD").strip()) for copy in copies
              if not git(copy, "symbolic-ref", "-q", "HEAD").strip()]
    counted = [(name, git(root, "rev-list", "--count", commit, "--not", "--remotes", "--").strip()) for name, commit in names if commit]
    return [(name, int(number)) for name, number in counted if number.isdigit() and int(number)]


def private(path, size):
    """May it hold a key or password? By its name, any folder it lies in, and for a small file that isn't art by what's in it."""
    if KEYS.search(path.name) or KEY_FOLDERS & {part.lower() for part in path.parent.parts}:
        return True
    if path.suffix.lower() in ART - {".md", ".docx"}:
        return False
    if WORDS.search(path.name):
        return True
    return size <= LOOK_IN and gives_away(path.read_bytes().decode("utf-8", "replace").replace("\0", ""), path.suffix.lower())


def gives_away(text, kind=""):
    """Is there a key or password in this text? kind: the file's ending. In code only what stands in quotes, or alone on its line, is one."""
    if INSIDE.search(text):
        return True
    for hit in NAMED.finditer(text):
        rest = text[hit.end():hit.end() + 400]
        quoted = re.match(r"""\\?(["'`])((?:(?!\\?\1).){0,398})""", rest, re.S)
        weak = hit["weak"] and not re.search(r"[A-Za-z0-9][_-]?$", text[max(0, hit.start() - 2):hit.start()])  # just "token", not "myToken"
        if quoted:
            value = quoted[2].strip()
            if not EMPTY.fullmatch(value) and not (weak and re.search(r"\s", value)):  # "secret": "The well is deep" is a story
                return True
            continue
        if re.search(r"[\r\n]", hit[0]):  # nothing on its own line
            continue
        number = re.match(r"\d+(?=\s{0,99}(?:[,;}\])<\"'*`#/\r\n]|$))", rest)
        if number:  # a key can be all digits. "secretKeys": 3 and "token": 12 are counted things
            many, word = len(number[0]), hit["word"].lower()
            if word.startswith("pass") and kind not in CODE or many >= (6 if hit["weak"] or word.endswith("s") else 4 if kind in CODE else 2):
                return True
            continue
        value = re.split(r"[\r\n]|<|[ \t][#;]|[,;}\])]*[ \t]*(?:[\r\n]|$)", rest, maxsplit=1)[0].strip().strip("*`").strip()
        if EMPTY.fullmatch(value):
            continue
        if kind in CODE:  # Token = ReadToken() only looks it up
            before = text[max(0, hit.start() - 200):hit.start()]
            alone = re.fullmatch(r"[ \t]*(?:export[ \t]+)?[\w.-]*", re.split(r"[\r\n]", before)[-1])
            if alone and re.fullmatch(r"[\w+/=-]{16,}", value) and re.search(r"\d", value):
                return True
        elif kind in PROSE:
            if not re.search(r"\s", value) and len(value) > 3 and (not hit["weak"] or re.search(r"\d", value)):
                return True
        elif not (weak and re.search(r"\s", value)):
            return True
    return False


def add(found, left, path, place):
    try:
        if is_link(path) or not path.is_file():
            return
        info = path.stat()
        if private(path, info.st_size):
            left.append(path)
            return
        found.append(Found(path, place, info.st_size, info.st_mtime_ns))
    except OSError:
        left.append(path)


def files(root, extra):
    """(files only this PC has, files left out because they may hold a key or can't be read, extra folders that aren't here)."""
    found, left, gone, main = [], [], [], tidy.copies(root) or [root]
    for copy in main:
        base, names = label(copy), set()
        for ask in (("diff", "--name-only", "-z", "HEAD"), ("ls-files", "-o", "--exclude-standard", "-z")):
            names |= {name for name in git(copy, *ask).split("\0") if name}
        names = {name for name in names if not set(Path(name).parts[:-1]) & SKIP}
        known = set(git(copy, "ls-files", "-z").split("\0"))
        for path in walk(copy):
            name = path.relative_to(copy).as_posix()
            if path.suffix.lower() in ART and name not in known and not any(part.startswith(".") for part in Path(name).parts):
                names.add(name)
        for name in sorted(names):
            add(found, left, copy / name, f"{base}/{name}")
    for folder in extra:
        if not folder.is_dir():
            gone.append(folder)
            continue
        for path in walk(folder):
            add(found, left, path, f"{label(folder)}/{path.relative_to(folder).as_posix()}")
    return found, left, gone


def straight(path, second):
    """Does this place really lie in the second copy? A link or Windows junction on the way would lead somewhere else."""
    real = os.path.join(os.path.realpath(second), path.relative_to(second))
    return os.path.normcase(os.path.realpath(path)) == os.path.normcase(real)


def record(top):
    """{place: [size, date, fingerprint]} of what was copied and read back. Empty when it's missing or damaged: then the files are compared."""
    try:
        kept = json.loads((top / RECORD).read_text(encoding="utf-8"))
        return {place: line for place, line in kept["second copy"].items() if isinstance(line, list) and len(line) == 3}
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return {}


def same(item, top, kept, sure=False):
    """Is this file in the second copy as it is now? sure: read it, don't go by its size and date."""
    target, line = top / item.place, kept.get(item.place)
    try:
        if not straight(target, top.parent.parent) or target.stat().st_size != item.bytes:
            return False
        if line and not sure:
            return line[:2] == [item.bytes, item.when]
        mine = fingerprint(item.path)
        if fingerprint(target) != mine:  # read it again: a disk can damage a file without changing its size or date
            return False
        kept[item.place] = [item.bytes, item.when, mine]
        return True
    except OSError:
        return False


def fingerprint(path):
    told = hashlib.sha256()
    with path.open("rb") as file:
        for part in iter(lambda: file.read(1 << 20), b""):
            told.update(part)
    return told.hexdigest()


def send(item, top, stamp, kept):
    """Copy one file, read it back, and only then put it in place. What was there moves to 'older'."""
    target, older, second = top / item.place, top / "older" / stamp / item.place, top.parent.parent
    if not straight(target, second) or not straight(older, second):
        raise OSError(f"a link in the second copy leads somewhere else, near {target}. Nothing was written there")
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, half = tempfile.mkstemp(prefix=".copying-", dir=target.parent)  # a name nothing else has
    os.close(handle)
    half = Path(half)
    try:
        shutil.copy2(item.path, half)
        now, mark = item.path.stat(), fingerprint(item.path)
        if (now.st_size, now.st_mtime_ns) != (item.bytes, item.when) or fingerprint(half) != mark:
            raise OSError("it changed while it was copied. Run this again when the program that uses it is closed")
        if target.exists():
            older.parent.mkdir(parents=True, exist_ok=True)
            os.replace(target, older)
        os.replace(half, target)
        kept[item.place] = [item.bytes, item.when, mark]
    finally:
        half.unlink(missing_ok=True)


def own(file):
    """Did this script write that record? Nothing else may be replaced."""
    try:
        return list(json.loads(file.read_text(encoding="utf-8"))) == ["second copy"]
    except (OSError, ValueError, TypeError):
        return False


def remember(top, kept):
    """Without a record the next run compares the files themselves, so it is never worth replacing a file that isn't ours."""
    if not kept or not straight(top / RECORD, top.parent.parent) or os.path.lexists(top / RECORD) and not own(top / RECORD):
        return
    handle, new = tempfile.mkstemp(prefix=".copying-", dir=top)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump({"second copy": kept}, file)
    os.replace(new, top / RECORD)


def place_for(root, value, extra):
    """(folder of this game and PC in the second copy, '') or (None, why not)."""
    if value.lower() == "none":
        return None, "No second copy is set. Name a folder on another disk or the home server under 'Second copy' in .team/my-team.md"
    second = Path(value).expanduser()
    if not second.is_absolute() or not second.is_dir():
        return None, f"Can't reach the second copy: {value}. Is the disk or home server on?"
    second = second.resolve()
    for ours in [*(tidy.copies(root) or [root]), *extra]:
        ours = ours.resolve()
        if second == ours or ours in second.parents or second in ours.parents:
            return None, f"The second copy can't be inside {ours}, or around it"
    game = next((p.stem for p in sorted(root.glob("*.uproject"))), root.name)
    return second / short(game) / short(platform.node()), ""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--copy", action="store_true", help="copy what's new or changed")
    args = parser.parse_args()
    top = git(Path.cwd(), "rev-parse", "--show-toplevel").strip()
    if not top:
        sys.exit("Run this inside the game's folder.")
    root = Path(top).resolve()
    copies = tidy.copies(root) or [root]
    values, _ = my_team.read(root)
    named = values["Also copy"]
    extra = [] if named.lower() == "none" else [Path(part.strip()).expanduser() for part in named.split(",") if part.strip()]
    found, left, gone = files(root, extra)
    target, why = place_for(root, values["Second copy"], [folder for folder in extra if folder.is_dir()])
    kept = record(target) if target else {}
    waiting = [item for item in found if not (target and same(item, target, kept, args.copy))]

    print(f"ONLY ON THIS PC, as far as it knows ({len(copies)} work {'copy' if len(copies) == 1 else 'copies'})\n")
    steps = unpushed(root, copies)
    print("Saved steps that aren't on GitHub. Push them, that's their second copy:")
    print("\n".join(f"  {name}: {number}" for name, number in steps) or "  None.")
    if steps:
        print("  (A branch that was merged in one piece also shows here. Nothing is lost then.)")
    stashes = len(git(root, "stash", "list").splitlines())
    if stashes:
        print(f"  Put aside with git stash: {stashes}")
    print(f"\nFiles GitHub doesn't have: {len(found)}, {nice(sum(item.bytes for item in found))}")
    print(f"Without a second copy: {len(waiting)}, {nice(sum(item.bytes for item in waiting))}")
    for item in sorted(waiting, key=lambda item: -item.bytes)[:15]:
        print(f"  {nice(item.bytes):>8}  {item.path}")
    if len(waiting) > 15:
        print(f"  and {len(waiting) - 15} smaller ones")
    if left:
        print(f"\nLeft out, may hold a key or can't be read: {', '.join(str(path) for path in left[:10])}"
              + (f" and {len(left) - 10} more" if len(left) > 10 else ""))
    for folder in gone:
        print(f"\nNot on this PC: {folder}, from 'Also copy'")
    if why:
        print(f"\n{why}")
    if not args.copy:
        if target and waiting:
            print("\nNothing was copied. Add --copy to do it.")
        return
    if not target:
        sys.exit(1)
    if root.stat().st_dev == target.parent.parent.stat().st_dev:
        print("\nCareful: the second copy is on the same disk. If the disk breaks, both are gone.")
    if shutil.disk_usage(target.parent.parent).free < sum(item.bytes for item in waiting) * 1.05:
        sys.exit("\nNot enough room in the second copy. Nothing was copied.")
    begun, stamp, bad = time.time(), time.strftime("%Y%m%d-%H%M%S"), []
    while (target / "older" / stamp).exists():  # twice in one second
        stamp += "x"
    try:
        for item in waiting:
            try:
                send(item, target, stamp, kept)
            except OSError as problem:
                bad.append(f"{item.path}: {problem}")
    finally:
        if target.is_dir():
            remember(target, kept)
    worklog.note("second copy", not bad, time.time() - begun, root, bad[:1])
    print(f"\nCopied and read back: {len(waiting) - len(bad)} files to {target}")
    if bad:
        print("Not copied:\n" + "\n".join(f"  {line}" for line in bad[:15]))
        sys.exit(1)


if __name__ == "__main__":
    main()
