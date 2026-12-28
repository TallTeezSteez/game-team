# Save Point, the progress page

One page over every game, app and website the owner makes, like a game's load screen. The code is in the game-team repo, folder `savepoint/`, with its own README. It comes with the cheat sheet: game words with examples, and GitHub in plain language. It's a choice, made at setup or later (`Progress page` in `.team/my-team.md`).

**Nobody types progress into it,** and it never replaces the board. It reads GitHub with a key that can only read, which the owner makes and enters.

## What it takes from each game
- **The board** (`.team/board.md`): goal, questions, jobs and what's done. Keep its headings unchanged.
- **`docs/milestones.md`:** the table with `Milestone`, `You can` and `State`. A state that starts with "Done" counts.
- **`Launcher/whats-new.txt`:** what's new to try, one `Name | what to do` per line.
- **`docs/showcase/`:** up to three pictures, `1.jpg` to `3.jpg`, newest first, 1920 wide, under 500 KB. Taken in the game, or concept art the owner approved. Keep them out of Git LFS: put `docs/showcase/*.jpg -filter -diff -merge` last in `.gitattributes`. The Lead refreshes them when a checked batch changes something you can see.
- **Pull requests:** the ones that aren't drafts show as waiting for the owner. Give them a title a player would understand.

## Write the board so the page works well
- **A question with its answers:** `--ask "Keep the barn lines? They belong to the opening. Answers: Keep them / Change them"`. First the question, then one line of why. Up to four answers.
- **A link to the Lead's chat:** a line `Lead chat: <link>` above Goal, when your app can copy a link to the chat (T3 Code: Copy link in the thread's menu). The answer button then opens the right chat. A new Lead replaces it.
- **`(spoiler)` or `(private)`** in a question or job keeps it off the stream.

## On a stream
The owner shows the same page with "Go on stream" on. Boards are plain words anyway: no keys, addresses or people's private things. Not sure whether something gives the story away? Mark it `(spoiler)`.

Answers the owner taps are a draft until the Lead puts them on the board (`--answered`).

Keep the page apart from a private to-do app: that one holds family, work and people. A new game joins under Settings on the page. An owner who has a progress page already keeps that one.
