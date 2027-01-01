"""A new game, prepared in one go: launcher.py new asks, and what the game needs lies there afterwards. launcher.py check says later what is still open.

Everything comes from the one definition, launcher.json. Nothing here overwrites a file that is there already, and nothing goes to anybody else.
"""
import json
import re
import shutil
from pathlib import Path

from definition import BUILD, GAME_FILE, LETTERS, ROUND, WHOLE, Game, money, need, priced, read

KIT = Path(__file__).resolve().parent
PLAY = {"solo": (), "friends": ("host", "invite"), "server": ("server", "host", "invite")}
FIRST_PORT = 7777
SAVE = ' -Open="{slot}"'
NEWS = """# What's new, for the launcher. The newest at the bottom. A version starts with "== " and its build name, like == 20260131-154500-abc1234
# Then one line for each thing: Short name | what it is and how to see it
# A repaired bug starts with [fix]: [fix] Doors | They close again behind you
"""


def yes(value):
    return value if isinstance(value, bool) else str(value).strip().lower() in ("y", "yes", "true", "1")


def questions(guess, games, usual="free", currency="usd"):
    """(name of the answer, the question, what stands there when nobody says anything). In this order, and some only after others."""
    def together(so_far):
        return PLAY.get(so_far["play"], ())
    return [
        ("name", "What is the game called?", lambda _: guess["name"]),
        ("id", "Its short name for folders. Small letters and dashes. It never changes afterwards", lambda so_far: re.sub(r"[^a-z0-9]+", "-", so_far["name"].lower()).strip("-")[:40].strip("-") or guess["id"]),
        ("line", "One line under its name", lambda _: guess.get("line", "")),
        ("about", "What does one do in it? Two sentences, no spoilers", lambda _: guess.get("about", "")),
        *([("module", "The folder in Source with the game's code", lambda _: guess["module"])] if guess["engine"] == "unreal" else [("exe", "The program that starts it, like MyGame.exe", lambda so_far: re.sub(r"[^A-Za-z0-9]", "", so_far["name"]) + ".exe")]),
        ("play", "How is it played? solo, friends (one hosts, others join), or server (that, and a server that is always on)", lambda _: "solo"),
        ("most", "How many can play together at most?", lambda so_far: "8" if together(so_far) else None),
        ("reach", "Over which networks is it made to work? home, tailscale, internet", lambda so_far: "home" if together(so_far) else None),
        ("server", "What do players call the server?", lambda so_far: so_far["name"] + " Server" if "server" in together(so_far) else None),
        ("server_exe", "The server's program inside its finished build", lambda so_far: (f"{so_far['module']}/Binaries/Win64/{so_far['module']}Server-Win64-Shipping.exe" if so_far.get("module") else re.sub(r"[^A-Za-z0-9]", "", so_far["name"]) + "Server.exe") if "server" in together(so_far) else None),
        ("test_server", "A second server for your own Test versions, apart from the first? yes or no", lambda so_far: "yes" if "server" in together(so_far) else None),
        ("saves", "Can the launcher list its saves and open one? Only when the game keeps them as the checklist says. yes or no", lambda _: "no"),
        ("price", f"What does it cost, once? free, or an amount in {currency.upper()} like {'500' if currency in WHOLE | ROUND else '5'}", lambda _: usual),
    ]


def ask(guess, games, given, hear, say, cost="free", currency="usd"):
    """The answers, out of a file or typed. An empty line takes what stands there."""
    so_far = {}
    known = [name for name, _, _ in questions(guess, games, cost, currency)] + ["accent"]
    if given is not None:
        extra = sorted(set(given) - set(known))
        need(not extra, f"Nobody asked for {', '.join(extra)}. The answers are: {', '.join(known)}")
    for name, question, usual in questions(guess, games, cost, currency):
        stands = usual(so_far)
        if stands is None:
            need(given is None or name not in given, f"'{name}' doesn't fit a game that is played {so_far['play']}")
            continue
        if given is not None:
            so_far[name] = given.get(name, stands)
        else:
            say(f"{question}" + (f" [{stands}]" if stands else ""))
            so_far[name] = hear("> ").strip() or stands
        if name == "play":
            need(so_far["play"] in PLAY, "How it is played: solo, friends or server")
    if given and given.get("accent"):
        so_far["accent"] = given["accent"]
    return so_far


