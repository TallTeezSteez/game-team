# The board

One pinned GitHub issue in the game's repo. It holds the goal, what's being done, what's next, what's waiting on Wyatt and what's done. Every branch, PC and agent sees the same copy, so a new thread knows where things are. A file in Git would go out of date on every other branch.

## What goes where
| Place | Holds |
|---|---|
| The board | Where everything is right now, one line per job |
| The job's own issue | The job card, decisions, proof and half-finished notes |
| `PROGRESS.md` | The log of finished work |
| `AGENTS.md` | Rules, and Wyatt's approvals that still hold |

Don't start another todo, goal or status file.

## Who and when
The thread running a job keeps that job's row. Helpers with a job card leave the board alone and report to their Lead.

1. **Starting:** run `python .team/board.py`, then read the job's issue. Another thread has the job or its branch? Stop and tell Wyatt.
2. **Update it** when you start a job, stop with it unfinished, need an answer from Wyatt, get that answer, or merge.
3. **Stopping unfinished:** push the branch. Comment on the job's issue with the latest commit, what passed, what's stuck and the next step.
4. **Merged:** move the row to Done, in the same turn. Keep about five rows there.

## How
1. `python .team/board.py --edit <file outside the game>`
2. Change only your own rows.
3. `python .team/board.py --save <the same file> --by "<this thread's name>"`

If someone else saved in between, it stops and shows their change. Copy the board again and redo your rows. Never paste over it.

Write in plain words, because Wyatt reads it too. Say what's true now: a plan isn't done, and "built" isn't "tested". No passwords, keys or server addresses.

## The first one
`python .team/board.py --new` makes and pins this page. Fill it from the open issues, pull requests, branches and the latest threads, not from memory.

```markdown
**One page that says where this game is right now.** New chat? Read this, then the issue for your job. How to keep it is in `.team/board.md`.

Last updated: not yet

## Goal

The big goal, in one sentence.

**Goal for now:** the next thing worth playing.

## Waiting on Wyatt

- [ ] Nothing yet.

## Doing now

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
