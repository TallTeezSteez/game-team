# More than one job at once

The Lead puts this page on every parallel builder's READ line. Each job has one branch and one thread responsible for its board row.

## How many
| | Building at once | When |
|---|---|---|
| Normal | 3 | Up to three unless the owner sets a lower limit |
| Swarm | 8, and 12 at most | Only when he asks for it: the `team-swarm` skill |

- Share one limit across games, PCs, Claude and Codex. Between PCs the list has the shares (`.team/pcs.md`). When several games are active, agree fixed shares with the other Leads, including who runs the batch check, and record them under Watch out on each board. Count running jobs and reserved places once. If a share is unclear, don't add work.
- Normally count active build jobs, with one batch check alongside. In a swarm count everyone working, including Leads, the agent combining changes and checkers.
- **Fewer is fine.** Three is the normal ceiling. Two jobs that need the same files go one after the other.
- Take turns with Unreal and Blender on each PC. Two PCs can each have their own open, on different files. Leave other jobs' programs open. Keep the local model off while Unreal is open.

**Bundle small jobs.** Every helper first reads the rules, the role and the code around its job. For a ten-line change that costs more than the change. Put three to six small jobs in the same files or area on one card, for one helper on one branch, and hand them in together. Each keeps its own "Done when". Something big or risky stays alone.

## The short limit
Each side has a limit that comes back every few hours, next to the weekly one. Running into it stops every builder on that side halfway.
- Spread work across available sides, following the Lead's model choices.
- Give each builder the level from `.team/models.md`, not your own model.
- Below 20% left in the short window or on a short-limit warning, pause new work on that side until reset. At 10% left for the week, reserve that side for checks and fixes. Save work before pausing.
- Hit it anyway? Follow "When a side runs out" in `.team/handoff.md`.

## Every builder
- Use the card's branch and base in a clean work copy reserved for your job. Commit finished steps, run the card's precheck and push only that branch when it passes. Report anything saved only locally.
- **New things go in their own files and folders.** Leave shared files to one named job. Tell the Lead what needs connecting.
- **Prove your check works before you write.** Run the game's quick code check once on the untouched base. It fails there? Tell the Lead now, don't hand in "check skipped" at the end.
- **One owner for each Unreal file.** `.uasset` and `.umap` can't be merged.
- Need another change? Ask the Lead for an updated base from `play`. Never pull in another builder's unfinished branch.

## The train
1. Each builder hands in the exact pushed commit, its checks and what to try. Lists everybody adds to, like what's new, the log and shared docs, are not on its branch: the line goes in the hand-in, and the train writes them all at once. Leave unfinished jobs out.
2. Only one agent per game, the Lead or a named helper, combines those commits in a separate work copy based on the latest `origin/play`.
3. Follow the build lane in `.team/builds.md` once for the group. Send faults back to the builder. If `play` moved, combine again and recheck affected work. Never force a push.
4. Only that agent updates `play` and sends the build. The Lead updates the rows and starts the batch check when due.
