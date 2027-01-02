# What's new

The newest version first. Your games get it when you say "update the game team".

## 1.19.1

**Newest pictures by themselves:** every job that takes pictures in the game pushes its 3 to 5 best, and Save Point shows them. No shared folder needed.

## 1.19.0

Describe a game idea in your own words. Codex and Claude use the game's own meanings first, then the shared word book. The brief carries the agreed meaning and checks into the job after you approve it. A game with its own skill in just one folder keeps that skill for both.

## 1.19

**[84 more words for a beautiful picture](team/shared/word-book.md):** volumetric fog, light particles, path tracing, sky light, HDR, PBR surfaces, skin and hair, strides, sea spray and more. Say it in your own words, and the team knows the game-dev term.

## 1.18.1

Finished jobs use the saved board revision. Pinned issues and jobs still linked elsewhere on the board stay open. Moving another chat's job needs a handover. The board moves older delivered jobs before counting for an overnight test.

## 1.18

**Finished work gets finished:** a batch that passes its test goes into the main version right away. Official and friends still wait for your word.

**[A free night tests first](team/skills/team-session/SKILL.md):** hand over a PC for the night while ten or more jobs wait for a test, and the test goes before anything new. "Just build tonight" skips it.

**[A cleaner board](team/shared/board.md):** Doing now only holds what's being built. Built jobs move to their own list, Waiting for test. A job that's in the main version closes its own page.

**The scoreboard is gone.** It was meant to show which AI is best at what, but whole batches never told. A game that has one keeps the file, and nothing reads it any more.

**The launcher and Save Point** only get repairs for now.

## 1.17

**[Team settings](README.md) for any game:** pick several computers and several AIs, Windows, Mac and Linux each on their own, a launcher or none, and what your game is: kind, look, view, players, controls, size and more. Four ready ways of working, your own numbers for the fine-tuning, and your taps are still there tomorrow. Opened from Save Point, it shows how each game is set now.

**[Save Point](savepoint/README.md) is a program now:** double-click `Install Save Point` once. It has an icon and a window of its own, and starts with the computer. On a home server it can have a normal web address with Cloudflare's sign-in, for your phone and every other PC.

**Every app gets a full page,** also without a team board: versions, what's new, what it does, pictures and finished work come from GitHub. Pictures are found by themselves, and you can add your own. Notes are gone from the page; old ones are still in its `data` folder.

## 1.16

