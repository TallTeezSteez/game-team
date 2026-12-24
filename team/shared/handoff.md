# Handing work over

For the Lead. The helper starts with no memory of your thread, so the card has to say it all, and nothing more.

## The job card (250 words at most)
Keep it in the issue or the pull request, so anyone can pick it up. Give the helper the same text.

```
Follow .team/roles/<role>.md and .team/rules.md.
GOAL: one sentence, what the player sees, hears or feels
JOB: its number on the board
SIZE: small / medium / large
BRANCH: name, from which commit
FOLDERS: the only ones you may change
SKILLS: the team skills this job needs, or none
READ: the exact files or sections that matter
REFERENCE: picture or page, or none
DONE WHEN: 3 to 6 checks
NOT IN THIS JOB: the nearby things to leave alone
DIRECTIONS: the words to look up with directions.py, or none
ALREADY KNOWN: what was tried, traps, earlier answers
```

Pick the skills yourself; a helper can't know which ones you expect. Anything shared between players needs `team-netplay`, for the builder and the tester. A helper that skipped one without a reason isn't done.

## Checkable cards for multi-step work
Use the issue as the source of truth. For complex work run `.team/run.cmd card.py` to print a JSON template. Fill it once in the issue, saving a working copy outside Git. Use a separate card per owner. Write the dependency, input and expected output in known. Use paths relative to the project and a real base commit.
- Before dispatch, `.team/run.cmd card.py <file>` renders the short card. Send that alone.
- Before review, record the full commit, each result and a proof path or reproduction in the issue. Run `.team/run.cmd card.py <file> --verify` from the installed team. It checks branch, scope and reported results. The tester inspects the proof. No script can judge whether the game feels good.
- If interrupted, leave the latest commit, passing checks, blocker and next action in the issue. A helper does that with `board.py --note`. The thread running the job also runs `board.py --update`. A thread that takes over the whole job runs `board.py --take` with `--from` first.

## Sending it in T3 Code
Works from a Claude thread or a Codex thread, to either side or to OpenCode.
1. First time in a thread, call `orchestrator_capabilities` for the exact provider ids, model names and effort options. Don't guess them.
2. Call `delegate_task` with:
   - `task`: the card
   - `title`: short, like "Cannon model #120"
   - `role`: `implementation`, `test`, `review`, `research` or `design`
   - `target`: `providerInstanceId`, `model`, and `options` for the effort, from `.team/models.md`. **Always fill in all three.** Left out, the helper gets your own expensive model and effort, also for a one-minute check
   - `isolation`: `worktree` if another job is running in this checkout, otherwise leave it out. A second Unreal checkout costs a lot of disk and a full build. How builders work side by side: `.team/builders.md`
3. Follow the tool response and current T3 instructions. Avoid status polling.
4. Return fixes to the builder with one short update. Every delegated review or re-check gets a fresh task with the card, findings and objections.

Use the native helper for supported same-provider work when directed by the host. Confirm model availability before routing.

A helper can't have more permission than your thread. A tester or reviewer isn't locked to read-only, so run `git status` after they finish.

**Same side, quick look-up:** your own built-in helpers are fine (`.claude/agents/` or `.codex/agents/`; Codex names use an underscore). Start them by role name, so they get the role's model, not yours.

**Missing a provider or tool?** Keep the card ready and report the gap. Never silently switch a requested provider or claim independent review.

Don't switch a running thread to the other side to save time. T3 passes over only part of the conversation. Send a card instead.

## When a side runs out
1. Check local commits, unsaved work and the remote branch before switching. Preserve the last working state.
2. Reset within a few hours and nothing else to do? Let T3 resume it at the reset.
3. Otherwise stop that task with `task_cancel`, update ALREADY KNOWN on the card, and send it to the other side on the same branch.
4. Both sides out? Local drafts and play-testing only.

## The local model
- Quick text in, text out: `.team/run.cmd ask_local.py "question" --file <path>`. It refuses while Unreal is open and frees the graphics card afterwards.
- Longer writing jobs: `delegate_task` to OpenCode with the local model, when Unreal is closed.
- It never edits code or Unreal files, and never checks work. Someone reads its drafts before they go in.
