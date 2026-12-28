# One launcher for every game

The owner has one launcher that holds all their games. A new game goes into it. **Never build a game its own launcher, updater or download page.**

## Find it first
1. The game's `AGENTS.md`, the line "Launcher" under PCs.
2. No line? Look for a folder ending in `-launcher` beside the game, then for such a repo in the same GitHub account as the game: `gh repo list <account> --limit 200 --json name,visibility`.
3. Found it: write its repo name on that line, clone it beside the game, and read its `AGENTS.md`, `README.md` and, for playing together, `FRIENDS.md` if it has one. **Those pages win over this one.** They have the exact commands and words.
4. Nothing found, or more than one? Ask the owner which one. No launcher at all: `share_build.py` and a zip are enough until there's a second game or a first friend. Then suggest one launcher for everything, as its own repo and its own job.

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
Do it with the first quick build, so the owner's play PC gets the game from day one.
1. In the launcher's list of games, add what its README asks for: an id (lowercase with dashes, the repo's name), name, one line, colour, title face, picture, the path of the `.exe`, and how to start it. The id never changes afterwards.
2. Make the game do what the launcher counts on (below).
3. Send a test version. Check on the play PC that it shows up, installs, starts, and that an update keeps the saves.
4. Write the game's test and official commands in its `AGENTS.md`.
5. A game stays out of the friends' list until the owner releases a first official version.

## What the game has to do
- **Saves outside the game's folder,** where the launcher says, so an update can never touch them. Test and official versions keep separate saves.
- **Close politely** when asked, saving first. The launcher swaps versions only while the game is closed.
- **Say what PC it needs:** `docs/pc-needs.md`, so the launcher can tell a player before the download how it will run (`.team/pc-check.md`).
- **Know its own version** and show it on the title, in Settings and in every report.
- **What's new:** one plain line for each new thing, "Short name | what it is and how to see it".
- **Playing together** uses the launcher's names, order and codes, the same in every game. A player never sees or types an address, a port or a password. Codes never go on a command line.
- **Ignore words it doesn't know** from a newer or older launcher.

## The owner's admin page
Who may play which game, codes for each person, taking access away, what's running and what people wrote all belong in the launcher. Don't build that into a game. A game only asks "may this person in?" and, for the moderator tools in `.team/dev-menu.md`, "is this a moderator?". The server checks the answer, never the player's own PC.

Codes, keys and names of friends never go in a repo, a board, a card or a chat. What the launcher or a game sends about players has to be on its privacy page first.
