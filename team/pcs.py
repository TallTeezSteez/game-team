#!/usr/bin/env python3
"""The owner's computers: which ones build, which one they're using, and what each can do. As many as they have.

    .team/run.cmd pcs.py                          show them all
    .team/run.cmd pcs.py --add "Gaming PC"        put this PC on the list, or refresh what it can do. The first is the main one
    .team/run.cmd pcs.py --pause                  the owner needs this PC. Add a name for another one: --pause "Gaming PC"
    .team/run.cmd pcs.py --go --until 05:00       it may build, until then. Without --until: until they say pause
    .team/run.cmd pcs.py --off "Old PC"           not for building at all
    .team/run.cmd pcs.py --stay                   keep saying "this PC is on" while the window is open

For the chats: --check says go or stop (it exits with 3), --stopped tells the owner all work here is saved and closed,
--linked "Gaming PC" --until 2026-01-31 writes down how long T3 Code's link to it lasts.
More: --add NAME --main makes it the main one, --jobs N its share of the jobs, --page owner/repo one list for several games,
--remove NAME takes it off. How it works is in .team/pcs.md.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
import board  # noqa: E402
import my_team  # noqa: E402
from cleanup import git, nice  # noqa: E402

PART = "PCs"
COLUMNS = ["PC", "Part", "The owner says", "Jobs at once", "T3 Code link"]
PAGE = board.Page("PCS |", "Which computers build, and when", "pcs.py", (PART,), {PART: COLUMNS}, "--add on each PC")
HOME = Path.home() / ".game-pc"  # this PC's name, where the list is, and a file for each job under way here. Never in Git
# Only words that say nothing of it runs here any more. "Ready to compile" or "waiting for the build" keeps this PC busy.
RESTING = re.compile(r"(?i)(ready([.!]?$| for (the )?(lead|owner|check|review|batch|train)\b)|waiting (for|on) (the )?(lead|owner|check|review|answer)\b"
                     r"|(sent|in play|delivered|parked|paused|on hold|stopped|nothing started)\b)")
CARD = re.compile(r"<!-- pc (\{.*\}) -->")
SEEN = timedelta(minutes=25)
EVERY = 600  # seconds between check-ins
LAST_START, WRAP = timedelta(minutes=30), timedelta(minutes=15)
REST = "the rest"
TIME = "%Y-%m-%d %H:%M %z"


def now():
    return datetime.now().astimezone()


def me():
    """This PC as {name, page}, or None when it isn't on a list."""
    try:
        note = json.loads((HOME / "pc.json").read_text(encoding="utf-8"))
        if note["name"] and re.fullmatch(r"[\w.-]+/[\w.-]+", note["page"]):
            return note
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError):
        pass
    sys.exit(f"Can't read {HOME / 'pc.json'}. Put this PC on the list again with --add")


def listed_here():
    """This PC as the list knows it, or None, also when its own note can't be read."""
    try:
        return me()
    except SystemExit:
        return None


def job_file(root, title):
    return HOME / "jobs" / (hashlib.sha256(f"{Path(root).name}\n{board.key(title)}".encode()).hexdigest()[:16] + ".json")


def jobs():
    """What is under way on this PC, over all games: [(file, {game, title})]. One file each, so chats never write over one another."""
    found = []
    for path in sorted((HOME / "jobs").glob("*.json")):
        try:
            found.append((path, json.loads(path.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            found.append((path, {"game": "?", "title": "a job I can't read"}))
    return found


def mark(root, title, stands=""):
    """A job started, moved on or came to rest on this PC. The list hears about it."""
    if not me():
        return
    path = job_file(game_of(root), title)
    if RESTING.match(stands):
        path.unlink(missing_ok=True)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"game": game_of(root).name, "title": title[:120]}), encoding="utf-8")
    tick(root, now_=True)


