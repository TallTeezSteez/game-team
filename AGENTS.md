# Working on the game team itself

This repo holds the team, not a game. `install.py` copies the team into each game.

- This repo is public. Write "the owner", never a name, also in pull requests and commit messages. Nothing private goes in.
- The owner isn't a developer. Plain words. He doesn't use GitHub himself: branch, open the pull request, run the tests, and merge once he says go.
- `team/shared/`, `team/roles/`, `team/skills/` are the source. `team/roster.json` sets each role's model level and the model names. Everything in a game is built from these.
- Keep it general. Facts about one game belong in that game's AGENTS.md. The team shares ways of working, never a story or rules, and a look only when an owner picks a house style in `.team/my-team.md`. Games mustn't end up alike by accident.
- An improvement needs a real snag, waste or gap behind it, and a way to see that it helped (`team-improve`).
- No favourites between Claude and Codex. A change to a role's `first` in the roster needs a reason in `why`.
- `rules.md` is read by every helper on every job. Lead-only things go in `lead.md`, `handoff.md` or `pipelines.md`.
- Keep it short. Role descriptions load into every thread of every game; role files load each time that role runs. Cut a line before adding one.
- Add a role only when a job keeps coming up that no role covers.
- Before merging: `python -m unittest discover tests` passes, also on GitHub for Windows, Mac and Linux (the checks on the pull request), and `python install.py <a game> --check` lists only what you meant to change.
- A change over about 100 lines gets a review from the other side before merging: Codex reviews what Claude built, Claude what Codex built. Fix what it finds, then merge once the owner says go.
- `launcher/` and `savepoint/` are finished for now: repairs only, no new features, until the owner says otherwise. Time goes to the team and the games.
- Raise `VERSION` with each change that games should pick up.
- `brief` and the words "the owner" and "Lead" are used across files. `board.py` and `directions.py` look for "the owner" in page headings, and also accept a game's page that has a name there. Search before renaming anything.
