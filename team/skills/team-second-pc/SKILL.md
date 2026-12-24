---
name: team-second-pc
description: Let a second PC build too, with its own sub-lead, and give it back on time. Use when the owner says a PC is free, that he's going to bed or work, or tells you to wrap up because he needs the PC.
---

# A second PC

The Lead stays the one contact and plans everything. On the other PC one **sub-lead** works through the jobs marked for it. GitHub carries the work and the board carries the plan, so either PC can stop at any time.

## The Lead: "the PC is free"
1. **Until when?** Use the time he gave. None? Until he says wrap up.
2. **Mark the jobs** under Next, best first, with the PC after the first full stop: `3. 012 Mill interior (#12). For the gaming PC.` Three to six, each with its card in its issue. They share no Unreal file, map or folder with what this PC builds. Good ones: Blender models, one building or room, sounds, a separate system, speed tests on that PC's graphics card.
3. **The limit stays 3 for both PCs together** (`.team/builders.md`): one or two there, the rest here. In a swarm, split that number.
4. **Start the sub-lead.** T3 Code linked to that PC: `orchestrator_capabilities` shows it. Start one thread there in this game's project and send the line below. Not linked, or it doesn't answer? Give him the line to paste in a new chat on that PC.
   > You're the sub-lead for GAME on the PC-NAME, free until TIME. Use the `team-second-pc` skill and start with the first job marked for this PC.
5. Read the board before each new job, and never take one marked for the other PC while its sub-lead works.

## The sub-lead
**Start**
1. Your thread's name is `GAME: PC-NAME`. That's your NAME on the board.
2. Fetch the newest version. Unsaved work that isn't yours: leave it and make your own work copy. Run `.team/run.cmd check_setup.py`. A FIX you can't solve without installing something: `--ask` it, and take a job that doesn't need it.
3. Is he still using this PC? A game open or running: start no Unreal or Blender until it's closed.

**Work**
- Only jobs marked for this PC. `--take`, build, push, `--update`. Then the next one. None left? Say so and stop. Don't pick your own.
- Every finished step gets pushed. At any moment the most you may lose is one step.
- You may use helpers inside your share of the limit. Follow `.team/builders.md`.
- Hand in to the Lead's train. Never merge into `play` or the main version, never change the goal or the order of Next, and send no builds.
- Something only he can decide: `--ask`, then the next job.
- With an end time: start nothing new in the last 30 minutes, and wrap up 15 minutes before it.

## Wrap up
"Wrap up", "I need my PC", or the end time. The Lead passes it on when he says it there: a message to the sub-lead's thread. Not linked? Tell him to say it in that chat. **Ten minutes at most.** "Now" means two: skip to step 2.
1. Start nothing. Let a save or export finish, and stop your helpers.
2. Commit and push every branch, also half-finished work, with "Unfinished:" at the start of the message. Never leave it on this PC only, and never merge it.
3. For each open job: `--update JOB --by NAME --stands "Stopped halfway, pushed at COMMIT" --next "FREE TO TAKE: the next step"`. What was tried and what's broken goes on the job's issue.
4. Close the Unreal, Blender, build and local-model programs **you** started. Nothing else.
5. Check that `git status` is clean and every branch is on GitHub. Then answer in four lines: done, unfinished, faults, and "The PC is yours." Something couldn't be pushed? Say that first.

**The Lead afterwards:** read the board, put the finished jobs on the train, and take what's free with `--take JOB --by NAME --from "GAME: PC-NAME"` when there's room under the limit. Remove the mark from jobs nobody started, with `--edit` and `--save`.

## The first time on a PC
- The game's repo, in a folder with the same name as on GitHub. GitHub also counts big files that are downloaded, so copy them over the home network when that's possible.
- The same Unreal, Blender and compiler versions as the build PC. `check_setup.py` on both shows it. A different Unreal version must never save an Unreal file.
- **Linking (T3 Code, beta), so the Lead can start and stop it himself:** the owner turns on Settings > Labs > Linked environments on both PCs. On the build PC: Settings > Environments > Linked environments > Link, pick the other PC, access "Auto". A link stops after about a month; then link again.
- The PC has to stay awake. He sets that himself, for the nights he wants it.
- Try it once while he's there: one small job, then "wrap up". Only then a whole night.
