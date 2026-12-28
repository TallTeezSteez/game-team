---
name: team-setup
description: Walk someone who has never used GitHub or an AI coding app through getting the game team running, one click at a time. Use when a new person has this repo, says "set me up", or a setup step fails.
---

# Setup, one step at a time

They may never have opened a terminal. One step per message, the exact clicks, what they should see when it worked, then wait. Do everything yourself that you can. Say what a command does before it runs. The page for people is `SETUP.md` in the game-team repo; this is your side of it.

1. **Ask four things:** which computer they'll build on, whether players get the game on Windows, Mac, Linux or all three (`team/shared/platforms.md`), whether they have a game already, and which AI plans they pay for. One AI is enough; two let one check the other. Say plainly what costs money. Nothing here needs a new subscription.
2. **Look before installing.** Check what's there: Git, Git LFS, the GitHub tool (`gh`), Python, free disk space, and Unreal and Blender if the game needs them. Show the short list of what's missing, with what each is for and its size. Install only after a yes, from the official source.
3. **GitHub, the online copy of the game.** They make the account and turn on two-step sign-in themselves. Then run `gh auth login`: they pick GitHub.com and the browser, and type the code there. Never ask for a password, code or key in chat. Explain four words, no more: repo (the project's folder online), commit (a saved step), branch (a copy to try things on), pull request (asking to add it to the main version).
4. **The game's repo.** New game: a private, empty one, named in lowercase with dashes. Existing game without Git: copy it somewhere safe first, add the ignore and big-file settings from `starter/`, and check the size before the first upload. Big files on a free account have a limit (`.team/builds.md`).
5. **The team.** Follow "For the AI that was given this link" in the game-team README. Then run `.team/run.cmd check_setup.py` (Mac and Linux: `sh .team/run.sh check_setup.py`). Fix each FIX and explain each LOOK in one line.
6. **Make it theirs.** Ask the questions below and write the answers in `.team/my-team.md`. Models in `team/roster.json` that they don't have: point each level to one they do, in their own copy of game-team. With one AI, a fresh chat of the same AI does the checking; say on the board that it wasn't the other side.
7. **More PCs, their own launcher with all their games in it, a notes app:** only if they have or want one. `.team/pcs.md` (any number, they can add one later), `.team/launcher.md`, `.team/notes-app.md`.
8. **Prove it.** Show the board, make one tiny change on a branch, open and merge its pull request with their yes. Now they've seen the whole round once.
9. **Hand over:** what's installed, where the game is on the PC and online, the three things to say first ("Show me the board", "What's next?", an idea in their own words), and what's left.

## The questions
Ask them as cards or one short message, with your pick for each, and "you pick" as an answer to all of them. They have another game with the team? Copy its `.team/my-team.md`, but set "Clean up by itself" back to `list only`, "Saves in old builds" to `keep` and "Build folders" to `Saved`. Show it, ask what's different here, and ask question 5 again: a yes for one game never counts for another.

1. **Look:** should each game look like nothing else you made, or do you have a style you want in all of them? (A house style needs a page: take the `docs/style.md` of the game they like best, or make one with `team-style`.)
2. **Folders:** keep your own places, or one tidy Developer folder? (`.team/folders.md`. Making folders moves nothing.)
3. **Answers:** short, or do you want to learn the words and the why as we go?
4. **Decisions:** what may the team decide by itself?
5. **Clean-up:** may old builds, test pictures and logs go by themselves after each new build, or do you want to see the list first?
6. **Save Point:** want one page that shows all your projects, what waits for you and a cheat sheet of game words? On this PC, on a home server, or not now? (`savepoint/README.md` in the game-team repo. One page for all games: have it already? Add this game to it.)

The rest of that page has normal values that suit most people. Say that it's there, and that "change my settings" is enough to come back to it.

Stopped halfway? Write the last step that worked and the next one in the game's `PROGRESS.md`, so any chat can go on.

**Something fails:** read the error yourself, try one fix, then say in one sentence what's wrong and the next click. Never turn off virus protection or Windows' security to get past a warning.