def game_of(root):
    """The game's own folder, also from one of its work copies."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(common).parent if common else Path(root)


@contextmanager
def at(page):
    """Everything board.py does goes to this page, in this repo, until the end of the block."""
    before, repo, find_page = board.PAGE, os.environ.get("GH_REPO"), board.find

    def heard_too(root):
        """Whoever reads the list, for whatever reason: what it says about this PC counts from now on, also when GitHub is away next."""
        found, pc = find_page(root), listed_here()
        if pc and pc["page"] == page:
            row = found and row_of(found["body"], pc["name"])
            keep(pc["name"], row[2] if row else None)
        return found

    board.PAGE, board.find = PAGE, heard_too
    os.environ["GH_REPO"] = page
    try:
        yield
    finally:
        board.PAGE, board.find = before, find_page
        os.environ.pop("GH_REPO") if repo is None else os.environ.update(GH_REPO=repo)


# What the owner said

def rows(text):
    return [(i, row) for i, row in board.table(text, PART) if len(row) == len(COLUMNS)]


def row_of(text, name):
    return next((row for _, row in rows(text) if board.key(row[0]) == board.key(name)), None)


def find(text, name):
    hits = [hit for hit in rows(text) if board.key(hit[1][0]) == board.key(name)]
    return hits[0] if hits else sys.exit(f"'{name}' isn't on the list. That has: {', '.join(row[0] for _, row in rows(text)) or 'nothing'}")


def order(says, moment=None):
    """(go, pause or off, when it ends or None). Anything unclear means pause: it's their PC."""
    says = says.strip()
    if says in ("go", "pause", "off"):
        return says, None
    try:
        end = datetime.strptime(says.removeprefix("go until "), TIME) if says.startswith("go until ") else None
    except ValueError:
        end = None
    return ("go", end) if end and end > (moment or now()) else ("pause", end)


def clock(words, moment=None):
    """'05:00', '5am' or '2026-01-31 05:00' as a time to come."""
    moment = moment or now()
    try:
        return datetime.strptime(words, "%Y-%m-%d %H:%M").astimezone()
    except ValueError:
        pass
    found = re.fullmatch(r"(\d{1,2})(?::(\d\d))?\s*([ap]m)?", words.strip().lower())
    hour, minute = (int(found.group(1)), int(found.group(2) or 0)) if found else (99, 0)
    half = found and found.group(3)
    if half and 1 <= hour <= 12:
        hour = hour % 12 + (12 if half == "pm" else 0)
    elif half or found and not found.group(2):
        hour = 99
    if hour > 23 or minute > 59:
        sys.exit(f"'{words}' isn't a time. Like 05:00, 5am or 2026-01-31 05:00")
    end = moment.replace(tzinfo=None, hour=hour, minute=minute, second=0, microsecond=0)
    return (end if end > moment.replace(tzinfo=None) else end + timedelta(days=1)).astimezone()


def say(name, says):
    """A change to the page: what the owner says about this PC."""
    def how(text):
        line, row = find(text, name)
        lines = text.split("\n")
        lines[line] = board.row_text([*row[:2], says, *row[3:]])
        return "\n".join(lines)
    return how


def put(text, name, main=False, jobs=None):
    """The page with this PC on it. A PC that is there keeps what isn't given."""
    there, lines = rows(text), text.split("\n")
    old = next((hit for hit in there if board.key(hit[1][0]) == board.key(name)), None)
    first = next((hit for hit in there if hit[1][1] == "main"), None)
    main = main or not first or bool(old and first and old[0] == first[0])
    share = jobs or (old[1][3] if old and (old[1][1] == "main") == main else None)
    row = [old[1][0] if old else name, "main" if main else "helper", old[1][2] if old else "go" if main else "pause",
           REST if main else share or "1", old[1][4] if old else "-"]
    if main and first and (not old or first[0] != old[0]):  # there is one main PC
        lines[first[0]] = board.row_text([first[1][0], "helper", first[1][2], "1", first[1][4]])
    if old:
        lines[old[0]] = board.row_text(row)
    else:
        _, start, end = board.span(text, PART)
        lines.insert(max(i for i in range(start, end) if lines[i].strip().startswith("|")) + 1, board.row_text(row))
    return "\n".join(lines)


# What each PC says about itself: one comment each, so PCs never write over one another

