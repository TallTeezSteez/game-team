# <Game name>: rules for every agent

Read this before doing anything. Only the Lead also reads PROGRESS.md.

## The game
<One sentence: what you do and how it feels.> The design is in docs/design.md, the look in docs/style.md.

## Where things live
- Engine: <Unreal version>, C++ project. Blender scripts in Source/Blender, Unreal scripts in Source/Python.
- The shared copy is on GitHub. The board says what's happening now (`.team/run.cmd board.py`). Issues hold the details of each job.
- Story: <notes app and folder, read only or may add (`.team/notes-app.md`)>. What's agreed is in docs/story.md.
- PROGRESS.md is the log. Only the Lead edits it.
- The owner isn't a developer: plain words, click-by-click steps.

## Approvals
The live queue is the board. Keep the owner's approvals and the limits that still hold here.

The first jobs: a grey-box of the core loop with a quick build command, then the Esc menu with full settings (`.team/settings.md`) and the F10 developer menu (`.team/dev-menu.md`).

## PCs
- Platforms: <Windows, Mac, Linux: which ones players get, and which computer makes and tests each (`.team/platforms.md`)>.
- Build PC: <name>. Unreal, builds and tests happen here.
- Play PC: <name>. The owner plays here. Quick builds reach it through the launcher. Agents build here only while he says it's free (`team-second-pc`).
- Launcher: <the team's, or a repo name, see `.team/launcher.md`>. Test version: `.team/run.cmd launcher.py test <folder>`. Official version: `.team/run.cmd launcher.py official <folder> --number <1.0>`, only when the owner says so.
- The local model runs only where Unreal is closed.

## How work flows
1. Branch per issue. Never commit to main.
2. Stay inside the job's folders. Unreal files (.uasset, .umap) can't be merged: never edit one another open job is using.
3. Check and push your job branch. Only the Lead or one named helper combines changes, updates `play` and sends a quick build (`.team/builds.md`). Quick build command: <none yet, make it one of the first jobs>.
4. Each batch gets its own branch from `play`, one pull request and the checks in `.team/lead.md`. The Lead writes the check line, runs `.team/run.cmd precheck.py --pr <number>`, merges and logs it.

## Speed
Target: <60 fps at 1440p on which card>. Measure before and after anything that can slow it down.
