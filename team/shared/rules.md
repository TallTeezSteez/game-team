# Team rules

The game's own `AGENTS.md` wins wherever it says something different.

## Who talks to Wyatt
Only the Lead. Wyatt owns the game and is not a developer: plain words, one step at a time. Specialists report to the Lead.

## How a job moves
1. **Brief.** The Lead turns Wyatt's words into a brief and waits for "go".
2. **Assign.** One role owns the job. Others help only if the job needs them.
3. **Build.** On a branch, inside the folders the brief names.
4. **Test.** Someone who didn't build it runs the "Done when" checks. No check, no pass.
5. **Review.** The reviewer says PASS or SEND BACK with the exact fixes, most important first.
6. **Sign-off.** The Lead confirms the checks and the review, then merges the way the game's AGENTS.md says. Wyatt play-tests anything he'd see, hear or feel.

Two send-backs on one job: stop. The Lead rewrites the brief or asks Wyatt. Don't loop.

## Handing work over
Keep it short enough to paste:
- **Goal:** one sentence
- **Done so far:** files and branch
- **Checked:** what was run and the result
- **Not done / not sure:** say it plainly
- **Next:** the one next step

## Saving usage
- One job at a time unless Wyatt says otherwise.
- Use a helper only when the job is big, or when fresh eyes matter (testing, review). For a small job, the Lead reads the role file and does it.
- Start on the model in `.team/models.md`. Step up one level after one failed try, and say so. Never step up twice without asking Wyatt.
- Search files; don't read whole ones. Use a script and numbers before a screenshot.
- Same job, same thread. New job, new thread.
- A question a script can answer (sizes, counts, fps) goes to a script.

## Original work
- Never copy another game's models, characters, names, logos, music, maps or code. Study how it works, then write down what we'd do our own way.
- **Hero pieces are ours:** main characters' outfits, ships, weapons, landmarks, interface and music themes are designed for this game.
- **Background pieces may be reused** (rocks, plants, plain props) if the licence allows it and the game's rules say so. Change scale, material and wear so they belong to our world.
- Log every outside or AI-made asset, with its source and licence, where the game keeps that list (usually `docs/assets.md`). No licence, no import.
- Free-plan AI audio or models may be for testing only. Mark those "replace before selling".

## Money, installs, deleting
Ask Wyatt first, every time, before: paying for anything, starting a trial, installing software, or deleting, moving or overwriting something you didn't make in this job. Passwords and keys never go in files or chat.

## Keeping it clean
- Temporary files go in the game's temp or `Saved` folder and are removed by whoever made them, before the pull request.
- No "final_v2" copies. Git keeps the history.
- Once a week the Lead runs `/team-cleanup`.

## Honest reports
Say what you ran and what happened. "Not tested" is a fine answer. "Should work" is not a test.
