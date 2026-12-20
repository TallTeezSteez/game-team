# <Game name>: rules for every agent

Read this before doing anything. Only the Lead also reads PROGRESS.md.

## The game
<One sentence: what you do and how it feels.> The design is in docs/design.md, the look in docs/style.md.

## Where things live
- Engine: <Unreal version>, C++ project. Blender scripts in Source/Blender, Unreal scripts in Source/Python.
- The shared copy is on GitHub. The board says what's happening now (`.team/run.cmd board.py`). Issues hold the details of each job.
- PROGRESS.md is the log. Only the Lead edits it.
- Wyatt owns the game and isn't a developer: plain words, click-by-click steps.

## Approvals
The live queue is the board. Keep Wyatt's approvals and the limits that still hold here.

The first two jobs: a grey-box of the core loop, then the pause and test menu (`.team/dev-menu.md`).

## PCs
- Build PC: <name>. Unreal, builds and tests happen here.
- The local model runs only where Unreal is closed.

## How work flows
1. Branch per issue. Never commit to main.
2. Stay inside the job's folders. Unreal files (.uasset, .umap) can't be merged: never edit one another open job is using.
3. Run `.team/run.cmd precheck.py`, push, open a pull request with what you did, what you checked and what's left.
4. Follow the check level in `.team/lead.md`. The Lead writes the check line, runs `.team/run.cmd precheck.py --pr <number>`, merges and logs it.

## Speed
Target: <60 fps at 1440p on which card>. Measure before and after anything that can slow it down.