def ports(games, count):
    """The first ones no other server has, in a row."""
    taken = {port for one in games for port in one.get("ports", [])}
    start = FIRST_PORT
    while taken & set(range(start, start + count)):
        start += 10
    return list(range(start, start + count))


def definition(answers, guess, games, brand):
    found = {"format": 1, "id": answers["id"], "name": answers["name"], "line": answers["line"], "about": answers["about"], "accent": answers.get("accent") or guess["accent"], "engine": guess["engine"]}
    found.update({key: answers[key] for key in ("module", "exe") if key in answers})
    found.update({key: guess[key] for key in ("story", "picture") if key in guess})
    if yes(answers["saves"]):
        found["open"] = SAVE
    modes = PLAY[answers["play"]]
    if modes:
        reach = answers["reach"] if isinstance(answers["reach"], list) else re.split(r"[\s,]+", answers["reach"].strip())
        need(str(answers["most"]).isdigit(), "How many can play together is a number")
        found["multiplayer"] = {**{one: True for one in modes}, "most": int(answers["most"]), "reach": reach}
    if "server" in modes:
        trial = yes(answers["test_server"])
        free = ports(games, 4 if trial else 2)
        found["server"] = {"exe": answers["server_exe"], "port": free[0], "asking": free[1], "name": answers["server"]}
        if trial:
            found["server"]["test"] = {"port": free[2], "asking": free[3]}
    found["price"] = priced(answers["price"], brand.price["currency"])
    return found


