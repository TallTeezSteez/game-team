# The board

One pinned GitHub issue in the game's repo. It holds the goal, what's being built, what waits for a test, what's next, what's waiting on the owner and what's done. Every branch, PC and agent sees the same copy. A file in Git would go out of date on every other branch.

**A job isn't finished until it's checked off here.** Update the board in the same turn as the work, before you answer the owner.

## Every agent, every time
Run `.team/run.cmd board.py` with one of these. NAME is your thread's name, JOB is its number, like `012`, or its exact name. Put a job's own issue in brackets in its name, like `Sails (#12)`. Under Next, the name ends at the first full stop. A number without brackets only mentions another job. A next part of a finished job gets its own name, like `Sails, part 2 (#12)`. To take a job from Next, use its number or exact name. `--update`, `--built`, `--done` and `--note` only look at unfinished jobs, and there `#12` works as JOB too.

| When | Add |
|---|---|
| Any new thread | nothing: read the board, then the job's issue |
| You start a job | `--take JOB --by NAME --branch B --stands "..." --next "..."` |
| You pick up a job another chat left | `--take JOB --by NAME --from "THEIR NAME"`. The row is yours from now on |
| Something changed, or you're stopping | `--update JOB --by NAME --stands "..." --next "..."` |
| Built and sent to the owner | `--built JOB --by NAME --stands "In play at COMMIT" --next "what it could break"`. It moves to Waiting for test |
| The test found a fault in it | `--take JOB --by NAME --stands "..." --next "..."`. It moves back to Doing now |
| It's in main, or finished another way | `--done JOB --by NAME --where "#12"`. It also closes the job's own issue, unless the board still names that issue |
| Only the owner can decide it | `--ask "Question? Why, in one line. Answers: A / B" --by NAME` |
| He answered, here or in any chat | `--answered "words from the question" --by NAME` |
| A step of the goal is proven | `--goal "words from the step" --by NAME` |
| He starts or ends a build or test session | `--session build`, `test` or `off`, with `--by NAME` (`team-session`) |
| You're a helper and your part is finished | `--note JOB "what's done, commit, what wasn't tested"` |

- **Taken already?** The script won't let you start it by accident. If its thread is still working, stop and tell the owner. Not sure? Look up its thread in T3 Code (`t3_thread_search`). For a second PC, first confirm the handoff in `team-second-pc`. Never take over blocked or unverified work. For other jobs, if it stopped or he sent you, take it over with `--from`, after reading its issue and last commit. Then it's yours to finish: the open steps, the checks and `--done`.
- **Stopping unfinished:** push your job branch, verify the remote commit, then use `--update`. If that fails, keep the copy and report where the work is. Put the details in a comment on the job's issue: latest commit, what passed, what's stuck, the next step.
- **Doing now holds only what somebody is building.** Built is `--built`, in the same turn. An older board gets the Waiting for test part with the first one. Rows there that are built already? Move them with `--built`.
- **After `--done`:** look at the goal and Next. Check off what this proved, and tell the owner the next job. He decides what the goal is; agents only check off its steps.
- **Helpers** never change a row, even when they're interrupted. They use `--note`, and the Lead updates the row from it. Read-only checkers put it in their answer instead.
- **"Looks out of date"** at the end of the page means someone forgot or stopped halfway. Fix it if it's your job. A quiet job that isn't waiting for anything goes before a new one from Next.

`precheck.py` points out a branch that isn't on the board, and `precheck.py --pr` won't pass it.

## What goes where
| Place | Holds |
|---|---|
| The board | Where everything is right now, one line per job |
| The job's own issue | The job card, decisions, proof and half-finished notes |
| `PROGRESS.md` | The log of finished work |
| `AGENTS.md` | Rules, and the owner's approvals that still hold |

Don't start another todo, goal or status file. Write plain words, because the owner reads it too. A plan isn't done, and "built" isn't "tested". No passwords, keys or server addresses. Keep about five rows in Done.

## Bigger changes
For Next (one numbered line per job), Watch out, or a new goal from the owner: `--edit <file outside the game>`, change only what's yours, then `--save <the same file> --by NAME`. The copy works once. Use a new file name for the next change. It refuses a change to another thread's job. If someone else saved in between, it stops and shows their change. Never paste over it.

GitHub can't lock a page. When two threads save at the same moment, the script puts both changes on it. When three or more do, or GitHub doesn't answer, it can only warn you: read the warning and put back what it names in the same turn. Something missing? On the board's GitHub page, **edited** at the top lists every earlier version.

## The first one
`.team/run.cmd board.py --new` makes and pins this page. Fill it from the open issues, pull requests, branches and the latest threads, not from memory.

```markdown
**One page that says where this game is right now.** New chat? Read this, then the issue for your job. How to keep it is in `.team/board.md`.

Last updated: not yet

## Goal

The big goal, in one sentence.

**Goal for now:** the next thing worth playing.

- [ ] A step that proves it

## Waiting on the owner

- [ ] Nothing yet.

## Doing now

| Job | Where it stands | Next step | Branch | Thread |
|---|---|---|---|---|

## Waiting for test

| Job | Where it stands | Next step | Branch | Thread |
|---|---|---|---|---|

## Next

1. The next job.

## Done

| When | What | Where |
|---|---|---|

## Watch out

- What hasn't been tested, and work saved on only one PC.
```