def graphics():
    try:
        run = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=10)
        name, memory = run.stdout.strip().splitlines()[0].rsplit(",", 1)
        return f"{name.replace('NVIDIA', '').replace('GeForce', '').strip()}, {round(int(memory) / 1024)} GB"
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError):
        return ""


def tools(root):
    """What this PC can do, as {what: value}. Versions and sizes only, no folders."""
    import check_setup
    found = {"System": {"Darwin": "Mac"}.get(platform.system(), platform.system())}
    for name in ("Unreal", "Blender"):
        path = check_setup.find_program(name)
        if path:
            number = re.search(r"(?:UE_|Blender )(\d+(?:\.\d+)*)", str(path))
            found[name] = number.group(1) if number else "yes"
    if graphics():
        found["Graphics"] = graphics()
    found["Free disk"] = nice(shutil.disk_usage(root).free)
    return found


def cards(root, number):
    """{PC: (comment, what it says)}. Only from people who may write in this repo."""
    found = {}
    for page in range(1, 11):
        try:
            listed = json.loads(board.gh(root, "api", f"repos/{{owner}}/{{repo}}/issues/{number}/comments?per_page=100&page={page}"))
        except ValueError:
            sys.exit("GitHub's answer was cut short. Try again in a minute.")
        for comment in listed:
            match = CARD.search(comment.get("body") or "")
            if not match or comment.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
                continue
            try:
                card = json.loads(match.group(1))
                card["seen"] = datetime.strptime(card["seen"], TIME)
                found[board.key(card["name"])] = (comment["id"], card)
            except (ValueError, KeyError, TypeError):
                continue
        if len(listed) < 100:
            break
    return found


def check_in(root, fresh=False):
    """This PC says it's on, and what it's working on."""
    pc = me()
    with at(pc["page"]):
        number = board.need(root)["number"]
        comment, card = cards(root, number).get(board.key(pc["name"]), (None, {}))
        card = {"name": pc["name"], "seen": f"{now():{TIME}}", "jobs": [f"{what['game']}: {what['title']}" for _, what in jobs()][:12],
                "has": tools(root) if fresh or not card.get("has") else card["has"], "chat": board.chat_link() or card.get("chat", "")}
        data = json.dumps(card, ensure_ascii=False).replace("-->", "")
        doing = "".join(f"\n- {title}" for title in card["jobs"]) or "\nNothing under way."
        has = ", ".join(f"{what} {value}" for what, value in card["has"].items())
        body = f"**{pc['name']}** was on at {card['seen']}.\n{doing}\n\n{has}\n\n<!-- pc {data} -->\n"
        where = f"repos/{{owner}}/{{repo}}/issues/comments/{comment}" if comment else f"repos/{{owner}}/{{repo}}/issues/{number}/comments"
        board.gh(root, "api", "-X", "PATCH" if comment else "POST", where, "-F", "body=@-", text=body)
    (HOME / "seen").touch()


# For the other scripts. A PC that isn't on a list works as always

def heard(root, pc):
    """What the owner says about this PC, and '' or why that's an older answer. None: it isn't on the list any more."""
    try:
        with at(pc["page"]):
            page = board.find(root)
    except SystemExit as problem:  # GitHub is away: for an hour it goes by what the list said last
        return last(pc["name"]), str(problem)
    row = page and row_of(page["body"], pc["name"])
    return row[2] if row else None, ""


def keep(name, says):
    """The newest answer about this PC, for when GitHub is away. None: there is none any more."""
    if says is None:
        (HOME / "says").unlink(missing_ok=True)
    else:
        (HOME / "says").write_text(json.dumps([board.key(name), says]), encoding="utf-8")


def last(name):
    """'pause' unless this very PC heard something else within the hour."""
    try:
        if 0 <= time.time() - (HOME / "says").stat().st_mtime + 5 <= 3600:
            who, says = json.loads((HOME / "says").read_text(encoding="utf-8"))
            return says if who == board.key(name) and isinstance(says, str) else "pause"
    except (OSError, ValueError, TypeError):
        pass
    return "pause"


