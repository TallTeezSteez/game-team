# Game Team

**Make your own video game by talking to AI. You don't need to know how to code.**

You say what you picture, in your own words. A team of AI helpers plans it, builds it, tests it and shows it to you. You play it and say what should be different.

![Your own launcher with your games in it](docs/pictures/launcher.jpg)

*Everything in these pictures is made up. Yours has your games, your name and your colors.*

## What you get

| | What it is |
|---|---|
| **The team** | AI helpers with a job each: design, story, code, world, 3D models, movement, sound, menus, testing. You talk to one of them, the Lead, and the Lead runs the rest |
| **The board** | One page for each game: the goal, what's being built, what's next, and what waits for your answer |
| **[Your own launcher](launcher/README.md)** | One program with all your games in it. A new game shows up by itself, and every new version too |
| **[Save Point](savepoint/README.md)** | One page over all your projects. Questions with answers to tap, milestones and pictures. Safe to show on a stream |
| **Team settings** | Tap how the team should work: how it talks to you, what it may decide alone, what it may clean up |
| **Cheat sheet** | Game words with moving pictures, art styles, kinds of games, and GitHub in plain language |

The launcher, Save Point and the cheat sheet are yours to take or leave. The team works without them.

## Start here

**You need:** a Windows PC, a Mac or a Linux PC, and an AI app that can work on your computer, like [Claude Code](https://claude.com/product/claude-code) or [Codex](https://openai.com/codex/). The AI usually needs a paid plan. Everything else here is free to start with.

**Then paste this to your AI**, in a new chat in an empty folder:

```text
Set me up with this team of AI helpers for making games:
https://github.com/TallTeezSteez/game-team

Read SETUP.md and team/skills/team-setup/SKILL.md there, and do as much
as you can for me. I'm not a developer, so use plain words.
Look at what my computer has first. Then show me ONE list of everything
that's missing, with what it's for, how big it is and what it costs.
After my one yes, download all of it now, at the start.
Then take me through what only I can do, one thing at a time.
```

Your AI checks your computer, gets what's missing (like Unreal and Blender) and asks a few questions. You sign in, click yes, and wait for the big downloads. Then it asks about your first idea. [SETUP.md](SETUP.md) shows every step.

**Have a game already?** Open the chat in its folder and add: "My game is in this folder. Show me what you'd add before you change anything."

## How a day looks

1. You say what you want: "I want the storms to feel scarier."
2. The Lead writes back in a few plain lines what it will make. You say **go**.
3. The right helper builds it. Another one, who didn't build it, checks it.
4. It shows up in your launcher. You play it, and say what's off.

![Save Point shows how each game is going](docs/pictures/save-point.jpg)

## Questions people ask

**What is the launcher?**
One program on your PC with all your games in it, like Steam but only yours. You press Play. It downloads updates by itself and keeps your saves safe.

**How does my game get into it?**
By itself. For a new game the team asks a few questions and prepares everything the launcher needs. The first version to test puts it in your launcher. The second game does the same, and the third. You never look for files.

**How do I make the launcher look like mine?**
In the launcher, open **Settings > Make it yours**. Pick a background picture, a color, a line of news and your own buttons, and watch it change. "Save for me" keeps it on your PCs. "Give it to everybody" sends it to all who have your launcher.

![Make it yours: background, color and buttons](docs/pictures/launcher-make-it-yours.jpg)

**How do my friends get it?**
Say "I want friends to play". Your AI makes one download page for you, and you send that link. Their launcher updates itself after that, and so do the games. Friends only get a version when you say so.

**How do I change how the team works?**
Say "open my team settings". Tap what you want, copy the message, paste it to your AI. In your copy of this team it's the file `savepoint/team-settings.html`, a double-click opens it.

![Team settings: tap what you want](docs/pictures/team-settings.jpg)

**I don't know the words for what I want.**
That's what the cheat sheet is for. It shows what fog, bloom or a third-person camera is, and what to say to get it. Say "open the cheat sheet".

![The cheat sheet: see a word, then say it](docs/pictures/cheat-sheet.jpg)

**Can everybody see my game?**
No. Your game gets its own private place on GitHub. Only this team is public.

**What does it cost?**
This team, Git, Blender and a GitHub account cost nothing. Your AI plan does. Unreal and Unity are free to start with and want money once a game earns a lot. GitHub's free space for big files has a limit, and the team watches it.

**Which computers can play my game?**
Windows, Mac, Linux or all three. Your AI asks. A Mac version needs a Mac to make it, and the launcher is for Windows only.

**How do I get the newest team?**
Say "update the game team" in your game. It shows you what changes first. [What's new](WHATS-NEW.md) has the list.

**Something doesn't work.**
Tell your AI what you see, or paste a picture of it. Never paste a password or a key into a chat. No step here needs it.

<details>
<summary><b>For the AI that was given this link</b></summary>

The owner isn't a developer. Plain words, and they shouldn't have to run or paste anything.

1. **Get it.** Clone this repo next to the game's folder, or pull the latest if it's already there.
2. **In a game's project:** start a branch from the latest main version, run `python install.py <game folder> --check`, tell them in a few lines what it adds and what it leaves alone, then run it without `--check`. No `python` on the PC? `team\run.cmd ..\install.py <game folder>` finds one.
3. **Brand-new game:** use an empty Git project and `--new`, then follow `team/skills/team-new-game/SKILL.md`.
4. Run `.team/run.cmd check_setup.py` in the game and fix anything marked FIX. No board yet? Make and fill it with `.team/board.md`.
5. Open a pull request. The game's own rules decide who merges.
6. Read `.team/lead.md` and act as the Lead from there, or tell them to start a new thread and type `/team`.

Someone new, without GitHub or the tools? Use `team/skills/team-setup/SKILL.md` first. It fetches everything in one go.

"Open my team settings" or "open the cheat sheet": open `savepoint/team-settings.html` or `savepoint/cheat-sheet.html` from this repo in their browser. Both work without a server.

Not in a game at all? Then they're asking about the team or changing it. Read `AGENTS.md`.

</details>

## Everything you can say

You don't have to learn these. Your own words work too.

| You say | What happens |
|---|---|
| `/team` | The Lead takes over the thread |
| "I want the storms to feel scarier" | You get a short brief back in plain words. Nothing is built until you say **go** |
| "What's next?" | One next job, and why |
| "Show me the board" | The goal, what's being done, what's next, what's waiting on you and what's done |
| "Show me my directions" | What you want now for each part of the game, and what not to use any more |
| "Make another version of this model" | A variation that starts from the approved one, with both side by side |
| "I need a new character, a blacksmith" | Eight numbered faces in your game's style that nobody in it has yet. You pick a number, and it gets built at full quality |
| "Find us a better way to do sails" | The tool scout brings back one pick, with cost and licence |
| `/team-style` | Helps you pick an art style, mood and game type, and shows a test scene first |
| "How much usage is left?" | Codex's numbers right away. For Claude, you type `/usage-limits` |
| "60% Claude and 40% Codex left, resets Friday" | The Lead checks capacity for the work and its review |
| "Push it to friends" | The checked version goes to everybody through the launcher |
| "Read my new scenes" | The Lead reads your notes app and lists what's new. Nothing is built from it until you say go |
| "How can we work better?" | `/team-improve` looks back at the real numbers and brings three changes at most. It never touches a game's style or story |
| "Set me up" | Setup from zero, one click at a time |
| `/team-new-game` | Takes a new idea to a first playable test |
| `/team-slice` | Plans one playable section with a meaningful choice, a reason to return and a test before expanding |
| `/team-netplay` | Plans who hosts, who decides shared outcomes, and tests for lag, reconnects and fair rewards |
| "Check it" | The full checks run on everything since the last batch, while you keep going |
| "Build session" | You build and play all day. Each change gets a short check and comes to you. No full tests until you say so |
| "Test session" | One full test of everything since: bugs, saves, frame rate. Fixes in one round, then one report |
| "Set up a playtest" | One question, what to say and a page for notes. Someone new plays for 20 minutes while you watch |
| "What's only on this PC?" | Files and saved steps GitHub doesn't have, and a second copy of them where you want it |
| `/team-review` | The other AI checks finished work |
| "Keep going" | The Lead works through the plan you approved without asking per job |
| `/team-swarm`, or "swarm it" | 8 agents at once, 12 at most, on jobs that don't touch each other. Good for using up the week |
| "The gaming PC is free until 5" | It works through jobs of its own beside your main PC |
| "I need my gaming PC" | It saves and stops, aiming for ten minutes, and another PC finishes the work. It warns you if something is still on that PC only |
| "Show my PCs" | Which are working, ready, paused or offline, and what each can do |
| "Make sure it runs on a smaller PC" | The launcher tells players before the download how it will run, and the first start picks graphics that fit their PC |
| "Add this PC as Laptop" | A third or fourth computer on the list |
| `/team-cleanup` | A list of junk on the PC: old builds, tests, logs, copies. Nothing is deleted until you pick |

In Codex, say the same things in plain words.

## Who's on the team

| Role | Covers |
|---|---|
| **Lead** | Producer, creative director, technical director |
| **Game designer** | Loops, progression, balance, combat rules, level layout |
| **Writer** | Story, quests, dialogue, lore, names |
| **Gameplay programmer** | Code, physics, enemy AI, saving, multiplayer |
| **World builder** | Terrain, plants, water, weather, lighting, set dressing |
| **Modeler** | Original 3D models, textures, materials, outfits |
| **Animator** | Movement, combat, faces, cutscenes |
| **Effects and sound** | Particles, impacts, sound, music, voice |
| **UI artist** | Menus, HUD, icons, logo, transitions |
| **Build and speed** | Frame rate, playable builds, crashes, scripts |
| **Tester** | Tries to break what someone else built |
| **Reviewer** | Final judgement on large jobs |
| **Tool scout** | Finds tools and methods worth using |

```
Your idea -> Brief -> You say go -> Lead sizes it and picks Claude, Codex or local
                                              |
                              one specialist builds it  <---- send back ----+
                                              |                             |
              quick build, you play it, and you ask for the next thing      |
                                              |                             |
                    later, the whole batch: free script checks              |
                                              |                             |
        small: Lead reads it    medium: tester    large: tester, then reviewer
                                              |
                              Lead signs off -> main version -> scoreboard
```

**Claude, Codex or local?** No favourites. The Lead picks for each job, in this order: a script if one can do it, a free local model for drafts, whichever side still has usage, whoever has done best on this kind of job before, then the first guess in `roster.json`. Whoever didn't build it checks it. One AI is enough.

## House rules

- **Every game is its own.** Own models, own textures, own look, own story. The team shares how the work goes, never what a game is. The look is shared only if you pick a house style.
- **Protect quality and usage.** Scripts first, short job cards, no test twice, and capacity kept for testing. Near a reset the Lead may offer a swarm, but never starts one by itself.
- **One board per game.** A pinned issue in the game's own repo, so every chat knows what's taken, what's waiting and what's finished.
- **Your newest direction wins.** One pinned page per game says what you want now and what it replaced, so no chat goes back to an old idea.
- **Approved models have a page** in `docs/models/`: why it works, what you turned down, how it was made, and its measurements. A variation has to match them.
- **You never wait for tests.** Changes reach you in a quick build. The full checks run later, for a whole batch at once.
- **Up to three jobs** build at once by default, over all PCs and games together. A swarm is only for when you ask.
- **The same two keys in every game.** Esc is the pause menu, with [full settings](team/shared/settings.md) from the start. F10 is the developer menu: time of day, weather, camera, jump to places, reset, and a "something's wrong here" button.

## For the Lead: put it in a game, or update it

1. Keep this repo next to the game and pull the latest.
2. In the game, start a new branch. A new game: an empty private repo, and `--new` in the next steps for the starter pages and big-file settings.
3. `python install.py <game folder> --check` shows what would change.
4. `python install.py <game folder>` does it.
5. Compare the game's build rules with [How work flows](starter/AGENTS.md#how-work-flows). Include updates to old starter steps 3 and 4 in the game's pull request. Preserve custom commands and flag conflicting game rules before parallel work.

Start a new thread afterwards so it picks up the new team.

The installer refreshes its marked section of AGENTS.md and its manifest. It keeps game-owned settings and reports conflicting edits to managed files. The game's own rules always win over the team's.

## What's where

- `team/roster.json`: who's on the team, and which model each one uses
- `team/roles/`: what each specialist knows
- `team/shared/`: the Lead's playbook, team rules, word book, art styles, game types, world feel (water, sand, skies), menus and settings, platforms, launcher, progress page, notes app, tool list
- `team/skills/`: the slash commands
- `team/*.py`: small free helpers: the board, directions, model book, branch check, how the building went, usage left, local model, clean-up, team check
- `savepoint/`: the progress page, the team settings page and the cheat sheet. Runs from here, never copied into a game
- `launcher/`: your own launcher for all your games, its server and what goes into a game. Runs from here, never copied into a game
- `starter/`: the pages a brand-new game starts with
- `install.py`: puts the team in a game
- `docs/pictures/`: the pictures on this page, all made up
- `tests/`: installer, board, clean-up, handoff and review tests. Run `team/run.cmd -m unittest discover tests` on Windows. GitHub runs them too, on Windows, Mac and Linux, for every pull request (`.github/workflows/tests.yml`), and build and try the launcher on Windows (`launcher.yml`)

MIT licence. Use it for your own team.
