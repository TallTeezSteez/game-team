# My team settings

How the owner wants the team to work in this game. Change a word under "Yours", or tell your AI what you want different. Rather tap? Say "open my team settings": the page `savepoint/team-settings.html` in the game-team repo writes the message for you. Team updates never touch this file. `.team/run.cmd my_team.py` shows it and says when a value isn't understood.

| Setting | Yours | You can pick | What it does |
|---|---|---|---|
| Look across games | its own | its own, house style, ask me | "Its own": this game gets a look none of your others have. "House style": it shares your look on purpose. Story, map and rules are always this game's own |
| House style page | none | a page or link | The style page your games share, like the `docs/style.md` of the game you like best |
| Answers | short | short, teach me, full | "Teach me" explains each game-dev word and why it's done that way |
| Decide for me | small things | small things, most things, ask me everything | What the team decides by itself and tells you afterwards. "Ask first" in `.team/rules.md` always holds |
| Jobs at once | 3 | 1 to 3 | A swarm is separate: you ask for it each time |
| Folders | keep mine | keep mine, developer folder | One tidy place for all your projects (`.team/folders.md`) |
| Smallest PC | typical | small, typical, strong | The weakest PC your players may have. "Small": an old or thin laptop with 4 GB on the card. "Typical": 8 GB on the card and 16 GB of memory. "Strong": 12 GB or more. The team picks the art and the lowest graphics for it (`.team/pc-check.md`) |
| Progress page | none | none, this PC, home server | Save Point: one page over all your projects, with the cheat sheet (`.team/showcase.md`) |
| Second copy | none | a folder on another disk or the home server | Where files go that GitHub doesn't have. "What's only on this PC?" lists them, "make a second copy" copies them (`.team/builds.md`) |
| Also copy | none | folders outside the game, with commas | More to keep safe, like filmed movements or notes |
| Clean up by itself | list only | list only, yes | Asked again for each game, never copied from another. "Yes": each sent build clears the old ones, old test runs and old logs, in every work copy on that PC |
| Saves in old builds | keep | keep, clear | "Keep": an old build or test with saved games in it stays, and the list says so. "Clear": it goes like the rest. The game's own `Saved/SaveGames` is never touched. Not copied from another game either |
| Build folders | Saved | folders in `Saved`, with commas | Where this game keeps its `Builds`, `Releases`, `Friends`, `Delivery` and `Runs`. The clean-up looks nowhere else |
| Builds kept | 2 | 2 to 20 | The newest ones. Checked, held and running builds stay as well |
| Test runs kept, days | 3 | 1 to 60 | Pictures and logs of tests. With a `keep.txt` at least 14 |
| Unreal logs kept, days | 7 | 1 to 90 | Unreal's own logs. Crash reports stay at least 14 |
| Building log kept, days | 30 | 7 to 365 | The small log the team learns from (`.team/routines.md`) |
