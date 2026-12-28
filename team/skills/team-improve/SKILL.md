---
name: team-improve
description: Look back at how the building went and make the team itself better, with proof. Use when the owner asks for improvements, a look back or what went wrong, after a swarm, and in the weekly review.
---

# Make the team better

It improves **how we work, never what a game is**. Style, story, rules, look and sound belong to each game and stay out.

## Look back (about 15 minutes, one agent)
1. Run `.team/run.cmd pulse.py` on each PC that built (it reads that PC's building log too), then `usage.py --chats`. Read `.team/lessons.md`, the new rows in `.team/scoreboard.md`, and the send-backs in the last merged batches. Don't read whole threads.
2. Sort what you find: **snag** (came back, broke, collided), **waste** (done twice, waiting, too much reading, a strong model on simple work), **gap** (no rule, tool or role for it), **worked well** (keep it).
3. Look for the cause in the files or logs. A number is a hint. Say "likely" when you couldn't check it.
4. Pick **three at most**, the ones that cost the most. For each: what happened with its proof, the smallest change, what should get better, and how we'll see that. "Nothing worth changing" is a good answer.

## Look outside (once a month, or when something is slow by hand)
Send the `tool-scout` one question about the biggest waste, not "what's new". Official pages first. Something new has to beat what we have on a real job before it goes in.

## Change it
| It's about | Goes in |
|---|---|
| This game only | The game's `AGENTS.md`, after the owner's yes |
| Every game | A branch and pull request in the game-team repo. General words, no game names |

- **Try it on one job first** if it changes how work is done. Write the number before and after in `.team/lessons.md`. No better? Take it out again.
- **Cut before adding.** For each new rule find one to remove or shorten. Rules that every helper reads cost usage on every job.
- A rule that keeps being broken needs a script or a better place, not bolder letters.
- Never loosen on your own: checks by someone else, the owner's approvals, what is private, spending.
- Tell the owner in at most 8 lines: what went well, the three changes, what each should save, and what you need a yes for. He decides. A weekly run reports only.
