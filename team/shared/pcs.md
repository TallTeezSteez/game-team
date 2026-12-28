# The owner's computers

One list says which computers build, which one the owner is using, and what each can do. Two, three, four: it works the same. It's a pinned GitHub issue, so every chat on every PC reads the same thing, and Save Point shows it under Settings.

`.team/run.cmd pcs.py` shows it. `board.py` ends with one line per PC.

| It says | Means |
|---|---|
| WORKING | On, with jobs under way. It names them |
| READY | On, and it may take work |
| SAVING | The owner wants it back. Its chat is saving and letting go of its jobs |
| YOURS | Paused. Nothing from the team runs there |
| OFFLINE | It may build, but it hasn't checked in for 25 minutes. Asleep, off, or T3 Code is closed |
| LOOK | The owner wants it back, it's quiet, and it never said its work is saved. Go and look |
| OFF | On the list, not for building |

## What the owner says, and what happens
- **"The gaming PC is free until 5"** or the button "This PC is free": `--go --until 05:00`. The Lead starts a sub-lead there (`team-second-pc`).
- **"I need my gaming PC"** or the button "I need this PC": `--pause`. From then on the scripts there start no job, build or test. Its chat saves and lets go of its jobs, and another PC picks them up. The other PCs go on.
- **Only the owner's own words in a chat, or their own tap on a button, are a `--go`.** A chat never gives itself a PC.
- When the time they gave is up, the PC counts as paused by itself.

## One main PC, any number of helpers
- The **main** PC has the Lead's chat. Each **helper** has a share of the jobs (`--jobs`, normally 1). The main PC does the rest, so a paused helper's place goes back to it by itself. All of them together stay under the limit in `.team/builders.md`.
- **Two PCs, two big programs.** Each PC has its own Unreal and Blender, so both can be open at the same time: two games, or two jobs in one game. In one game each job has its own files. Two PCs never edit the same `.uasset`, `.umap` or `.blend`.
- Unreal and Blender have to be the same version on every PC that saves files for one game. The list says so when they aren't.
- **Several games?** One list for all of them, in one private project: `--add NAME --page owner/repo` with the same project on each PC.

## Add a computer
1. On that PC: T3 Code installed and signed in, the game's folder there, `.team/run.cmd check_setup.py` without a FIX.
2. There: `.team/run.cmd pcs.py --add "Laptop"`. A short name they use themselves. It starts paused, until they say it may build. The first PC on the list is the main one, `--main` changes that.
3. Link it, so the Lead can start work there from the main PC. In T3 Code on both PCs: Settings, Labs, Linked environments on. Then on the main PC: Settings, Environments, Linked environments. The owner makes the pairing code and enters it themselves: treat it like a password, never in a chat. A link lasts 30 days. Write the last day down: `--linked "Laptop" --until 2026-01-31`.
4. T3 Connect links up to three machines on a free account. For a fourth: T3 Code's own network access at home, or Tailscale.
5. No link? It works all the same. The owner pastes the sub-lead's line from `team-second-pc` in a chat on that PC.

## Good to know
- **"On" is what a PC said last.** It checks in when a job starts or ends, during builds, and every ten minutes with `--stay` (the button "Keep this PC on the list"). Nobody can wake a sleeping PC from here: the owner turns off sleep for the nights they want it.
- **GitHub away?** The scripts go by what the list said last, and never heard anything means stop. A PC that was taken off the list builds nothing until it's added again.
- **"Ready to compile" is still work on that PC.** It counts as put away at "Ready for Lead at COMMIT", "Stopped halfway, pushed at COMMIT" or "Nothing started".
- A pause is read at the next step, not in the middle of one. In a hurry the owner says "wrap up now" in the chat on that PC.
- The list holds names, versions, free space, job names and chat links. No addresses, sign-ins or codes.
- `~/.game-pc` on each PC holds its name and its open jobs. Not in Git.

## The page
```markdown
Last updated: never

Kept by `.team/run.cmd pcs.py`. Each PC tells about itself in a comment below.

## PCs
| PC | Part | The owner says | Jobs at once | T3 Code link |
|---|---|---|---|---|
```
