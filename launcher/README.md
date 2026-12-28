# Your own launcher

One Windows program with all your games in it. You build a game, it shows up in your launcher. You build a second one, that shows up too. Nobody looks for files, and it always has the newest version.

| It has | |
|---|---|
| Library | Every game with its picture, story, what's new, size, Play, uninstall, and back to your saves |
| Updates | Only what changed is downloaded. A broken download goes on, damaged files are repaired, and the last version stays until the new one is ready |
| Test and Official | Test versions reach your own PCs by themselves. Official ones go out only when you say so |
| Saves | Outside the game, copied before each update, and a button to go back to an older copy |
| Play together | Join your server, host a private game, join a friend with a code. No addresses, no ports, no passwords |
| For you only | Who plays, who may play what, a code for each person, what they wrote, free copies, Test for a friend |
| Buying | One price for each game, paid with Stripe, or free. Off until you switch it on |

## Make it yours, once

On a Windows PC, with this repo and Python:
```
python launcher/launcher.py setup --name "River Games Launcher"
```
It makes a folder `my-launcher` beside this repo and builds the program. Open it once, it installs itself. The folder is **yours**: `brand.json` (name, colour, addresses) and an `icon.png` if you put one in. Keep it in a **private** repo of your own. This repo never knows about it, and an update of this repo never changes it.

More PCs? Give setup a folder that all of them can open: `--builds "\\server\share\builds"`. On every other PC the same line without a name: it finds your launcher there. All of them can build and send, and a Test version shows up on each within seconds.

## Your background, color and buttons
In the launcher, on your own PC: **Settings > Make it yours**. Pick a background picture, a color, the name at the top left, a line everybody sees and up to four buttons that open a website. The launcher behind the page changes as you go.

![A launcher with its own background, color, line and buttons](../docs/pictures/launcher-own-look.jpg)

- **Save for me** keeps it on your own PCs.
- **Give it to everybody** sends it to all who have your launcher. They see it within minutes, without an update.

Your AI can do the same: `python launcher/launcher.py look --background forest.jpg --accent "#6FB7A8" --message "Playtest on Saturday" --link "Our Discord=https://..."`. It only reaches others with `--everybody`, and only when you said so. `--plain` puts it back.

The program's own name and icon are in `brand.json` and `icon.png`. Those need a new build: `launcher.py release`.

## A new game

There is nothing to set up for it. Its first Test version adds it:
```
.team/run.cmd launcher.py test <folder with the finished build>
```
That makes `launcher.json` in the game and puts it in the list. Fill in the line, the story and the picture there. The next version brings them along. The checklist for the team is in [the launcher page](../team/shared/launcher.md).

`launcher.json`, everything that can be in it:
```json
{
  "format": 1, "id": "river-town", "name": "River Town", "line": "A small town and a long winter.",
  "accent": "#D9A441", "face": "Georgia", "story": ["One paragraph.", "Another one."], "picture": "docs/launcher.jpg",
  "engine": "unreal", "module": "RiverTown",
  "price": {"amount": 500, "currency": "usd"},
  "multiplayer": {"server": true, "host": true, "invite": true, "most": 8, "reach": ["home", "tailscale", "internet"]},
  "server": {"exe": "RiverTownServer.exe", "words": ["-nosound"], "port": 7777, "asking": 7778, "name": "Long Pond"}
}
```
`id` and `module` or `exe` never change. Everything else can, and players get it with the next Official version. **The price is the exception:** a game that is out keeps its price until you say `launcher.py price`. A solo game leaves out `multiplayer` and `server`. Another engine than Unreal: `"engine": "other"` and `"exe"`. What the game itself has to do is in [TOGETHER.md](TOGETHER.md).

## What never goes out
Packing takes every file in the finished build, and whoever downloads it can open all of them. So `launcher.py` looks through the build first and stops when it finds a file for keys (`.env`, `owner.json`, `.pem` with a private key), a real key, or any value behind a name like `password` or `api_key`, in settings, scripts and code. A word in your story that only sounds like one goes along after you looked at it: `--fine <file>`, or `--fine "locales/*"` for many. It can't look into packed files (`.pak`, `.zip`) or programs, and it can't know a password that has no such name beside it, so **never put a key into the game's project either**.

Start words are public too. `launcher.json` can't hold a key, a code or a password there.

## Who gets it

Pick one with `setup`. You can go down this list later without losing anything.

| | Just you | Friends, for free | Locked: buying, free copies, Test for friends |
|---|---|---|---|
| Setup | nothing more | `--releases you/your-games` | `--service https://games.example.com --access locked` |
| Official versions lie | in your own builds folder | in a **public** GitHub repo with only downloads in it, never the source | on your own server |
| Costs | nothing | nothing | a server that is always on, a web address, and what Stripe takes from each sale |
| Who may play | you | everybody with the launcher | who bought it or got a code from you |

`launcher.py release` puts the launcher itself there, writes a plain download page with the link to send, and from then on it updates itself. Your own server is explained in [SERVER.md](SERVER.md).

## The commands
`python launcher/launcher.py --help` lists all of them. In a game it is `.team/run.cmd launcher.py ...`.

## What this doesn't do
- **Windows only.** Games for Mac or Linux need another way out ([platforms](../team/shared/platforms.md)).
- **Not signed.** Windows warns when somebody opens a download it doesn't know. A certificate ends that and costs money each year.
- **It doesn't hide a game from a determined copier.** The start check stops a copied folder, not somebody who changes the program.
- **No relay** for friends behind strict routers, see [TOGETHER.md](TOGETHER.md).
- **Subscriptions** aren't built. The library asks one function who may play (`may` in `service/library.py`), so they would go there.

## For whoever changes it
`app/` is the launcher: C# 5 and WPF, built by the compiler every Windows has. `definition.py` checks the two files everything is made from. `service/` is the server, `game/` what goes into a game. `tests/` tries to break the launcher, and GitHub runs all of it on Windows for each change and keeps pictures of every page (`.github/workflows/launcher.yml`).
