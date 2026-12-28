---
name: team-swarm
description: Finish a pile of independent jobs fast with several agents at once, at the same quality as one careful agent. Use when the owner asks for a swarm, more agents or to use up the week. Start only with his go.
---

# Swarm

**The promise: the same result as one agent doing the jobs one by one, only sooner.** So every job keeps the same card, model level, "Done when" and check it would have had alone. Only the number of hands changes. Several agents do use more usage than one, because each has to read in. This page keeps that small. Tell the owner so before he says go.

Only he starts one. Read `.team/builders.md` first: its rules for builders, bundles and the train hold here too.

## 1. Is it a swarm job?
| Swarm | One agent, or two |
|---|---|
| Props, plants, outfits, each its own model | One feature, even a big one: its parts share too much |
| Sounds, icons, dialogue, item text | Saves, multiplayer, core systems |
| Separate buildings, rooms or shops | Ten small things in the same files: one bundle for one agent |
| Tests, small known faults in different places | Anything that waits for another job, or a look he hasn't chosen |

## 2. How many?
The smallest of these, never more than 8 at once unless he names a number, 12 at most, over all PCs and games together, checkers included:
- **Separate bundles** that share no files. Fewer bundles than agents? Use fewer agents.
- **Places left** after what already runs, and what both sides' usage can carry with a quarter kept for checks and fixes. Run `.team/run.cmd usage.py` for Codex. Ask him to type `/usage-limits` in a Claude thread.
- **What the train can take.** Compiling, Unreal and Blender go one after the other on a PC, so code swarms fill up at three to five. More agents then only wait. Text, icons and research can go wider.

Show him: how many agents, the bundles, which side and PC, what it may use, when it stops. He says go. If he already gave the number and the jobs, that is the go.

## 3. Prepare once, so nobody repeats it
- **One base.** Pick the commit, compile it, and give each builder a work copy where the game's quick code check already runs. Test that in one copy before starting the rest. A builder without a working check is guessing.
- **One swarm sheet** in an issue, a page at most: the base, the commands that work, facts everybody needs, traps, and which bundle owns which files. Cards point to it. Then no helper searches the whole project for the same answers.
- **Look up `directions.py` once** for each bundle and put the lines on its card.

## 4. Run it in waves
1. Start three or four. Add the rest after the first clean hand-ins.
2. One agent does nothing but the train. The others hand in, never merge, and don't talk to each other; questions go to the Lead.
3. A helper that finishes takes the next bundle **in the same area**, because it has already read in. Another area or a cleaned-up memory: a fresh helper.
4. **A wave is one batch,** in place of the five-job rule. When it's in, freeze it and start the full check. The next wave may build meanwhile. Never a third wave while the first is unchecked, also when the owner wants to play first: tell him the number that's waiting. In a build session (`team-session`) the check waits for his word; stop adding waves at three and tell him the same.
5. After each wave look at three things. More than one job in four sent back, two hand-ins waiting for the train, or usage running ahead of the plan: halve the number and fix the cause first.

Below the limits in `.team/builders.md`, or readings missing? Add nobody.

## 5. Stop
At his word, at the agreed time or when the jobs are finished, whichever comes first. At 10% weekly usage left on a side, save the rest for checks and fixes.

Start nothing new. Save progress and confirm everyone stopped before releasing places. A PC recall takes priority (`team-second-pc`). Run the train for ready jobs and start the check. Keep work copies until merged to main (`.team/builds.md`).

**A swarm is finished when its jobs are checked, not when they are built.** Then add one row to `.team/scoreboard.md`: agents, hours, jobs that passed, sent back, usage before and after. Compare it with the same kind of job done by one agent. If the swarm isn't faster, or its work comes back more often, use fewer next time. Snags go in `.team/lessons.md`, then `team-improve`.

## Using up the week
One big burst on the last evening hits the short limit. Two days before the weekly reset with more than a quarter left: tell him once, with a list of jobs that fit, and let him choose. Spread it over several short limits. Too few useful jobs is a good reason to leave usage unused. Never buy extra.
