# <Game name>: rules for every agent

Read this before doing anything. Only the Lead also reads PROGRESS.md.

## The game
<One sentence: what you do and how it feels.> The design is in docs/design.md, the look in docs/style.md.

## Where things live
- Engine: <Unreal version>, C++ project. Blender scripts in Source/Blender, Unreal scripts in Source/Python.
- The shared copy is on GitHub. Issues are the work list.
- PROGRESS.md is the log. Only the Lead edits it.
- Wyatt owns the game and isn't a developer: plain words, click-by-click steps.

## Queue, in order
1. Grey-box of the core loop.
2. Pause and test menu, first version (`.team/dev-menu.md`).

The Lead keeps this up to date.

## Push list
Approved jobs for leftover usage at the end of the week. Empty for now.

## PCs
- Build PC: <name>. Unreal, builds and tests happen here.
- The local model runs only where Unreal is closed.

## How work flows
1. Branch per issue. Never commit to main.
2. Stay inside the job's folders. Unreal files (.uasset, .umap) can't be merged: never edit one another open job is using.
3. Run `python .team/precheck.py`, push, open a pull request with what you did, what you checked and what's left.
4. Someone who didn't build it checks it. The Lead writes the check line, runs `python .team/precheck.py --pr <number>`, merges and logs it.

## Speed
Target: <60 fps at 1440p on which card>. Measure before and after anything that can slow it down.
