# Build now, check later

The owner keeps building while testing happens beside it. He never waits for a check to see his change or to ask for the next one. Nothing gets into the main version unchecked.

## Two lanes
| | Build lane | Check lane |
|---|---|---|
| When | Every change he asks for | He says "check it", he stops for the day, five jobs are waiting, or before anyone else gets the build, like friends through the launcher |
| What | It compiles, starts, and each change works | Every scripted check, the odd cases, two players, speed, then whoever the batch needs (below) |
| How long | Five minutes of checking at most | As long as it needs, without him waiting |
| Result | In his launcher, marked as not fully checked | Problems as jobs, then one pull request for the whole batch |

## Build lane
1. Branch from `play`, the branch that holds everything he's trying now. No `play` yet? Create it from the main version and push it first.
2. For parallel jobs follow the train in `.team/builders.md`. On the combined result run `.team/run.cmd precheck.py --base origin/play`, compile, launch and try each change. **Changes to saves are the exception:** run the save check first too, because a bad one loses his progress.
3. Fast-forward `play` to the tested commit and push. No pull request, tester or CHECK line yet. The Lead puts "In play, not fully checked" and the commit on each included row with `--update`. Keep those rows until merged to main.
4. Make the build with the game's quick command and send it with `.team/run.cmd share_build.py <build>.zip`. It goes over the home network, not through GitHub. Does the owner's launcher have its own command for a test version? Use that one instead (`.team/launcher.md`).
5. Tell him the build's code, what to try, and what hasn't been checked, in three lines. Start the next approved job when the batch rule below allows.

Several small changes in one message? One build for all of them. Text, plans and 3D work can go on while a build runs.

## Check lane
1. From the current `origin/play` commit push a separate branch like `batch/123`. Record it with `--take "Batch check 123" --by NAME --branch batch/123 --stands "Testing COMMIT" --next "Sign off"`. Open its pull request to main and list the included jobs. Test that commit's build with a `keep.txt` starting with `batch`. Later jobs stay on `play` for the next batch.
2. Scripts first, shortest first. Only small jobs in it? The Lead checks it. Otherwise one tester for the whole batch, then one reviewer if it holds large jobs, and only for those.
3. His direct request takes priority. If it needs the build PC, pause after the current check and resume as soon as the PC is free. Record what passed at which commit in the pull request.
4. Fix faults on a job branch from the batch. Bring the fix into the batch and back to `play` through the train. Recheck failures and anything affected at the new commit.
5. Follow `.team/lead.md` for sign-off. Merge only the checked commit, then `--done` only the jobs it covers and the batch.

Count only jobs in `play` outside any batch. At five jobs or when the oldest has waited two days, start their check before taking more from Next on either PC. If a batch is running, finish it first. Resume Next once the new check starts. Direct requests and fixes for the running check always go through.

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

**Work copies:** remove only your own after verifying its work is in main, the copy is clean and no one is using it. Check ignored files too, including `Saved/`, and preserve needed work and proof first. Use `git worktree remove <path>`, never `--force`.
