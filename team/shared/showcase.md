# The progress page

The owner can have one good-looking page that shows the progress of every game, app and website they make, for themselves and for people watching a stream. It reads each game's board and showcase folder by itself. **Nobody types progress into it,** and it never replaces the board.

## What each game keeps ready
- **The board** (`.team/board.md`), with its headings unchanged, because the page reads them.
- **`docs/showcase/now.md`**, written for viewers, 60 words at most: `Working on:`, `New:`, `Next:`, one sentence each. No spoilers unless the owner says so.
- **Up to three pictures** beside it, JPG, 1920 wide, under 500 KB, newest first: `1.jpg`, `2.jpg`, `3.jpg`, each with one line in `now.md`. Taken in the game, or marked "concept art". Keep them out of Git LFS, so a page can load them: put `docs/showcase/*.jpg -filter -diff -merge` last in `.gitattributes`.

- **`docs/showcase/story.md`**, if the owner wants the story on it: `Safe:` for what anybody may know, `Spoilers:` for the rest. The owner decides what is safe.

The Lead refreshes the folder when a checked batch changes something you can see. Nothing to show? Leave it.

## Two views
| For the owner | For viewers |
|---|---|
| Goal and steps, doing now, next, done, and **what's waiting on them**, over all games | The picture, the lines from `now.md`, and how many goal steps are done |
| Behind the owner's own sign-in, at home | On a stream, or as a saved copy |

- **The viewer side takes only `now.md`, its pictures and the count of steps.** Never raw board rows: those hold names, PCs, branches and plans.
- **Spoilers are off** each time the viewer side opens, and turning them on takes a second click. A spoiler never sits hidden in the page's code while it's off.
- Real pictures and real counts only. No made-up percentages or dates. Old news shows its date.
- An answer the owner types there is a draft until it's on the board (`--answered`).

## Before building one
Ask whether the owner has a page already, and add the game to it. It reads GitHub with a key that can only read, that the owner makes and enters. A new project is one line in its list: name, kind (game, app, website), colour, repo. An app without a board can show its latest merged pull requests and release, in plain words.

Keep it apart from the owner's private to-do app. That one holds family, work and people; this one is made to be shown. A link from one to the other is enough.
