# Routines

Jobs that run by themselves. The Lead offers these to the owner once and sets up only the ones he says yes to, with T3 Code's `schedule_task`. Use `freshSession`, so a run never re-reads an old thread. They report; they don't build, delete or merge.

| Routine | When | Model |
|---|---|---|
| Morning summary | Workdays, before the owner is up | quick |
| Weekly look back | Once a week, after the busiest day | standard |

**Morning summary**
> Run `.team/run.cmd board.py`, then read the open issues and open pull requests. Don't open anything else. Tell the owner in at most 8 short lines: what finished since yesterday, what's waiting on him, which pull requests still have no check by someone else, the one next job, and any row on the board that looks out of date. Plain words. Change nothing.

**Weekly look back**
> Use `team-improve`, "Look back" only, for the last 7 days. Nothing was built? Say so and stop. Tell the owner in at most 8 short lines what went well, the three biggest snags or wastes with their proof, and the smallest change for each. Plain words. Change nothing.

Cleaning up isn't a routine. It happens with every new build (`.team/builds.md`).

## The building log
Scripts write one line for each check, sent build and clean-up: when, how long, passed or not, and the first real error. Run the game's build and test commands through it too, and they're in it: `.team/run.cmd worklog.py run build -- <command>`. The output on the screen stays the same. Use one short word for each kind, like `build`, `cook` or `test`, so they can be compared.

`.team/run.cmd worklog.py` shows it in a few lines: what fails, what takes long, which error keeps coming back. `pulse.py` and `team-improve` read it. It's in `.git/team-log/` of the game's main folder, where nothing can go to GitHub, and drops days older than 30. What's worth remembering goes in `.team/lessons.md`, which stays.

A scheduled run needs the PC awake with T3 Code running. Missed ones run when it's back.

## Buttons
`t3.json` adds free buttons to the project in T3 Code, under its actions: show the board, check my branch, usage left, clean-up list, old builds, what's only on this PC, building log, my settings, and team check. They run scripts, so they use no Claude or Codex usage.