def stop(root, new=False):
    """Why nothing may start on this PC now, or ''. new: a whole new job, which needs half an hour. Not sure means stop."""
    try:
        pc = me()
    except SystemExit as problem:
        return str(problem)
    if not pc:
        return ""
    cell, problem = heard(root, pc)
    if cell is None:
        return (f"{pc['name']} isn't on the list of PCs any more. Put it back with pcs.py --add \"{pc['name']}\", "
                f"or delete {HOME / 'pc.json'} if this PC works without a list.")
    if problem:
        print(f"LOOK  Couldn't read the list of PCs, going by what it said last ({cell}): {problem}")
    says, end = order(cell)
    if says == "off":
        return f"{pc['name']} is off the build list."
    if says == "pause":
        return f"The owner is using {pc['name']}." if not end else f"The time for {pc['name']} was up at {end:%H:%M}."
    if end and end - now() < (LAST_START if new else WRAP):
        return f"{pc['name']} goes back to the owner at {end:%H:%M}. {'Start no new job.' if new else 'Wrap up now.'}"
    return ""


def tick(root, now_=False):
    """Check in now and then while the team works. Never stops the work it's called from."""
    try:
        seen = HOME / "seen"
        if me() and (now_ or not seen.is_file() or time.time() - seen.stat().st_mtime > EVERY):
            check_in(root)
    except (SystemExit, OSError) as problem:
        print(f"LOOK  This PC couldn't check in: {problem}")


def stopped(root):
    """Everything here is saved, released and closed. Refuses while a job is still this PC's."""
    text = board.need(root)["body"]
    for path, what in jobs():
        if what["game"] == game_of(root).name and not any(board.key(row[0])[:120] == board.key(what["title"]) for _, row in board.table(text, "Doing now")):
            path.unlink()  # finished, or it has another name now
    left = [f"{what['game']}: {what['title']}" for _, what in jobs()]
    check_in(root)
    if left:
        sys.exit("Not stopped yet. Still this PC's:\n" + "\n".join(f"  {title}" for title in left)
                 + "\nSave and release each one from its game's folder with board.py --update (\"Wrap up\" in team-second-pc).")
    print(f"{me()['name']} has nothing under way. Everything is saved and released.")


# Looking

def state(row, card, moment=None):
    """(one word, what it means) for a PC. savepoint/boards.mjs says the same: change both."""
    moment = moment or now()
    says, end = order(row[2], moment)
    seen, busy = card.get("seen"), bool(card.get("jobs"))
    on = bool(seen) and moment - seen < SEEN
    last = f"Last seen {seen.astimezone():%a %H:%M}" if seen else "Never seen"
    if says == "off":
        return "Off", "Not for building"
    if says == "pause":
        if busy:
            return ("Saving", "Putting its work away") if on else ("Look", f"{last}, and it never said its work is saved")
        return "Yours", "Paused. Nothing from the team runs here"
    till = f" until {end.astimezone():%a %H:%M}" if end else ""
    if on:
        return ("Working", f"{len(card['jobs'])} under way{till}") if busy else ("Ready", f"May build{till}")
    return "Offline", f"{last}. Is it awake, with T3 Code open?"


def link(cell, moment=None):
    """Days left on T3 Code's link to a PC, or None."""
    found = re.fullmatch(r"until (\d{4}-\d\d-\d\d)", cell)
    return (datetime.strptime(found.group(1), "%Y-%m-%d").date() - (moment or now()).date()).days if found else None


def shares(text, known, limit):
    """{PC: how many jobs at once}. The main PC gets what the helpers leave."""
    listed = [row for _, row in rows(text)]
    out = {}
    for row in listed:
        active = order(row[2])[0] == "go" or known.get(board.key(row[0]), (0, {}))[1].get("jobs")
        out[row[0]] = int(row[3]) if active and row[3].isdigit() else 0
    used = sum(out.values())
    for row in listed:
        if row[3] == REST and order(row[2])[0] == "go":
            out[row[0]] = max(0, limit - used)
    return out


