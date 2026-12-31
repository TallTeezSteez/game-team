# Your own launcher

One Windows program with all your games in it. You build a game, it shows up in your launcher. You build a second one, that shows up too. Nobody looks for files, and it always has the newest version.

| It has | |
|---|---|
| Library | Every game with its logo, picture, About, story, what's new, Play, and uninstall in Settings |
| Updates | Only what changed is downloaded. A broken download goes on, damaged files are repaired, and the last version stays until the new one is ready |
| Test and Official | Test versions reach your own PCs by themselves. Official ones go out only when you say so |
| Saves | Outside the game, copied before each update. Pick one above Play, or delete one after a question. A deleted one is kept in `Deleted saves` |
| Multiplayer | A list of servers with players, version and ping, host a private game, join a friend with a code. No addresses, no ports, no passwords |
| Manage, for you only | Players, keys, servers, activity and feedback for each game. Official, Test or both, single ways to play, block and restore |
| Buying | One price for each game, paid with Stripe or on [itch.io](SERVER.md#selling-on-itchio), or free. Off until you switch it on |

![The Multiplayer page: servers, host a private game, join a friend](../docs/pictures/launcher-multiplayer.jpg)

![Manage, for the owner only: players, keys and servers of each game](../docs/pictures/launcher-manage.jpg)

## Make it yours, once

On a Windows PC, with this repo and Python:
```
python launcher/launcher.py setup --name "River Games Launcher"
```
It makes a folder `my-launcher` beside this repo and builds two programs that look the same:

| | `<name> (Owner).exe` | `Launcher.exe` |
|---|---|---|
| For | Your own PCs. Never send it to anybody | Everybody else. `launcher.py release` sends this one, and refuses the other |
| Has | Manage, Test versions, your shared folder | The library. What only you may do isn't hidden in it, it isn't in it |
| Updates itself from | Your own folder | Wherever your Official versions lie |

Open yours once, it installs itself. The folder is **yours**: `brand.json` (name, colour, addresses) and an `icon.png` if you put one in. Keep it in a **private** repo of your own. This repo never knows about it, and an update of this repo never changes it.

More PCs? Give setup a folder that all of them can open: `--builds "\\server\share\builds"`. On every other PC the same line without a name: it finds your launcher there. All of them can build and send, and a Test version shows up on each within seconds.

## Your background, color and buttons
In the launcher, on your own PC: **Settings > Make it yours**. Pick a background picture, a color, the name at the top left, a line everybody sees and up to four buttons that open a website. The launcher behind the page changes as you go.

![A launcher with its own background, color, line and buttons](../docs/pictures/launcher-own-look.jpg)

- **Save for me** keeps it on your own PCs.
- **Give it to everybody** sends it to all who have your launcher. They see it within minutes, without an update.

Your AI can do the same: `python launcher/launcher.py look --background forest.jpg --accent "#6FB7A8" --message "Playtest on Saturday" --link "Our Discord=https://..."`. It only reaches others with `--everybody`, and only when you said so. `--plain` puts it back.

The program's own name and icon are in `brand.json` and `icon.png`. Those need a new build: `launcher.py release`.

## A new game

One command asks a few questions: its name, one line, how it is played, what it costs.
```
.team/run.cmd launcher.py new
```
It puts the game in your launcher and makes what the game needs, only what fits that game, and never over a file that is there already:

| It makes | What for |
|---|---|
| `launcher.json` | The one place that describes the game. Launcher, server, keys, price and packing all read it |
| `launcher/CHECKLIST.md` | What is left to do for exactly this game |
| `whats-new.txt` | What players read after an update |
| `Source/<Module>/LauncherLink.h` | Invite codes, for a game played together (Unreal) |
| `Source/<Module>/LauncherGate.h`, `.cpp` | The start check, for a locked game (Unreal) |
| Ports and the code letter | The next free ones, so no two games get in each other's way |

Put the pictures in `launcher/background.jpg` and `launcher/logo.png`, they are found by themselves. When adding a game without a `launcher.json`, the launcher also looks for `launcher/line.txt`, `launcher/about.md` and `launcher/story.md`. **Only put words meant for players in these files.** They go into the new `launcher.json`, where you can edit them before release.

`launcher.py new --check` only shows what it would make. `launcher.py check` says at any time what is done and what is still open. The first Test version makes the game show up:
```
.team/run.cmd launcher.py test <folder with the finished build>
```

**See it once with a made-up game:** `python launcher/tests/demo.py <an empty place>` prepares one, packs it, installs it, updates it with the save kept, sells it for practice money, starts it, and takes it away again. Ten seconds, nothing leaves the PC, your own launcher isn't touched.

`launcher.json`, everything that can be in it:
```json
{
  "format": 1, "id": "river-town", "name": "River Town", "line": "A small town and a long winter.", "about": "Two sentences about what one does.",
  "accent": "#D9A441", "face": "Georgia", "story": ["One paragraph.", "Another one."], "picture": "launcher/background.jpg", "logo": "launcher/logo.png",
  "engine": "unreal", "module": "RiverTown",
  "price": {"amount": 500, "currency": "usd"},
  "multiplayer": {"server": true, "host": true, "invite": true, "most": 8, "reach": ["home", "tailscale", "internet"]},
  "server": {"exe": "RiverTownServer.exe", "words": ["-nosound"], "port": 7777, "asking": 7778, "name": "Long Pond", "test": {"port": 7779, "asking": 7780}}
}
```
`id` and `module` or `exe` never change. Everything else can, and players get it with the next Official version. **The price is the exception:** a game that is out keeps its price until you say `launcher.py price`. The same goes for `"itch"`, the page of a game you [sell on itch.io](SERVER.md#selling-on-itchio). A solo game leaves out `multiplayer` and `server`. Another engine than Unreal: `"engine": "other"` and `"exe"`. What the game itself has to do is in [TOGETHER.md](TOGETHER.md).

- **A game with a price needs your own server.** While your games are open to everybody it would go out for free, so `launcher.py official` stops and says so.
- **Test and Official never share saves.** A game that takes the folder from the launcher gets one for each. A game that insists on a folder of its own names both, and the Test build has to use the second one: `"saves": {"folder": "RiverTown", "test": "RiverTownTest", "parts": ["*.sav"]}`. Without that, `launcher.py test` stops.
- **A server that is a program of its own,** as Unreal builds it, comes along with `--server <its finished build>`, for `test` and for `official`. Leave it out and the server keeps the last version it had. With releases at GitHub that build stays in your shared folder, so the server has to see that folder. When a server has to look somewhere else, or needs the newer `keeper.py` after an update of this repo, publishing says so and names the files to copy.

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

## What works, what is pretended, what you have to set up
| | |
|---|---|
| **Works, tested on Windows for each change** | Building both programs, adding and packing a game, download, update, repair, saves, Test and Official apart, keys and permissions, start tickets, the server list, Manage, the keeper for dedicated servers and Test servers |
| **Works, tested with practice money only** | Buying, a payment that comes twice or never, refunds, disputes, moving a purchase to another PC |
| **Pretended in those tests** | The games (small programs), Stripe, and the players |
| **You have to set it up** | A server with a name and HTTPS, your own Stripe account, open ports for dedicated servers, the pictures. Until then everything stays free or on your own PCs |
| **Has to be tried in each real game** | The start check and the invite codes inside it, two PCs playing together, the real server |

## What this doesn't do
- **Windows only.** Games for Mac or Linux need another way out ([platforms](../team/shared/platforms.md)).
- **Not signed.** Windows warns when somebody opens a download it doesn't know. A certificate ends that and costs money each year.
- **It doesn't hide a game from a determined copier.** The start check stops a copied folder, not somebody who changes the program.
- **No relay** for friends behind strict routers, see [TOGETHER.md](TOGETHER.md).
- **Subscriptions** aren't built. The library asks one function who may play (`may` in `service/library.py`), so they would go there.

## For whoever changes it
`app/` is the launcher: C# 5 and WPF, built by the compiler every Windows has. `definition.py` checks the two files everything is made from. `service/` is the server, `game/` what goes into a game. `tests/` tries to break the launcher, and GitHub runs all of it on Windows for each change and keeps pictures of every page (`.github/workflows/launcher.yml`).
