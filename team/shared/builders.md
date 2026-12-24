# More than one job at once

For the Lead, and for every helper that builds while others do. One builder uses the least. More builders finish sooner, but they share one usage limit and one set of files.

## How many
| | Building at once | When |
|---|---|---|
| Normal | 3 | Always, unless the owner says otherwise |
| Swarm | 8, and 12 at most | Only when he asks for it: the `team-swarm` skill |

- **The number is for everything together:** both sides, every PC and every game that's running. They all drink from the same Claude and Codex limits. A second PC gives more room to work, not more usage.
- A job counts while an agent builds it. One batch check may run beside the three. In a swarm, checkers count too.
- **Fewer is fine.** Three is a ceiling. Two jobs that need the same files go one after the other.
- **Unreal:** as many editors, games and compiles at once as the PC's memory takes, usually one. The other builders do code, Blender scripts, sound or words meanwhile.

## The short limit
Each side has a limit that comes back every few hours, next to the weekly one. Running into it stops every builder on that side halfway.
- Spread the builders over Claude and Codex when both have usage. Three on one side empty it three times as fast.
- Give each builder the level from `.team/models.md`, not your own model.
- Codex under 20% in `usage.py`, or a Claude warning about the limit: start nothing new on that side until it's back. What's running finishes its step and pushes.
- Hit it anyway? Follow "When a side runs out" in `.team/handoff.md`.

## Every builder
- **Your own work copy and your own branch,** the one on your card. Commit and push every step that works, so a limit or a restart loses nothing.
- **New things go in their own files and folders.** In a file others use too, add only the lines that hook yours in, and name them in your answer.
- **One owner for each Unreal file.** `.uasset` and `.umap` can't be merged.
- **Bring in others' work when you start, and when you need something from it.** Not after every change: that's a merge and a compile each time.
- **Prove your own change once.** The Lead makes the builds and runs the big checks.
- Wait your turn for Unreal and Blender. Never close a program another job started.

## The train
Compiling and merging are what slow a group down, so do them once for everybody.
1. A builder is done: pushed, its own check passed. It says which tests to run and what to look at.
2. One agent, the Lead or one helper, merges everything handed in on one branch, in its own work copy.
3. It compiles once, runs those tests and looks at the result. A fault goes back to its builder in one message.
4. It works? Into `play`, and one quick build for the owner.
5. **Five jobs in `play` without a full check: that check goes first** (`.team/builds.md`). No new job starts until it's running, also at night. Hundreds of unchecked changes hide where a fault came from.
