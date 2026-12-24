# Build now, check later

The owner keeps building while testing happens beside it. He never waits for a check to see his change or to ask for the next one. Nothing gets into the main version unchecked.

## Two lanes
| | Build lane | Check lane |
|---|---|---|
| When | Every change he asks for | He says "check it", he stops for the day, five jobs are waiting, or before anyone else gets the build |
| What | It compiles, starts, and the one changed thing works | Every scripted check, the odd cases, two players, speed, then whoever the batch needs (below) |
| How long | Five minutes of checking at most | As long as it needs, without him waiting |
| Result | In his launcher, marked as not fully checked | Problems as jobs, then one pull request for the whole batch |

## Build lane
1. Branch from `play`, the branch that holds everything he's trying now. No `play` yet? Make it from the main version.
2. Build it. Run `.team/run.cmd precheck.py --base origin/play` and try the one thing that changed. **Changes to saves are the exception:** run the save check first too, because a bad one loses his progress.
3. Merge it into `play`. No pull request, tester or CHECK line yet. Put "In play, not fully checked" and the commit on its board row with `--update`, and keep the row.
4. Make the build with the game's quick command and send it with `.team/run.cmd share_build.py <build>.zip`. It goes over the home network, not through GitHub.
5. Tell him the build's code, what to try, and what hasn't been checked, in three lines. Then start his next job. Don't wait for his verdict.

Several small changes in one message? One build for all of them. Text, plans and 3D work can go on while a build runs.

## Check lane
1. Open one pull request from `play` to the main version. Put it on the board: `--take "Batch check DATE" --branch play`. Freeze one build and test that, not the checkout, so building can go on. Put a `keep.txt` that starts with `batch` in its folder.
2. Scripts first, shortest first. Only small jobs in it? The Lead checks it. Otherwise one tester for the whole batch, then one reviewer if it holds large jobs, and only for those.
3. **His next request comes first.** Both need the build PC? Stop after the check that's running, write down in the pull request what passed at which commit, and go on later.
4. A problem goes to Doing now as a job for `play`. After the fix, run only what failed and what the fix could have broken.
5. All passed: one CHECK line at the size of the biggest job, merge, then `--done` for every job in it and for the batch.

A batch of five jobs, or one that has waited two days, goes before any new job. Small batches find bugs while it's still clear what caused them.

## What GitHub is for
Code, approved art and the board. Pushing those is free. What runs out is the big-file storage (Git LFS): 10 GB on a free account, shared by all games, and every saved version of every big file counts for good.
- **Play builds** go over the home network. Use a GitHub release only for someone outside the home.
- **Proof pictures and films** stay in `Saved/` on the build PC. Show them in the thread. A pull request gets three small JPGs at most, and never a film.
- **Big art files** are committed once per finished step, not per try.

## A new build clears the old ones
Every build leaves gigabytes behind, so cleaning up is part of sending one, not a job for later. After a build is sent, the quick command goes through every work copy of the game on the build PC and removes:
- **Builds and their zips**, except the newest two, the newest checked one, any that's running, any the open parts of the board name, and any whose `keep.txt` still counts. A copy where a test is running is left for next time. Can't read the board? Every build stays.
- **Test runs** older than three days, or 14 with a `keep.txt`. Put proof a pull request still needs in there.
- **Old logs and crash reports**, with `.team/run.cmd cleanup.py --remove logs crashes pycache`.

**A `keep.txt` has to end by itself.** It counts until the build's own change is in `play`, or in the main version if the note starts with `batch`. Only `always` holds for good. The script asks Git about the commit, never the note: a note with a job that stays open once kept 94 GB. Don't mark every build. The newest two stay anyway.

The home folder keeps two builds, the launcher one older one. The owner asked for this, so it needs no further yes. A game without it gets it with its next build change.

**Work copies:** remove your own once its work is in the main version: `git worktree remove <path>`, never with `--force`. This also deletes its `Saved` folder, so first move out anything the board says to keep.
