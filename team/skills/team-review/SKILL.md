---
name: team-review
description: Get a second opinion from the other AI company's model before signing off big game work (Codex checks Claude's work, Claude checks Codex's). Use for large or risky pieces only.
---

# Second opinion

Worth it for: a new core system, hero art, save or multiplayer code, or anything costly to redo. Skip it for small jobs. It's read-only, and it counts as a job: don't run it while another Codex job is going if the game allows only one.

1. Commit the work to its branch, so there's a clear set of changes to look at.
2. Write a short request: the goal, the "Done when" checks, the reference, the branch and its base, and "Follow `.team/roles/reviewer.md`. Change nothing. Answer PASS or SEND BACK."
3. Send it to the other side:
   - From Claude to Codex: `codex exec --sandbox read-only "<request>"`
   - From Codex to Claude: `claude -p "<request>" --permission-mode plan`
   - If that command isn't there, isn't signed in or fails once, don't fight it. Give Wyatt the request to paste into the other agent's thread.
4. Check each point against the real files before acting on it. The other model can be wrong.
5. Fix what's true. Tell Wyatt in one or two lines what it caught and what you turned down, and why.

One round. If the two still disagree on something that matters, Wyatt picks; give him the choice in plain words.