**[Sell on itch.io](launcher/SERVER.md#selling-on-itchio):** put your launcher on your itch.io page, and players sign in with itch.io inside it. Your server checks that they own the game, then Install appears. No Stripe needed. It is off until you set it up, and games you don't sell there stay as they are.

## 1.15

**[A new game in one go](launcher/README.md#a-new-game):** a few questions, and the launcher entry, saves, invite codes, ports, price, start check and a checklist for exactly that game are there. "What is still open for the launcher?" lists it at any time. `launcher/tests/demo.py` shows the whole way with a made-up game.

**Your launcher and the players' launcher are two programs now.** Yours has Manage and Test versions. The other one doesn't even have the code for that.

**[Manage](launcher/SERVER.md#players-and-keys):** players, keys, servers, activity and feedback, game by game. A key needs a name and Official or Test. Block somebody, switch off single ways to play, or make a key while your server is off.

**Multiplayer page:** servers in a list with players, version and ping, Official and Test side by side. Test servers are a world of their own.

**Saves:** pick one above Play, and delete one after a question. A copy is kept. **What's new** shows new things and repaired bugs apart. Each game can have a logo and a short About.

**[Your own server](launcher/SERVER.md):** two doors, one for players and a private one for you, samples for Docker, and your refund promise beside the price. Payments stay off until you switch them on. Later you can pause sales while refunds still arrive. A game with a price never goes out for free by mistake.

**If you have the launcher from 1.14:** build it once more (`launcher.py build`) and open `<name> (Owner).exe` on your own PCs. Do you have your own server? Then set up its private door first, because the public one no longer listens to your key.

## 1.14

**[A front page and a setup for everybody](README.md):** what this is in plain words, with pictures. One message to paste, one list of what's missing, one yes, and everything downloads at the start.

**Team settings you can tap:** pick how the team works, copy the message, paste it to your AI. Works by a double-click, and from Save Point's Settings.

**[Your own launcher](launcher/README.md):** the repo now has a whole launcher in it. One command makes yours, with your name. Background, colour, a line of news and your own buttons you pick on a page inside it, for yourself first and then for everybody who has it. Each game you build shows up in it by itself, the second and the third one too, always with the newest version. It has updates, repair, save copies, Test and Official, playing together with codes, a page for who may play what, and buying through your own Stripe account if you ever want that.

**[Playing together, the same everywhere](launcher/TOGETHER.md):** the words, the invite codes and the rules for the server, with code for the game's side and a keeper for dedicated servers.

## 1.13

**[Save Point](savepoint/README.md):** one page over all your games, apps and websites. It shows what waits on you with answers to tap, pull requests, milestones, what's new to try, and the days you built, by project or person. "Go on stream" makes it safe to show. On one PC or a home server, or not at all.

**Cheat sheet:** game words with moving examples, and GitHub in plain language. Comes with Save Point, or opens by itself.

**[Questions with answers](team/shared/board.md):** the Lead writes the choices beside each question, so you tap instead of type.

**[All your PCs](team/shared/pcs.md):** one list of your computers, as many as you have: working, ready, yours or offline, with Unreal, Blender and graphics card. You hand one over when you go to bed and take it back when you want to play. What it was doing gets finished on another one.

**[Build sessions and test sessions](team/skills/team-session/SKILL.md):** You say "build session" and full tests stop, on every PC and in every chat. You play each change and say what's off. "Test session" then tests everything once: bugs, saves and frame rate.

**[Playtests](team/shared/playtest.md):** how to watch somebody new play for 20 minutes, and turn it into three jobs.

**[A second copy](team/shared/builds.md):** a list of what exists only on one PC, and a copy of it on another disk or your home server. It never deletes.

**[A PC check for players](team/shared/pc-check.md):** the launcher says before the download how a game will run, and the first start picks graphics that run smoothly on that PC. A setting says how small a PC your games have to reach.

**[Art styles, worlds and kinds of games](savepoint/cheat-sheet.html):** the cheat sheet draws one small place in 18 art styles, 8 worlds and from 8 cameras, and explains 30 kinds of games.

**[Mocap at home](team/shared/mocap.md):** You act a move out in front of your phone and the team turns it into an animation. The cheat sheet says what to get and how to film.

## 1.12

**[One launcher](team/shared/launcher.md):** every game, also a new one, looks for your launcher and goes into it. Who may play what stays on its admin page.

**[Full settings](team/shared/settings.md):** every setting is on the list from day one. Players see the ones that work. F10 > All settings shows you the rest and what each one waits for.

**[Esc and F10](team/shared/dev-menu.md):** Esc is for playing, F10 for testing, the same in every game.

**[Notes app](team/shared/notes-app.md):** the team reads your story where you write it.

**[Progress page](team/shared/showcase.md):** each game's board, milestones and pictures are ready for one page that updates itself.

**[Setup from zero](SETUP.md):** for someone who has never used GitHub.

**[Swarm](team/skills/team-swarm/SKILL.md), rebuilt:** the same card, model and check for each job as when one agent does it. Small jobs get bundled, everything is prepared once, and it works in waves that are checked before they pile up.

**[It keeps getting better](team/skills/team-improve/SKILL.md):** snags are written down when they happen, a free script counts what piles up, and once a week the team suggests three changes at most.

**[Your settings](team/shared/my-team.md):** a few questions at setup, one page to change later. Each game gets its own look, unless you want your style in all of them.

**[A building log and a clean-up](team/shared/builds.md):** scripts write down what was slow or failed, and old builds, tests and logs go when you say so.

**[Windows, Mac and Linux](team/shared/platforms.md):** pick one, two or all three at setup.

**Every game stays its own.** The team shares how we work, never a story or rules. The look is shared only if you pick a house style.

## 1.11

**[Three at once](team/shared/builders.md):** up to three jobs build side by side, sharing the work across Claude and Codex. One agent merges and compiles for everybody, and after five jobs the full check goes first.

**Swarm:** `/team-swarm` aims for eight agents, with twelve at most including checkers. Fewer jobs means fewer agents.

**Second PC:** `/team-second-pc` lets your other PC build while you sleep or work, and gives it back when you say wrap up.

**Keep going:** one yes to a plan is enough. The Lead keeps working within that plan and can move to a fresh chat when you request one.

## 1.9

**[Our people](team/shared/people.md):** each game has one page that remembers what you like and don't like in its characters, who is already in the cast, and which faces you picked. A new person shares the look and gets different bones, skin, age and hair. The `team-person` skill shows eight faces at once, and you pick by number.

**[MetaHuman by script](team/shared/metahuman.md):** the steps for a full-quality person with real skin, real eyes and a moving face, instead of a copy of the preview.

**[Tools for models](team/shared/original-art.md):** MetaHuman, Blender and Unreal each do what they're best at, in the background or through MCP, to save usage. No new subscriptions.

## 1.7

**[Directions page](team/shared/directions.md):** every chat looks up what you want now before it changes how something looks, sounds or plays. A new direction goes on the page in the same turn, together with what it replaces.

**[Model book](team/shared/model-book.md):** each model you approve gets a page and a checksum, so it can't be changed or swapped for an old version without anyone noticing. For a variation, a script compares the detail, materials and size with the original, and puts both in one picture with the same camera and light.

## 1.6

Each game gets one [shared board](team/shared/board.md) for its goal, work in progress, next jobs, questions for you and finished work. Every chat reads it first, takes a job before starting, and checks it off when it's done. A chat that picks up someone else's job puts its own name on it. The branch check points out work that isn't on the board and blocks a merge that skipped it. Finished jobs nobody checked off show up as out of date, and when two chats save at the same moment, both changes are kept. With three at once, or when GitHub doesn't answer, the script says exactly what to put back.

## 1.5

See the [audit](AUDIT.md) for findings and limits. The Lead can [check handoffs](team/shared/handoff.md) before spending a review. The [art workflow](team/shared/original-art.md) includes an optional local Blender export check. Each game opts into its own tools. Installing the team downloads no dependencies.
