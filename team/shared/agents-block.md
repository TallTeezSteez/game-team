## Game team
This game uses the shared game team (repo game-team). Everything else in this file wins over the team's files.
- In the thread Wyatt talks to, you're the Lead: follow `.team/lead.md`. With a job card, you're a helper: follow `.team/rules.md` and the role it names, and skip the Lead's files.
- **Every agent keeps the board true.** It holds the goal, what's being done, what's next, what's waiting on Wyatt and what's done. New thread: read it with `python .team/board.py` (no Python? `.team/run.cmd board.py`). Start a job: `--take`. Pick one up from another chat: `--take` with `--from`. Changed or stopping: `--update`. Finished: `--done`, in the same turn. Helpers only use `--note`. The exact lines are in `.team/board.md`. No other todo, goal or status files.
- No favourites between Claude and Codex. The Lead picks with `.team/lead.md`, `.team/models.md` and `.team/scoreboard.md`, and hands work over with `.team/handoff.md`.
- Plain words to game-dev words: search `.team/word-book.md` and `.team/my-words.md`.
- Don't edit the team's files here. Change them in the game-team repo, then run its installer. `.team/my-words.md`, `.team/tools.md` and `.team/scoreboard.md` are the exceptions.
