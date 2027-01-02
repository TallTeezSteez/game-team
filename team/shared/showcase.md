# Save Point, the progress page

One page over every game, app and website the owner makes, like a game's load screen. The code is in the game-team repo, folder `savepoint/`, with its own README. It comes with the cheat sheet: game words with examples, and GitHub in plain language. It's a choice, made at setup or later (`Progress page` in `.team/my-team.md`).

**Nobody types progress into it,** and it never replaces the board. It reads GitHub with a key that can only read, which the owner makes and enters.

## What it takes from each game
- **The board** (`.team/board.md`): goal, questions, jobs and what's done. Keep its headings unchanged. Finished rows you clear away later stay in the page's own history.
- **Closed issues:** the ones closed as completed count as done.
- **`docs/milestones.md`:** the table with `Milestone`, `You can` and `State`. A state that starts with "Done" counts.
- **`Launcher/whats-new.txt`:** what's new to try, one `Name | what to do` per line.
- **`docs/showcase/`:** up to three pictures, `1.jpg` to `3.jpg`, newest first, 1920 wide, under 500 KB. Taken in the game, or concept art the owner approved. Keep them out of Git LFS: put `docs/showcase/*.jpg -filter -diff -merge` last in `.gitattributes`. The Lead refreshes them when a checked batch changes something you can see.
- **`Screenshots/` on pushed branches:** the 3 to 5 best pictures of each job, put there by whoever did the job (`.team/rules.md`). No shared folder or upload needed.
- **The list of PCs** (`.team/pcs.md`): which are on, busy or paused, under Settings. Never on stream.
- **Pull requests:** the ones that aren't drafts show as waiting for the owner. Give them a title a player would understand.

## Write the board so the page works well
- **A question with its answers:** `--ask "Keep the barn lines? They belong to the opening. Answers: Keep them / Change them"`. First the question, then one line of why. Up to four answers.
- **Links to the chats:** in T3 Code, `board.py` keeps a `Chats:` line at the top by itself, with a link to each chat that has a job. The T3 Code buttons use it, so keep your thread's name the same as in the table. In another app, a line `Lead chat: <link>` above Goal does it for the Lead.
- **Issue numbers:** put the job's issue in brackets in its name, and mention the job's number in a question about it, like `(#12)`. Then both buttons open the right place.
- **`(spoiler)` or `(private)`** in a question, job, goal, step or milestone keeps it off the stream.

## Storyboard and notes
The owner can link pages from a notes folder, like the storyboard and scene list, and show them full screen, one slide at a time. A frame on a board is a slide. A page is cut at `---` lines, or else at its headings. Start a scene's heading with its number, like `07 · The bridge`, and name its frame the same way: then the scene shows its picture.

## On a stream
The owner shows the same page with "Go on stream" on. Boards are plain words anyway: no keys, addresses or people's private things. Not sure whether something gives the story away? Mark it `(spoiler)`.

Answers the owner taps are a draft until the Lead puts them on the board (`--answered`).

Keep the page apart from a private to-do app: that one holds family, work and people. A new game joins under Settings on the page. An owner who has a progress page already keeps that one.