def checklist(game, brand):
    """Only what this game really needs, in the order one does it. Each line can be ticked in the file."""
    ways = game.modes
    lines = [f"# {game.name}: from new to playable", "", f"Made by `launcher.py new`. Everything the launcher knows about this game is in `{GAME_FILE}`. `launcher.py check` says what is still open.", "",
             "## Pictures", "| What | Where | How |", "|---|---|---|",
             "| Background | `launcher/background.jpg` | JPG, 16:9, best 2560 by 1440. The left third stays calm, the list of games fades into it |",
             "| Logo | `launcher/logo.png` | PNG, square, best 128 by 128, see-through around it. Without one the launcher shows the first letter |", "",
             "## In the game",
             "- [ ] It keeps everything it saves in the folder the launcher gives it with `" + game.words + "`, never beside the program. Test and Official get two folders",
             "- [ ] It closes politely and saves first when it is asked to",
             "- [ ] It shows its own version on the title"]
    if game.open:
        lines += ["- [ ] Saves the launcher can list: `Saved/SaveGames/<slot>.json`. Near the top, one tab in: `\"format\"`, `\"savedAt\"` (UTC), `\"title\"`, and in saves the game makes by itself `\"home\"`, the slot they belong to. A picture `<slot>.jpg` beside it, if you like. The game's own safety copies don't show when they are called `<slot>-kept-2` or `auto-before-something`",
                  "- [ ] `-Open=\"<slot>\"` goes straight into that save. A name it doesn't know leads to the menu, never to a new empty save"]
    if "host" in ways:
        lines += ["- [ ] `-HostPrivate` opens the page to host. The game makes the code, `LauncherLink.h` has the format",
                  f"- [ ] `-JoinInvite` reads `servers/{game.id}-invite.txt`, deletes it, joins. No title, no second question"]
    if "server" in ways:
        lines += ["- [ ] `-JoinServer` goes straight to the server in the launcher's file, no second list of servers",
                  "- [ ] `-LauncherServer=\"<file>\"` names another file than the usual one. Only your own Test versions get it. Never let it fall back to the Official server",
                  "- [ ] The server does what TOGETHER.md in the launcher folder says: the answer on the asking port, `server.txt`, `friends.txt`, `close.txt`, its diary"]
    if brand.locked or game.price["amount"]:
        lines += ["- [ ] `LauncherMayStart()` is asked first, before any save is opened. When it says no: one polite sentence, then close",
                  "- [ ] `LauncherEdition.h` is in `.gitignore`"]
    apart = game.test_server and game.test_server["exe"] != game.test_exe
    lines += ["", "## The first Test version", "1. Build the game." + (f" And its server: `{game.test_server['exe']}` is a program of its own, with its own finished build." if apart else ""),
              "2. `.team/run.cmd launcher.py test <folder of the finished build>" + (" --server <folder of the server's finished build>" if apart else "") + "`. It shows up in your launcher." + (" Without `--server` the Test server keeps the version it has, and yours can't join it." if apart else ""), "3. Install it, save something, send a second version, press Play. The save is still there.", ""]
    if "server" in ways:
        lines += ["## The server", "1. `launcher.py keeper` makes its folder. Copy it to the server and start `keeper.py`.", *(["2. `launcher.py keeper --test` makes the Test server's folder. Beside the other one, never in it."] if game.test_server else []),
                  f"{3 if game.test_server else 2}. `launcher.py server --name ... --address ... --asking ...` tells the players' launchers its name." + (" With `--test` your own PCs hear of the Test server." if game.test_server else ""), ""]
    if ways:
        lines += ["## Before anybody hears that it can be played together", "Two PCs, two launchers, the real build. The list to try is at the end of TOGETHER.md. Switch off in `" + GAME_FILE + "` what doesn't work yet, then its button is gone.", ""]
    if game.price["amount"]:
        lines += ["## Selling", f"It is written down as {money(game.price)}, once. **Nothing is sold by that.** Your own server and Stripe come first, and switching on real money is a step of its own (SERVER.md).",
                  "", "**Rather on itch.io?** Then it needs no Stripe: SERVER.md, \"Selling on itch.io\".",
                  *([] if brand.locked else ["", "**Your games are open to everybody now, so this one can't come out as Official:** it would be there for free. Either `launcher.py setup --service ... --access locked` with your own server, or a price of 0 in `" + GAME_FILE + "`."]), ""]
    beside = " --server <folder of the server's finished build>" if "server" in ways and game.server["exe"] != game.exe else ""
    lines += ["## Official", f"Only when you say so for this one version: `.team/run.cmd launcher.py official <folder> --number 1.0{beside}`. Until then nobody else hears of the game."]
    return "\n".join(lines) + "\n"


def prepared(folder, game, brand, found):
    """[(place, its text or a file to copy)], in the order they are made."""
    out = [(GAME_FILE, json.dumps(found, ensure_ascii=False, indent=2) + "\n"), ("whats-new.txt", NEWS), ("launcher/CHECKLIST.md", checklist(game, brand))]
    if game.engine == "unreal":
        source = f"Source/{game.module}/"
        if game.modes:
            out.append((source + "LauncherLink.h", KIT / "game/LauncherLink.h"))
        if brand.locked or game.price["amount"]:
            out += [(source + name, KIT / "game" / name) for name in ("LauncherGate.h", "LauncherGate.cpp")]
    return out


