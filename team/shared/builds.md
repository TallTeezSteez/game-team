# Build now, check later

The owner keeps building while testing happens beside it. He never waits for a check to see his change or to ask for the next one. Nothing gets into the main version unchecked.

**During a build session** full tests start only when the owner says "test session" or hands over a PC for the night with 10 or more jobs waiting. Move built jobs from Doing now to Waiting for test before counting. "Just build tonight" skips that overnight test. See the `team-session` skill.

## Two lanes
| | Build lane | Check lane |
|---|---|---|
| When | Every change he asks for | During a build session use the two triggers above. Outside it, check when he says "check it", when he stops for the day, after five jobs or two days, and before anyone else gets the build, including friends through the launcher |
| What | It compiles, starts, and each change works | Every scripted check, the odd cases, two players, speed, then whoever the batch needs (below) |
| How long | Five minutes of checking at most | As long as it needs, without him waiting |
| Result | In his launcher, marked as not fully checked | Problems as jobs, then one pull request for the whole batch |

## Build lane
1. Branch from `play`, the branch that holds everything he's trying now. No `play` yet? Create it from the main version and push it first.
2. For parallel jobs follow the train in `.team/builders.md`. On the combined result run `.team/run.cmd precheck.py --base origin/play`, compile, launch and try each change. **Changes to saves are the exception:** run the save check first too, because a bad one loses his progress.
3. Fast-forward `play` to the tested commit and push. No pull request, tester or CHECK line yet. The Lead moves each included row to Waiting for test with `--built`, with the commit and what it could break. Rows stay there until merged to main.
4. Make the build with the game's quick command and send it with `.team/run.cmd launcher.py test <folder of the build>`. It goes over the home network, not through GitHub, and shows up in the owner's launcher by itself. Has the owner a launcher from before? Use its own command (`.team/launcher.md`). None yet? `.team/run.cmd share_build.py <build>.zip`.
5. Tell him the build's code, what to try, and what hasn't been checked, in three lines. Start the next approved job when the batch rule below allows.

Several small changes in one message? One build for all of them. Text, plans and 3D work can go on while a build runs.

## Check lane
1. From the current `origin/play` commit push a separate branch like `batch/123`. Record it with `--take "Batch check 123" --by NAME --branch batch/123 --stands "Testing COMMIT" --next "Sign off"`. Open its pull request to main and list the included jobs. Test that commit's build with a `keep.txt` starting with `batch`. Later jobs stay on `play` for the next batch.
2. Scripts first, shortest first. Only small jobs in it? The Lead checks it. Otherwise one tester for the whole batch, then one reviewer if it holds large jobs, and only for those.
3. His direct request takes priority. If it needs the build PC, pause after the current check and resume as soon as the PC is free. Record what passed at which commit in the pull request.
4. Fix faults on a job branch from the batch. Bring the fix into the batch and back to `play` through the train. Recheck failures and anything affected at the new commit.
5. Follow `.team/lead.md` for sign-off. **A batch that passes goes into main right away.** Don't hold it for later changes, a release or a matter of taste: those are new jobs. Only the owner's own "hold it", or a rule in the game that asks first, stops it. Merge only the checked commit, then `--done` only the jobs it covers and the batch. Official and friends still wait for the owner's word.

Outside a build session: count only jobs in `play` outside any batch. At five jobs or when the oldest has waited two days, start their check before taking more from Next on either PC. If a batch is running, finish it first. Resume Next once the new check starts. Direct requests and fixes for the running check always go through.

## What GitHub is for
Code, approved art and the board. Pushing those is free. What runs out is the big-file storage (Git LFS): 10 GB on a free account, shared by all games, and every saved version of every big file counts for good.
- **Play builds** go over the home network. Use a GitHub release only for someone outside the home.
- **Proof pictures and films** stay in `Saved/` on the build PC. Show them in the thread. Only the 3 to 5 best go in Git, in `Screenshots/` on the job branch (`.team/rules.md`), and never a film.
- **Big art files** are committed once per finished step, not per try.

## What GitHub doesn't have
Filmed movements, art still being made and files Git ignores live on one PC. A broken disk takes them. `.team/run.cmd second_copy.py` lists them for every work copy here, with the saved steps nobody pushed. Run it at the end of a week with new art or film, and before a PC is cleaned or replaced.
- **Push first.** That's free, and it's the best copy for anything finished.
- **`--copy`** puts the rest in the folder under "Second copy" in `.team/my-team.md`, on another disk or the home server. Ask the owner once where that is. Each PC has its own folder in there. It reads back every file, never deletes, and moves a file it replaces to `older`. The owner clears `older`.
- It leaves out `Saved`, links, and anything that looks like a key or password by its name or what's in it. The list names those: a harmless one can be renamed.
- **Once a season, open one:** take a model from the second copy and open it. A copy nobody has opened is a hope.

## A new build clears the old ones
Every build leaves gigabytes behind. `.team/run.cmd tidy.py` lists what's old in **every work copy** of the game on this PC, and `--do` with the code under that list clears exactly that list. With "Clean up by itself: yes" in `.team/my-team.md` it runs after each build sent with `share_build.py`, also when the game's own quick command sends through it. Until then show the owner the list once and ask.
- **It clears:** builds and their zips beyond the newest two, test runs older than three days, and Unreal logs and crash reports. The numbers are in `.team/my-team.md`.
- **It keeps:** the newest checked build (put a `verified.txt` in it), any that's running or that the open parts of the board name, any whose `keep.txt` still counts, and test runs with a `keep.txt` for 14 days. Put proof a pull request still needs in there. Can't read the board? Every build stays.
- **It only sees** `Builds`, `Releases` and `Friends` with folders named like `20260131-154500-abc1234`, this game's own zips of them in `Delivery` (`Game-20260131-154500-abc1234.zip` for `Game.uproject`), and tests in `Runs`. They have to be directly in `Saved/`, or in a folder the settings page names under "Build folders", like `Saved, Saved/Foundation`.
- **Saved games are never on the list.** `SaveGames` and `Autosaves` are off limits, and an old build, test or crash report with saves in it stays, and the list says so. A test version keeps its saves in its own folder, so that can be most of them. Doesn't the owner need those? Then set "Saves in old builds" to `clear`, only after asking.
- **It looks twice.** Anything that was changed, replaced or started between the list and the clearing stays until next time.
- **A game with its own clean-up** keeps it and leaves this one on "list only", until the list shows that nothing it needs would go. Old builds it must always keep get a `keep.txt` with `always`.

**A `keep.txt` has to end by itself.** It counts until the build's own change is in `play`, or in the main version if the note starts with `batch`. Only `always` holds for good. The script asks Git about the commit, never the note: a note with a job that stays open once kept 94 GB. Don't mark every build. The newest two stay anyway.

The home folder keeps two builds, the launcher one older one.

**Work copies:** remove only your own after verifying its work is in main, the copy is clean and no one is using it. Check ignored files too, including `Saved/`, and preserve needed work and proof first. Use `git worktree remove <path>`, never `--force`.
