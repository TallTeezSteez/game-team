# Handing work over

For the Lead. The helper starts with no memory of your thread, so the card has to say it all, and nothing more.

## The job card (250 words at most)
Keep it in the issue or the pull request, so anyone can pick it up. Give the helper the same text.

```
Follow .team/roles/<role>.md and .team/rules.md.
GOAL: one sentence, what the player sees, hears or feels
SIZE: small / medium / large
BRANCH: name, from which commit
FOLDERS: the only ones you may change
READ: the exact files or sections that matter
REFERENCE: picture or page, or none
DONE WHEN: 3 to 6 checks
NOT IN THIS JOB: the nearby things to leave alone
ALREADY KNOWN: what was tried, traps, earlier answers
```

## Sending it in T3 Code
Works from a Claude thread or a Codex thread, to either side or to OpenCode.
1. First time in a thread, call `orchestrator_capabilities` for the exact provider ids, model names and effort options. Don't guess them.
2. Call `delegate_task` with:
   - `task`: the card
   - `title`: short, like "Cannon model #120"
   - `role`: `implementation`, `test`, `review`, `research` or `design`
   - `target`: `providerInstanceId`, `model`, and `options` for the effort, from `.team/models.md`
   - `isolation`: `worktree` if another job is running in this checkout, otherwise leave it out. A second Unreal checkout costs a lot of disk and a full build.
3. **Don't wait or poll.** End your turn. T3 wakes your thread with the answer. Checking on it re-reads your whole thread for nothing.
4. Follow-up or send-back: `t3_thread_send` to the same child. If it has been quiet for over an hour or its thread is long, start a fresh one with an updated card; that costs less.

Always name the model. Left out, the child copies yours, which is usually the most expensive one.

A helper can't have more permission than your thread. A tester or reviewer isn't locked to read-only, so run `git status` after they finish.

**Same side, quick look-up:** your own built-in helpers are fine (`.claude/agents/` or `.codex/agents/`; Codex names use an underscore).

**No `delegate_task` in this thread?** Check the other provider is on in Settings > Providers. Until then: `codex exec --sandbox read-only -m <model> "<card>"` from Claude, or `claude -p --model <model> --permission-mode plan "<card>"` from Codex, for checks only. If that fails once, give Wyatt the card to paste.

Don't switch a running thread to the other side to save time. T3 passes over only part of the conversation. Send a card instead.

## When a side runs out
1. Its finished steps are already pushed (that's a team rule). Look at the branch.
2. Reset within a few hours and nothing else to do? Let T3 resume it at the reset.
3. Otherwise stop that task with `task_cancel`, update ALREADY KNOWN on the card, and send it to the other side on the same branch.
4. Both sides out? Local drafts and play-testing only.

## The local model
- Quick text in, text out: `python .team/ask_local.py "question" --file <path>`. It refuses while Unreal is open and frees the graphics card afterwards.
- Longer writing jobs: `delegate_task` to OpenCode with the local model, when Unreal is closed.
- It never edits code or Unreal files, and never checks work. Someone reads its drafts before they go in.
