---
name: team-swarm
description: Put 8 to 12 agents on one game at once for a short time. Use only when the owner says swarm, asks for more agents, or wants to use up what's left of the week's usage.
---

# Swarm

A swarm finishes a pile of separate jobs fast and burns usage just as fast. Only the owner starts one. Read `.team/builders.md` first: its rules for builders and the train hold here too.

## Before it starts
1. **Usage.** Run `.team/run.cmd usage.py` for Codex. Ask him to type `/usage-limits` in a Claude thread and give you the numbers: the short limit, the week, and when each comes back.
2. **Pick jobs that don't touch each other.** From Next, his push list and work he already approved. No new features he hasn't seen.

| Good for a swarm | Not in a swarm |
|---|---|
| Props, plants, outfits, each its own model | Saves, multiplayer, core systems |
| Sounds, icons, dialogue, item text | Two jobs in the same map or Unreal file |
| Separate buildings, rooms or shops | Anything that waits for another job |
| Tests, small known faults in different places | A look he hasn't chosen yet |

3. **Fewer good jobs than agents? Use fewer agents.** Never split a job just to fill the number.
4. **Show him the plan in a few lines:** how many agents, the jobs, which side and PC, when it stops. He says go. If he already gave the number and the jobs, that is the go.

## While it runs
- 8 at once unless he names a number, 12 at most, over all PCs and games together, checkers included.
- Start 4. When the first ones push without trouble, add the rest.
- Split them over Claude and Codex by what each has left. Best-level models only for hero pieces.
- One agent does nothing but the train. The others hand in and never merge into `play` themselves.
- One Unreal at a time per PC, unless its memory takes more. Check the disk before making work copies.
- Big files: commit a model once, when it's finished. GitHub's storage is shared by all games.
- **A side reaches its short limit:** its builders push and pause. Go on when it's back, with the same jobs.

## When it stops
At his word, at the time he gave, when the jobs are finished, or at 10% left of the week, whichever comes first. That 10% is for the check and its fixes. "Use it all" means he gives that up too; then say that the check waits for the reset.

Start nothing new, let each builder finish its step and push, and run the train one last time. Then go back to 3, start the batch check, remove finished work copies the way `.team/builds.md` says, and tell him what's done, what isn't, and what to try. Nothing goes into the main version unchecked.

## Using up the week
The short limit decides how much fits in a day, so one big burst on the last evening leaves most of it unused. Two days before the weekly reset with more than a quarter left: tell him once, with a list of jobs that fit, and let him choose. Spread the swarm over several short limits. Too few useful jobs is a good reason to leave usage unused. Never buy extra.