def lines(root):
    """The whole list as lines for people."""
    page = board.need(root)
    known, limit, listed = cards(root, page["number"]), int(my_team.read(root)[0]["Jobs at once"]), rows(page["body"])
    share, versions = shares(page["body"], known, limit), {}
    for _, row in listed:
        card = known.get(board.key(row[0]), (0, {}))[1]
        word, why = state(row, card)
        yield f"{row[0]} ({row[1]}): {word.upper()}. {why}. {share[row[0]]} of {limit} jobs"
        for title in card.get("jobs") or []:
            yield f"    - {title}"
        if card.get("has"):
            yield "    " + ", ".join(f"{what} {value}" for what, value in card["has"].items())
            for name in ("Unreal", "Blender"):
                versions.setdefault(name, set()).add(card["has"].get(name, "missing"))
        days = link(row[4])
        if days is not None:
            yield f"    T3 Code link: {f'{days} days left' if days > 0 else 'over'}" + ("" if days > 5 else ". LOOK: renew it with a new pairing code")
        elif row[1] != "main":
            yield "    T3 Code link: none written down, so the Lead can't start work there by itself"
    if sum(share.values()) > limit:
        yield f"LOOK  The helpers' shares are more than the {limit} jobs at once together"
    for name, found in versions.items():
        if len(found) > 1:
            yield f"LOOK  {name} isn't the same everywhere: {', '.join(sorted(found))}. Never save the game's files with another version"
    if not listed:
        yield "No PC yet. On each one: .team/run.cmd pcs.py --add \"NAME\""
    yield page["url"]


def brief(root):
    """For the end of the board: one line per PC, or nothing when this PC isn't on a list."""
    pc = me()
    if not pc:
        return []
    with at(pc["page"]):
        page = board.need(root)
        known = cards(root, page["number"])
        return [f"{row[0]}: {'. '.join(state(row, known.get(board.key(row[0]), (0, {}))[1]))}" for _, row in rows(page["body"])]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group()
    for flag in ("pause", "go", "off"):
        what.add_argument(f"--{flag}", nargs="?", const="", metavar="PC")
    for flag in ("add", "remove", "linked"):
        what.add_argument(f"--{flag}", metavar="PC")
    for flag in ("here", "stay", "stopped", "check"):
        what.add_argument(f"--{flag}", action="store_true")
    parser.add_argument("--until", metavar="TIME")
    parser.add_argument("--main", action="store_true")
    parser.add_argument("--jobs", type=int, choices=range(1, 12), metavar="N")
    parser.add_argument("--page", metavar="OWNER/REPO")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or sys.exit("Run this inside a game's folder."))
    pc = me()
    if args.add is not None:
        return join(root, args, pc)
    if args.check:
        why = stop(root)
        print(f"STOP  {why} Follow \"Wrap up\" in team-second-pc." if why else "GO")
        tick(root)
        sys.exit(3 if why else 0)
    if not pc and (args.here or args.stay or args.stopped or "" in (args.pause, args.go, args.off)):
        sys.exit("This PC isn't on the list yet. Run: .team/run.cmd pcs.py --add \"NAME\"")
    page = args.page or (pc["page"] if pc else board.ask_gh(root, "repo", "view", "--json", "nameWithOwner")["nameWithOwner"])
    if args.stopped:
        return stopped(root)
    if args.here:
        check_in(root, fresh=True)
        print("Checked in.")
        return None
    if args.stay:
        print(f"{pc['name']} says it's on every {EVERY // 60} minutes. Close this window to end that.")
        while True:
            tick(root)
            time.sleep(60)
    by = pc["name"] if pc else "The owner's computer"
    with at(page):
        for word in ("pause", "go", "off"):
            name = getattr(args, word)
            if name is None:
                continue
            name = name or pc["name"]
            says = word if not args.until or word != "go" else f"go until {clock(args.until):{TIME}}"
            here = pc and board.key(pc["name"]) == board.key(name)
            # A pause or an off always wins. A go stops when the owner said something else at the same moment.
            try:
                board.change(root, by, say(name, says), (lambda text: find(text, name)[1][2]) if word == "go" else None)
            except BaseException:
                if here:  # it didn't get through. A pause counts here all the same, and so does the no to a new go
                    keep(name, word if word != "go" else "pause")
                raise
            if here:
                keep(name, says)
            card = cards(root, board.need(root)["number"]).get(board.key(name), (0, {}))[1]
            if word == "go":
                print(f"{name} may build{says.removeprefix('go')}. Now tell the Lead, so it sends work there. Leave it awake, with T3 Code open.")
            elif card.get("jobs"):
                print(f"Paused. {name} still has work open. Its chat stops at its next step. Faster: say \"wrap up\" there.\n"
                      f"{card.get('chat') or ''}\nIt's yours when this list says YOURS.".replace("\n\n", "\n"))
            else:
                print(f"{name} is yours. Nothing from the team runs there.")
            return None
        if args.linked:
            if not re.fullmatch(r"\d{4}-\d\d-\d\d", args.until or ""):
                parser.error("add --until with the day the link ends, like 2026-01-31")
            return board.change(root, by, lambda text: linked(text, args.linked, args.until))
        if args.remove:
            if cards(root, board.need(root)["number"]).get(board.key(args.remove), (0, {}))[1].get("jobs"):
                sys.exit(f"{args.remove} still has work open. Pause it first and wait until its work is saved.")
            board.change(root, by, lambda text: without(text, args.remove))
            if pc and board.key(pc["name"]) == board.key(args.remove):
                (HOME / "pc.json").unlink()
                keep(pc["name"], None)
            return None
        for line in lines(root):
            print(line)
    return None


