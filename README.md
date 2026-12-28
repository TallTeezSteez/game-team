# Game Team

My own AI game studio. I talk to one Lead in plain words. The Lead hands the work to specialists, gets it tested and reviewed, and signs off before it's done. It works with both Claude and Codex in T3 Code, and plugs into any of my games.

**To use it:** drop this link into a Claude or Codex chat that's open on a game, and say "use this team."

**New here?** [SETUP.md](SETUP.md) starts from zero, with a message to paste to your AI.

<details>
<summary><b>For the AI that was given this link</b></summary>

The owner isn't a developer. Plain words, and he shouldn't have to run or paste anything.

1. **Get it.** Clone this repo next to the game's folder, or pull the latest if it's already there.
2. **In a game's project:** start a branch from the latest main version, run `python install.py <game folder> --check`, tell him in a few lines what it adds and what it leaves alone, then run it without `--check`. No `python` on the PC? `team\run.cmd ..\install.py <game folder>` finds one.
3. **Brand-new game:** use an empty Git project and `--new`, then follow `team/skills/team-new-game/SKILL.md`.
4. Run `.team/run.cmd check_setup.py` in the game and fix anything marked FIX. No board yet? Make and fill it with `.team/board.md`.
5. Open a pull request. The game's own rules decide who merges.
6. Read `.team/lead.md` and act as the Lead from there, or tell him to start a new thread and type `/team`.

Someone new, without GitHub or the tools? Use `team/skills/team-setup/SKILL.md` first.

Not in a game at all? Then he's asking about the team or changing it. Read `AGENTS.md`.

</details>

## How I use it

| I say (to the Lead) | What happens |
|---|---|
| `/team` | The Lead takes over the thread |
| "I want the storms to feel scarier" | I get a short brief back in plain words. Nothing is built until I say **go** |
| "What's next?" | One next job, and why |
| "Show me the board" | The goal, what's being done, what's next, what's waiting on me and what's done |
| "Show me my directions" | What I want now for each part of the game, and what not to use any more |
| "Make another version of this model" | A variation that starts from the approved one, with both side by side |
| "I need a new character, a blacksmith" | Eight numbered faces in our style that nobody in the game has yet. I pick a number, and it gets built at full quality |
| "Find us a better way to do sails" | The tool scout brings back one pick, with cost and licence |
| `/team-style` | Helps me pick an art style, mood and game type, and shows a test scene first |
| "How much usage is left?" | Codex's numbers right away. For Claude, I type `/usage-limits` |
| "60% Claude and 40% Codex left, resets Friday" | The Lead checks capacity for the work and its review |
| "Push it to friends" | The checked version goes to everybody through the launcher |
| "Read my new scenes" | The Lead reads my notes app and lists what's new. Nothing is built from it until I say go |
| "How can we work better?" | `/team-improve` looks back at the real numbers and brings three changes at most. It never touches a game's style or story |
| "Set me up" | Setup from zero, one click at a time |
| `/team-new-game` | Takes a new idea to a first playable test |
| `/team-slice` | Plans one playable section with a meaningful choice, a reason to return and a test before expanding |
| `/team-netplay` | Plans who hosts, who decides shared outcomes, and tests for lag, reconnects and fair rewards |
| "Check it" | The full checks run on everything since the last batch, while I keep going |
| "Build session" | I build and play all day. Each change gets a short check and comes to me. No full tests until I say so |
| "Test session" | One full test of everything since: bugs, saves, frame rate. Fixes in one round, then one report |
| "Set up a playtest" | One question, what to say and a page for notes. Someone new plays for 20 minutes while I watch |
| "What's only on this PC?" | Files and saved steps GitHub doesn't have, and a second copy of them where I want it |
| `/team-review` | The other AI checks finished work |
| "Keep going" | The Lead works through the plan I approved without asking me per job |
| `/team-swarm`, or "swarm it" | 8 agents at once, 12 at most, on jobs that don't touch each other. Good for using up the week |
| "The gaming PC is free until 5" | It works through jobs of its own beside my main PC |
| "I need my gaming PC" | It saves and stops, aiming for ten minutes, and another PC finishes the work. It warns me if something is still on that PC only |
| "Show my PCs" | Which are working, ready, paused or offline, and what each can do |
| "Make sure it runs on a smaller PC" | The launcher tells players before the download how it will run, and the first start picks graphics that fit their PC |
| "Add this PC as Laptop" | A third or fourth computer on the list |
| `/team-cleanup` | A list of junk on the PC: old builds, tests, logs, copies. Nothing is deleted until I pick |

In Codex, say the same things in plain words.

