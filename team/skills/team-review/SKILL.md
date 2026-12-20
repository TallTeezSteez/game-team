---
name: team-review
description: Get finished game work checked by someone who didn't build it, from the other AI (Claude or Codex) when it has usage left. Use when the owner asks for a second opinion, or on medium and large jobs.
---

# Check finished work

1. Check a whole batch at once, the way `.team/builds.md` says, not each job. Run `.team/run.cmd precheck.py`. Fix what it finds first.
2. Pick the checker: `tester` for medium jobs, then `reviewer` as well for large ones. Use the other side than the builder if it has usage, otherwise a fresh thread on the same side.
3. Send a short card with `delegate_task`, the way `.team/handoff.md` says: the goal, the "Done when" checks, where the proof is, the branch and its base, the reference, the skills the job needed, and "Follow `.team/roles/<tester or reviewer>.md`. Change nothing."
4. Check each must-fix against the real files. The checker can be wrong; say which ones you turned down and why.
5. Send all real fixes to the builder in one message. A fresh review task checks fixes and affected regressions.
6. Write the result and the CHECK line (see `.team/lead.md`) in the pull request, and tell the owner in a line or two.

If the builder and checker still disagree on something that matters, the owner picks. Give him the choice in plain words.
