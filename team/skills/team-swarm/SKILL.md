---
name: team-swarm
description: Plan a short burst of independent jobs when the owner asks for a swarm, more agents or to use up the week. Start only with his go.
---

# Swarm

A swarm finishes a pile of separate jobs fast and burns usage just as fast. Only the owner starts one. Read `.team/builders.md` first: its rules for builders and the train hold here too.

## Before it starts
1. **Usage.** Run `.team/run.cmd usage.py` for Codex. Ask him to type `/usage-limits` in a Claude thread and give you the numbers: the short limit, the week, and when each comes back.
2. **Pick approved jobs that don't touch each other.** Check Next against the agreed plan.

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
- Start with up to four agents within the available share, counting those already working. Add the rest after the first clean pushes. Leave room for checks.
- Split work by available usage. Follow the role levels in `.team/models.md`.
- One agent does nothing but the train. The others hand in and never merge into `play` themselves.
- Check disk space first. Follow `.team/builders.md` for program use and short limits. Recheck usage before expanding and between groups. Pause expansion if readings are missing.

## When it stops
Stop at his word, at the agreed time or when the approved jobs finish, whichever comes first. At 10% weekly usage left on a side, save the rest for checks and fixes. If neither side can build, end the swarm.

Start nothing new. Save progress and confirm everyone stopped before releasing places. A PC recall takes priority (`team-second-pc`). When allowed, run the train for ready jobs and start the batch check within normal limits. Report pending work. Keep work copies until merged to main (`.team/builds.md`).

## Using up the week
The short limit decides how much fits in a day, so one big burst on the last evening leaves most of it unused. Two days before the weekly reset with more than a quarter left: tell him once, with a list of jobs that fit, and let him choose. Spread the swarm over several short limits. Too few useful jobs is a good reason to leave usage unused. Never buy extra.
