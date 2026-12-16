# Routines

Jobs that run by themselves. The Lead offers these to Wyatt once and sets up only the ones he says yes to, with T3 Code's `schedule_task`. Use `freshSession`, so a run never re-reads an old thread. They report; they don't build, delete or merge.

| Routine | When | Model |
|---|---|---|
| Morning summary | Workdays, before Wyatt is up | quick |
| Push check | 2 days before each side's weekly reset | quick |
| Weekly tidy | Once a week, at a quiet time | quick |

**Morning summary**
> Read the open issues, open pull requests, and the job queue in AGENTS.md. Don't open anything else. Tell Wyatt in at most 8 short lines: what finished since yesterday, what's waiting on him, which pull requests still have no check by someone else, and the one next job. Plain words. Change nothing.

**Push check**
> Run `python .team/usage.py`. If Codex has a quarter or more left and resets within 2 days, list the first 3 jobs on the push list in AGENTS.md and ask Wyatt for a go. Also ask him to type /usage-limits for Claude. If less is left, say that in one line and stop. Change nothing.

**Weekly tidy**
> Run `python .team/cleanup.py` and `python .team/check_setup.py`. Give Wyatt a short list, biggest first: what it is, how big, remove, keep or look first. Say which issues look finished but are still open. Change nothing.

A scheduled run needs the PC awake with T3 Code running. Missed ones run when it's back.

## Buttons
`t3.json` adds free buttons to the project in T3 Code, under its actions: check my branch, usage left, clean-up list, and team check. They run scripts, so they use no Claude or Codex usage.
