---
name: brief
description: Translate a spoken game idea or wish, or enhance a rough prompt, into a testable game-dev brief. Use before building a new idea, never for an already approved job or a helper card.
---

# Brief

Keep the owner's intent. For translation or prompt polishing alone, return the rewritten prompt and stop. For a new idea, show the brief and wait for "go". Neither request authorizes a build.

**First** read the game's AGENTS.md and `.team/lead.md`. Reuse the Lead's `words.py` matches. The game's `.team/my-words.md` wins over `.team/word-book.md`. Check intent in context, especially negatives. If two meanings change the work, ask one question with a best guess.

**For a brief** check the reference, board, open issues and affected files. Pick the matching rows of `.team/pipelines.md` and use their proof in the checks. Keep guesses separate from requirements.

**The brief, short and in plain words** (proper term in brackets the first time):
1. **Goal:** what the player sees, hears or feels.
2. **Reference:** the picture or "none".
3. **In / not in:** what this job covers, and the nearby things it doesn't.
4. **Size, who and where:** small, medium or large; role and model, picked with the steps in `.team/lead.md`; folders. Split it if it's more than one job, and give the order.
5. **Done when:** 3 to 6 checks someone else can test, including speed for anything visual.
6. **How you check it:** click by click.
7. **Questions:** 3 at most, only if the answer changes what gets built, each with a suggested answer.

**Then, only if needed:** how you read his wording, gaps you filled, anything that hurts the look, speed or scope with a better way.

**On "go"** reuse or create the issue and board entry. Follow `.team/handoff.md`. Carry the agreed wording and term into GOAL, relevant skills into SKILLS and checks into DONE WHEN. Follow the pipeline through the batch checks in `.team/builds.md`.