def linked(text, name, day):
    line, row = find(text, name)
    all_of = text.split("\n")
    all_of[line] = board.row_text([*row[:4], f"until {day}"])
    return "\n".join(all_of)


def without(text, name):
    line, row = find(text, name)
    if row[1] == "main" and len(rows(text)) > 1:
        sys.exit(f"{row[0]} is the main PC. Make another one the main one first: on that PC, --add NAME --main")
    all_of = text.split("\n")
    del all_of[line]
    return "\n".join(all_of)


def join(root, args, pc):
    name = " ".join(args.add.split())
    if not re.fullmatch(r"[^\W_][\w .'-]{0,29}", name):
        sys.exit("Give it a short plain name, like \"Gaming PC\"")
    if pc and board.key(pc["name"]) != board.key(name):
        sys.exit(f"This PC is on the list as {pc['name']}. To rename it: --remove \"{pc['name']}\", then --add \"{name}\"")
    if args.page and not re.fullmatch(r"[\w.-]+/[\w.-]+", args.page):
        sys.exit("--page is a GitHub project, like owner/repo")
    repo = board.ask_gh(root, "repo", "view", *([args.page] if args.page else [pc["page"]] if pc else []), "--json", "nameWithOwner,isPrivate")
    page = repo["nameWithOwner"]
    if not repo["isPrivate"]:
        print("LOOK  That project is public, so anyone can see this list. Use --page with a private one")
    with at(page):
        there = board.find(root)
        if not there:
            try:
                board.new(root)
            except SystemExit as problem:  # made, but not pinned: GitHub pins three at most
                if not board.find(root):
                    raise
                print(f"LOOK  {problem}")
        elif not pc and board.key(name) in cards(root, there["number"]):
            print(f"LOOK  {name} was on this list already. If that's another PC, stop and give this one its own name")
        board.change(root, name, lambda text: put(text, name, args.main, str(args.jobs) if args.jobs else None))
    HOME.mkdir(exist_ok=True)
    keep(name, None)  # what was said about it under an older name or list doesn't count any more
    (HOME / "pc.json").write_text(json.dumps({"name": name, "page": page}), encoding="utf-8")
    check_in(root, fresh=True)
    with at(page):
        for line in lines(root):
            print(line)
    print("This PC is on the list. Leave --stay running, or the button \"Keep this PC on the list\", so it shows as on.")


if __name__ == "__main__":
    main()
