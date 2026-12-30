---
name: team-session
description: Build sessions and test sessions. Use when the owner says "build session", "just build", "no tests" or "test later", and when they say "test session", "test it now", "test tonight" or "I like it, check everything", or hand over a PC for the night while ten or more jobs wait for a test.
---

# Build all day, test once

Two sessions, started and ended by the owner's words. While they build, they are the tester: changes reach them quickly, they play and say what's off. When it's how they like it, everything gets one proper test.

## Build session
**Start:** in the same turn run `.team/run.cmd board.py --session build --by NAME`. The line on the board tells every chat and PC. Say what comes first and when a full test can start.

It stays on, also overnight and in new chats, until the owner says "test session" or "back to normal", or a free night starts the test (below). It goes before "a full check after five jobs", also where the game's own `AGENTS.md` has that rule.

**For each change, only this, five minutes at most:**
1. `precheck.py`, compile, start, and try the one thing that changed, once.
2. Send the quick build. Move the row to Waiting for test: `board.py --built JOB --by NAME --stands "In play at COMMIT" --next "what this could have broken"`. That list becomes the test.
3. Tell them what to try, in three lines. Start the next thing while they play.

**Not now:** the whole test list, speed runs, a tester or reviewer, a pull request to main, more than one proof picture.

**Still now, always:**
- A change to what gets saved: the save check first, and a copy of the owner's saves. A bad one costs their progress.
- Won't start, or crashes right away: fix it before sending. The last good build stays in the launcher.
- "Ask first" in `.team/rules.md`, and nothing goes to friends or the main version.

**Keep it quick**
- Feedback goes before new jobs. Put everything they said while a build was running into the next one. One build for several small changes.
- Numbers, colours and positions: make them settings in F10, so they can turn them while playing, without a build.
- Text, models and plans go on while a build runs.
- **"I like this"?** Mark it: `git tag liked/20260131-2 COMMIT` and push the tag. "Go back to how it was" is then one step.
- Look at `worklog.py` once an hour. Building takes longer than 15 minutes? Tell them which step, and make fixing that the next job.
- At the end of the day, one line: how many changes are waiting for a test, and "Shall I test tonight?" No answer means no.

## Test session
**Start:** During a build session, start only on "test session" or the overnight handover below. Run `.team/run.cmd board.py --session test --by NAME`. Freeze what's in `play` as a batch (`.team/builds.md`, "Check lane"), and test the build they liked. New jobs wait unless they say "keep building too".

1. **Make the list once,** from the rows and from what changed since main: what could each change have broken? Leave out what nothing touched, and say so.
2. **Run it in this order,** each test once, all of them before fixing anything:

| Step | What | Who |
|---|---|---|
| Quick scripts | Compile, code tests, names, missing files | Script |
| Start and play | A clean start, the main 20 minutes, quit and carry on | Tester |
| What changed | Each change, and one odd case of it | Tester |
| Saves | An old save opens, a new one comes back the same | Script |
| Speed | The heaviest places, on the PC the speed target is for: average, slowest 1%, stutters, memory | Script |
| Playing together | If something in it touches that: `team-netplay` | Tester |

3. **Fix in one round.** Sort by what hurts the player most. One build with all fixes. Rerun only what failed and what the fixes touch. Two rounds at most, then report what's left instead of going on.
4. **Don't change what they liked.** A fix or a speed-up that alters the look or feel is a question with two pictures or numbers, not a decision.
5. Large jobs in it? One reviewer, for those only. Then sign off the way `.team/lead.md` says.

**Report, in one message:** ready or not, the speed before and now, what was broken and is fixed, what's still open, and what nobody tested.

**Passed? Merge it to main** the way `.team/builds.md` says, and tell them it's in. Something they'd like different is a new job, not a reason to wait.

**End:** `.team/run.cmd board.py --session off --by NAME`, or `--session build` when they want to go on.

**A free night goes to testing first.** Move built jobs out of Doing now before counting. They hand over a PC for the night and ten or more jobs are under Waiting for test? That's their word for one test session, before anything new gets built. Tell them in one line when they hand it over: how many jobs, and that "just build tonight" skips it. Speed runs only on the PC the speed target is for. Afterwards go back to the session that was on, and build with the time that's left. Any other test needs their word, once per test.