## The team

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
My idea -> Brief -> I say go -> Lead sizes it and picks Claude, Codex or local
                                              |
                              one specialist builds it  <---- send back ----+
                                              |                             |
                 quick build, I play it, and I ask for the next thing       |
                                              |                             |
                    later, the whole batch: free script checks              |
                                              |                             |
        small: Lead reads it    medium: tester    large: tester, then reviewer
                                              |
                              Lead signs off -> main version -> scoreboard
```

## Claude, Codex or local?

No favourites. The Lead picks for each job, in this order: a script if one can do it, the free local model for drafts, whichever side still has usage, whoever has done best on this kind of job before (the scoreboard), then the first guess in `roster.json`. Whoever didn't build it checks it.

They hand work to each other inside T3 Code. An unlinked PC may need me to start its chat.

## House rules

- **We make our own models and textures**, so every game feels original.
- **Protect quality and usage.** Use scripts first, send short job cards, reuse valid evidence and keep capacity for testing. Near a reset the Lead may offer a swarm, but never starts one by itself.
- **One board per game.** A pinned issue in the game's own repo, so every chat knows what's taken, what's waiting and what's finished.
- **My newest direction wins.** One pinned page per game says what I want now and what it replaced, so no chat goes back to an old model or idea.
- **Approved models have a page** in `docs/models/`: why it works, what I turned down, how it was made, and its measurements. A variation has to match them.
- **I never wait for tests.** Changes reach my gaming PC in a quick build over the home network. The full checks run later, for a whole batch at once.
- **Up to three jobs** build at once by default, over all PCs and games together. A swarm is only for when I ask.
- **The same two keys in every game.** Esc is the pause menu, with [full settings](team/shared/settings.md) from the start. F10 is the developer menu: time of day, weather, camera, jump to places, reset, and a "something's wrong here" button. The rest is fitted to the kind of game.
- **[One launcher](launcher/README.md) for all my games.** A new game shows up in it by itself, and so does every new version. Friends get one when I say so.

## What changed in 1.14

**[Your own launcher](launcher/README.md):** the repo now has a whole launcher in it. One command makes yours, with your name and colour. Each game you build shows up in it by itself, the second and the third one too, always with the newest version. It has updates, repair, save copies, Test and Official, playing together with codes, a page for who may play what, and buying through your own Stripe account if you ever want that.

**[Playing together, the same everywhere](launcher/TOGETHER.md):** the words, the invite codes and the rules for the server, with code for the game's side and a keeper for dedicated servers.

## What changed in 1.13

**[Save Point](savepoint/README.md):** one page over all my games, apps and websites. It shows what waits on me with answers to tap, pull requests, milestones, what's new to try, and the days we built, by project or person. "Go on stream" makes it safe to show. On one PC or a home server, or not at all.

**[Cheat sheet](savepoint/cheat-sheet.html):** game words with moving examples, and GitHub in plain language. Comes with Save Point, or opens by itself.

**[Questions with answers](team/shared/board.md):** the Lead writes the choices beside each question, so I tap instead of type.

**[All my PCs](team/shared/pcs.md):** one list of my computers, as many as I have: working, ready, mine or offline, with Unreal, Blender and graphics card. I hand one over when I go to bed and take it back when I want to play. What it was doing gets finished on another one.

**[Build sessions and test sessions](team/skills/team-session/SKILL.md):** I say "build session" and full tests stop, on every PC and in every chat. I play each change and say what's off. "Test session" then tests everything once: bugs, saves and frame rate.

**[Playtests](team/shared/playtest.md):** how to watch somebody new play for 20 minutes, and turn it into three jobs.

**[A second copy](team/shared/builds.md):** a list of what exists only on one PC, and a copy of it on another disk or my home server. It never deletes.

**[A PC check for players](team/shared/pc-check.md):** the launcher says before the download how a game will run, and the first start picks graphics that run smoothly on that PC. A setting says how small a PC my games have to reach.

**[Art styles, worlds and kinds of games](savepoint/cheat-sheet.html):** the cheat sheet draws one small place in 18 art styles, 8 worlds and from 8 cameras, and explains 30 kinds of games.

**[Mocap at home](team/shared/mocap.md):** I act a move out in front of my phone and the team turns it into an animation. The cheat sheet says what to get and how to film.

## What changed in 1.12

**[One launcher](team/shared/launcher.md):** every game, also a new one, looks for my launcher and goes into it. Who may play what stays on its admin page.

**[Full settings](team/shared/settings.md):** every setting is on the list from day one. Players see the ones that work. F10 > All settings shows me the rest and what each one waits for.

**[Esc and F10](team/shared/dev-menu.md):** Esc is for playing, F10 for testing, the same in every game.

**[Notes app](team/shared/notes-app.md):** the team reads my story where I write it.

**[Progress page](team/shared/showcase.md):** each game's board, milestones and pictures are ready for one page that updates itself.

**[Setup from zero](SETUP.md):** for someone who has never used GitHub.

**[Swarm](team/skills/team-swarm/SKILL.md), rebuilt:** the same card, model and check for each job as when one agent does it. Small jobs get bundled, everything is prepared once, and it works in waves that are checked before they pile up.

**[It keeps getting better](team/skills/team-improve/SKILL.md):** snags are written down when they happen, a free script counts what piles up, and once a week the team suggests three changes at most.

**[Your settings](team/shared/my-team.md):** a few questions at setup, one page to change later. Each game gets its own look, unless you want your style in all of them.

**[A building log and a clean-up](team/shared/builds.md):** scripts write down what was slow or failed, and old builds, tests and logs go when you say so.

**[Windows, Mac and Linux](team/shared/platforms.md):** pick one, two or all three at setup.

**Every game stays its own.** The team shares how we work, never a story or rules. The look is shared only if you pick a house style.

## What changed in 1.11

**[Three at once](team/shared/builders.md):** up to three jobs build side by side, sharing the work across Claude and Codex. One agent merges and compiles for everybody, and after five jobs the full check goes first.

**Swarm:** `/team-swarm` aims for eight agents, with twelve at most including checkers. Fewer jobs means fewer agents.

**Second PC:** `/team-second-pc` lets my other PC build while I sleep or work, and gives it back when I say wrap up.

**Keep going:** one yes to a plan is enough. The Lead keeps working within that plan and can move to a fresh chat when I request one.

## What changed in 1.9

**[Our people](team/shared/people.md):** each game has one page that remembers what I like and don't like in its characters, who is already in the cast, and which faces I picked. A new person shares the look and gets different bones, skin, age and hair. The `team-person` skill shows eight faces at once, and I pick by number.

**[MetaHuman by script](team/shared/metahuman.md):** the steps for a full-quality person with real skin, real eyes and a moving face, instead of a copy of the preview.

**[Tools for models](team/shared/original-art.md):** MetaHuman, Blender and Unreal each do what they're best at, in the background or through MCP, to save usage. No new subscriptions.

## What changed in 1.7

**[Directions page](team/shared/directions.md):** every chat looks up what I want now before it changes how something looks, sounds or plays. A new direction goes on the page in the same turn, together with what it replaces.

**[Model book](team/shared/model-book.md):** each model I approve gets a page and a checksum, so it can't be changed or swapped for an old version without anyone noticing. For a variation, a script compares the detail, materials and size with the original, and puts both in one picture with the same camera and light.

## What changed in 1.6

Each game gets one [shared board](team/shared/board.md) for its goal, work in progress, next jobs, questions for me and finished work. Every chat reads it first, takes a job before starting, and checks it off when it's done. A chat that picks up someone else's job puts its own name on it. The branch check points out work that isn't on the board and blocks a merge that skipped it. Finished jobs nobody checked off show up as out of date, and when two chats save at the same moment, both changes are kept. With three at once, or when GitHub doesn't answer, the script says exactly what to put back.

## What changed in 1.5

See the [audit](AUDIT.md) for findings and limits. The Lead can [check handoffs](team/shared/handoff.md) before spending a review. The [art workflow](team/shared/original-art.md) includes an optional local Blender export check. Each game opts into its own tools. Installing the team downloads no dependencies.

## Start a new game

1. Make an empty private repo and put it on the build PC.
2. `python install.py <game folder> --new` adds the team, the starter pages and the big-file settings.
3. Tell the Lead: `/team-new-game`.

## Put it in a game, or update it

Ask the Lead: **"Update the game team."** For the Lead:

1. Keep this repo next to the game and pull the latest.
2. In the game, start a new branch.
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
- `savepoint/`: the progress page and the cheat sheet. Runs from here, never copied into a game
- `launcher/`: your own launcher for all your games, its server and what goes into a game. Runs from here, never copied into a game
- `starter/`: the pages a brand-new game starts with
- `install.py`: puts the team in a game
- `tests/`: installer, board, clean-up, handoff and review tests. Run `team/run.cmd -m unittest discover tests` on Windows. GitHub runs them too, on Windows, Mac and Linux, for every pull request (`.github/workflows/tests.yml`), and build and try the launcher on Windows (`launcher.yml`)

MIT licence. Use it for your own team.
