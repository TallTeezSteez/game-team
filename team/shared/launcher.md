# One launcher for every game

The owner has one launcher that holds all their games. A new game goes into it. **Never build a game its own launcher, updater or download page.**

## Find it first
1. The game's `AGENTS.md`, the line "Launcher" under PCs.
2. `.team/run.cmd launcher.py list`. If it answers, use that connection. Check `.team/run.cmd launcher.py --help` for the commands it supports. An existing launcher's own instructions still apply.
3. No answer? Look for a folder ending in `-launcher` beside the game, then for such a repo in the same GitHub account: `gh repo list <account> --limit 200 --json name,visibility`. A launcher **of its own** from before: write its repo name on that line, clone it beside the game, read its `AGENTS.md` and `README.md`. **Those pages win over this one**, and don't set up a second launcher beside it.
4. None at all? Offer the team's launcher in one sentence. After a yes, on the owner's Windows PC, in the game-team repo:
   `python launcher/launcher.py setup --name "<their name for it>"`. It asks for nothing else and builds the program. `launcher/README.md` there explains the rest: more PCs, friends, buying.

## Two versions of every game
| | Test | Official |
|---|---|---|
| Who gets it | The owner's own PCs | Friends and family |
| How it travels | Over the home network | Over the internet, from the launcher's public download repo |
| When | Every quick build, by itself | Only when the owner says so for this version, like "push it to friends" |
| Build | Development, with F10 | Shipping, without test tools, logs or debug files |
| Checked | It starts | The whole batch check in `.team/builds.md` |

"Push it" alone can mean either: ask. A yes covers that one version. Before asking, say what's new, what wasn't tested and who gets it.

The launcher's program can be public while its source stays private. Friends need the download, never the source. Changing who can see a repo is the owner's own click.

## Add a new game
Do this at the very start, before there is much of a game. Then the launcher, saves, updates and playing together are planned from day one, and the team only builds the game.
1. **Prepare it:** `.team/run.cmd launcher.py new`. Ask the owner only what you can't know: the name, one line about it, alone or together, what it costs. Put the answers in a file and use `--from <file>`, `--check` shows what it would make. It writes `launcher.json`, the code files the game needs and **`launcher/CHECKLIST.md`, the list for exactly this game**. Work that list off, and commit all of it. A game that is older than this command: leave its `launcher.json`, go on with `launcher.py check`.
2. **Build it,** then `.team/run.cmd launcher.py test <folder of the finished build>`. It shows up in the open launcher within seconds. Look at it on the play PC: it installs, starts, and after a second version the saves are still there. Until the owner has seen it there, it isn't done.
3. **See what's open:** `.team/run.cmd launcher.py check`. ✓ is done, ○ is open, ? only a person can tell. Pictures go in `launcher/background.jpg` (16:9) and `launcher/logo.png` (square), the story in `launcher.json`, two short paragraphs without spoilers.
4. **Make it part of the quick build:** the game's own build command ends with the line from step 1. Then nobody has to think of it again. Write both commands in the game's `AGENTS.md`.
5. **Playing together?** Fill in `multiplayer` only for what was tried with two PCs. `launcher/TOGETHER.md` in the game-team repo has the words, the codes and the list to try.
6. **Official** only when the owner says so: `.team/run.cmd launcher.py official <folder> --number 1.0`. Players hear of the game with that first one.

**It says "Nothing was sent"?** A file in the build looks private. Take it out of the build. `--fine <file>` only after the owner saw what's in it and said yes. **Another price** is a step of its own, on the owner's word: change it in `launcher.json`, then `.team/run.cmd launcher.py price`. No version and no new look changes it.

What's new comes from `whats-new.txt` in the game: a line `== <build name>`, then `Short name | what it is and how to see it`. A repaired bug starts with `[fix]`, and the launcher lists those apart.

**Money** is off until the owner has a server and says so. A price in `launcher.json` sells nothing by itself, and without the owner's own server a game with a price can't come out as Official. Never set up Stripe, a server or an open port on your own, and never type a key for them.

## Test servers
A game with a dedicated server can have a second one for Test versions, with its own world, ports and code. `launcher.py keeper --test` makes its folder, `launcher.py server --test --name ... --address ... --asking ...` tells the owner's PCs. When the server is a program of its own, build it with each Test version and send both: `launcher.py test <game> --server <server>`. Never point a Test version at the Official server, and never copy a world between them.

## Make it theirs
Background, color, a line of news and website buttons: the owner does it in the launcher, Settings > Make it yours, or tells you and you use `.team/run.cmd launcher.py look --help`. Without `--everybody` only their own PCs see it. `--everybody` goes to every friend: only on the owner's word, each time.

## What the game has to do
- **Saves outside the game's folder,** where the launcher says, so an update can never touch them. Test and official versions keep separate saves. A game with a folder of its own needs a second one for Test: `saves` in `launcher.json` names both.
- **Close politely** when asked, saving first. The launcher swaps versions only while the game is closed.
- **Say what PC it needs:** `docs/pc-needs.md`, so the launcher can tell a player before the download how it will run (`.team/pc-check.md`).
- **Know its own version** and show it on the title, in Settings and in every report.
- **What's new:** one plain line for each new thing, "Short name | what it is and how to see it".
- **Playing together** uses the launcher's names, order and codes, the same in every game (`launcher/TOGETHER.md` in the game-team repo). A player never sees or types an address, a port or a password. Codes never go on a command line.
- **Ignore words it doesn't know** from a newer or older launcher.

## The owner's admin page
Who may play which game, codes for each person, taking access away, what's running and what people wrote all belong in the launcher. Don't build that into a game. A game only asks "may this person in?" and, for the moderator tools in `.team/dev-menu.md`, "is this a moderator?". The server checks the answer, never the player's own PC.

Codes, keys and names of friends never go in a repo, a board, a card or a chat. What the launcher or a game sends about players has to be on its privacy page first.