def make(mine, options, guess, add, say, hear=input):
    folder, games = options.game, mine.games()
    need(folder.is_dir(), f"There is no folder {folder}")
    need(not (folder / GAME_FILE).exists(), f"{folder.name} has a {GAME_FILE} already. Change that one, and launcher.py check says what is open")
    guess = guess(folder)
    answers = ask(guess, games, read(options.given) if options.given else None, hear, say, money(mine.brand.price).split()[0], mine.brand.price["currency"])
    found = definition(answers, guess, games, mine.brand)
    if "multiplayer" in found:
        taken = {one.get("letter") for one in games}
        found["multiplayer"]["letter"] = next((one for one in found["name"].upper() + LETTERS if one in LETTERS and one not in taken), "")
    need(found["id"] not in [one["id"] for one in games], f"Your launcher has a game with the short name {found['id']} already. Take another one")
    game = Game(found, mine.brand)
    game.fits(games)
    todo = prepared(folder, game, mine.brand, found)
    say(f"\n{game.name}: " + ("Solo" if not game.modes else f"up to {game.most} together, " + ("with a server" if game.server else "one of them hosts")) + (f", {money(game.price)} once" if game.price["amount"] else ", free")
        + (f". Ports {', '.join(map(str, game.ports))}" if game.ports else ""))
    for name, _ in todo:
        say(("  is there, stays:  " if (folder / name).exists() else "  would make:  " if options.check else "  made:  ") + name)
    if options.check:
        return say("Nothing was changed")
    for name, what in todo:
        to = folder / name
        if to.exists():
            continue
        to.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(what, Path):
            shutil.copyfile(what, to)
        else:
            to.write_bytes(what.encode("utf-8"))
    if (folder / "Source").is_dir() or game.engine == "unreal":
        ignore = folder / ".gitignore"
        text = ignore.read_text(encoding="utf-8") if ignore.is_file() else ""
        if "LauncherEdition.h" not in text:
            ignore.write_text(text + ("\n" if text and not text.endswith("\n") else "") + "LauncherEdition.h\n", encoding="utf-8")
    add(mine, options)
    if game.price["amount"] and not mine.brand.locked:
        say(f"It costs {money(game.price)}, but your games are open to everybody. It can't come out as Official before you have your own server and --access locked, or make it free")
    say("Its first Test version makes it show up in your launcher. What is left to do stands in launcher/CHECKLIST.md")


def code_of(folder):
    """The game's own source as one text. The files it got from the launcher don't count."""
    parts = []
    for file in sorted((folder / "Source").rglob("*")) if (folder / "Source").is_dir() else []:
        if file.suffix in (".cpp", ".h", ".cs") and not file.name.startswith("Launcher") and file.stat().st_size < 1 << 20:
            parts.append(file.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def state(mine, folder, game, places):
    """[(done?, what, how to get there)]. done None: nobody can tell from here."""
    out, code, unreal = [], code_of(folder), game.engine == "unreal"
    here = lambda name: (folder / name).is_file()
    listed = any(one["id"] == game.id for one in mine.games())
    out += [(True, f"{GAME_FILE} is right and fits beside your other games", ""), (listed, "It is in your launcher", "launcher.py add"),
            (bool(game.line), "The line under the name", f"'line' in {GAME_FILE}"), (bool(game.about), "About this game", f"'about' in {GAME_FILE}"),
            (bool(game.picture), "Background", "launcher/background.jpg"), (bool(game.logo), "Logo", "launcher/logo.png")]
    news = (folder / "whats-new.txt").read_text(encoding="utf-8-sig").splitlines() if here("whats-new.txt") else []
    out.append((any(re.match(r"== " + BUILD.pattern, line.strip()) for line in news), "What's new has a version in it", "whats-new.txt"))
    words = [("-HostPrivate", "host"), ("-JoinInvite", "invite"), ("-JoinServer", "server")]
    for word, mode in words:
        if mode in game.modes:
            out.append(((word[1:] in code) if unreal and code else None, f"The game listens to {word}", "TOGETHER.md"))
    if game.open:
        out.append((("Open=" in code) if unreal and code else None, "The game opens a save with -Open", "launcher/CHECKLIST.md"))
    if mine.brand.locked or game.price["amount"]:
        out.append((("LauncherMayStart" in code) if unreal and code else None, "The start check is asked before anything opens", "LauncherGate.h"))
    for name, right, how in places(game):
        out.append((right, name, how))
    if game.modes:
        out.append((None, "Played with two PCs", "the list at the end of TOGETHER.md"))
    return out


def ready(mine, options, fetched, places, say):
    game = fetched(mine, options.game, None, True)
    found = state(mine, options.game, game, places)
    for right, what, how in found:
        say(f"  {'✓' if right else '?' if right is None else '○'} {what}" + ("" if right else f"  ({how})"))
    left, unsure = sum(one[0] is False for one in found), sum(one[0] is None for one in found)
    say(f"{game.name}: " + ("nothing is open" if not left else f"{left} open") + (f", {unsure} only you can tell" if unsure else ""))
    return game
