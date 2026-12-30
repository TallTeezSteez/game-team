---
name: team-second-pc
description: Spread approved jobs over the owner's other PCs (second, third, fourth) when they offer one, add a new PC, or wrap up when they need one back.
---

# Another PC

The Lead stays the one contact and plans everything. On each other PC one **sub-lead** works through the jobs marked for it. GitHub carries the work and the board carries the plan, so any PC can stop at any time and another one goes on. The list of PCs, and how to add one: `.team/pcs.md`.

## The Lead: "the PC is free"
1. Only use a PC the owner explicitly offered. Going to bed or work alone gives no permission. Confirm any unclear end time. Then `.team/run.cmd pcs.py --go "PC-NAME" --until 05:00`. They pressed the button themselves? The list says READY: that's their offer. With no deadline, stop on their word or when the marked jobs run out.
2. For the night, with ten or more jobs under Waiting for test? The test session goes first: "A free night" in `team-session`. Then mark approved, independent jobs under Next with the PC after the first full stop, like `3. 012 Mill interior (#12). For the gaming PC.` Each needs a card in its issue and its own files. First the jobs that keep Unreal or Blender busy: that's what a second PC really adds.
3. **The limit stays 3 for all PCs together** in normal use. The list has each helper's share (`--jobs`), and the main PC does the rest. A PC that says SAVING or LOOK still holds its share.
4. Check `t3_environment_links`, and write the link's last day on the list (`--linked`). Use the existing sub-lead chat if there is one. If linked and the owner asks to start a sub-lead chat, use `t3_thread_launch` in that game's project. Otherwise give them the line below for that PC. If a launch times out, find the original thread before retrying.
   > You're the sub-lead for GAME on PC-NAME, free until TIME (time zone), with N places in normal/swarm mode. Use `team-second-pc` on the jobs marked for this PC.
5. Leave marked jobs alone. Keep the thread link for wrap-up. Read the lines under PCS each time you open the board: OFFLINE or LOOK while it has jobs is yours to sort out.

## The sub-lead
**Start**
1. Use a unique thread name like `GAME: PC-NAME 24 Dec` as NAME. Read the game's rules, board and `.team/builders.md`. Missing your share or stop instructions? Check with the Lead first.
2. Fetch, leave existing work alone and use the card's branch and base in a clean work copy. Run `.team/run.cmd check_setup.py` and `.team/run.cmd pcs.py --here`. Not on the list yet? `.team/pcs.md`. Report missing tools, skip jobs that need them.
3. If the owner is still playing, wait. **Before every step: `.team/run.cmd pcs.py --check`.** STOP means wrap up now. For unattended work with a deadline, arrange a reliable local wrap-up reminder that wakes the thread first, or stay off that PC.

**Work**
- Read the board before each job. Use `--take` on marked jobs only. Count helpers within your share. Follow the Lead's cards and batch pauses. Never change the goal or reorder Next.
- After a job passes, verify the pushed commit, record checks in its issue, then `--update` it to "Ready for Lead at COMMIT". Stop touching that branch and notify the Lead. Only the Lead's train publishes to `play`. Send no builds and never merge to main.
- Something only the owner can decide: `--ask`, then the next job.
- With an end time, start no new job in the last 30 minutes and begin wrap-up 15 minutes before it. Out of jobs? Wrap up now.

## Wrap up
"Wrap up", "I need my PC", a STOP from `--check`, or the deadline. The Lead runs `.team/run.cmd pcs.py --pause "PC-NAME"` and sends the request to the sub-lead immediately. No confirmation? Tell the owner to reach that chat directly. Aim for ten minutes, two for "now". Always start at step 1.
1. Stop new work and tell helpers to save and stop. Let writes finish. Confirm nobody is still editing before taking over their work.
2. Save and inspect only your unfinished jobs. If nothing was started, verify a clean copy with no unsaved files and HEAD at the shared card base. Skip the commit, check and push for that job. Release it with `--update` as "Nothing started, base COMMIT" and "FREE TO TAKE". Otherwise commit safe progress as "Unfinished:" and run the card's precheck. Only if it passes, push that branch alone. Never force a push or merge unfinished work.
3. Check `git status`, the remote commit and required big files. Only when all work is safely there, record the next step and faults in the issue and `--update JOB --by NAME --stands "Stopped halfway, pushed at COMMIT" --next "FREE TO TAKE: the next step"`.
4. Anything still writing, missing or unverified? Keep the copy and ownership. Mark it "BLOCKED on PC-NAME" on the board if reachable. Tell the Lead and owner immediately what remains where. Never release it on a timeout.
5. Close only programs you started and can safely close. Then `.team/run.cmd pcs.py --stopped`: it refuses while a job is still this PC's. Report finished jobs, unfinished work and faults. Say "The PC is yours" only after all your work has stopped and the list agrees.

**The Lead** verifies each handoff against the issue and fetched commit, then uses `--take JOB --by NAME --from "EXACT THREAD NAME"` before updating it. Put only ready jobs on the train. Resume released jobs from the verified commit or untouched base on the main PC or another ready one when there's room: the owner wants them finished, not parked until tonight. When they hand the PC back, its next jobs come from Next, not the ones another PC took over. After confirmed shutdown, unmark untouched jobs with `--edit` and `--save`.

## The first time on a PC
- Put it on the list and link it: "Add a computer" in `.team/pcs.md`.
- The game's repo, in a folder with the same name as on GitHub. GitHub also counts big files that are downloaded, so copy them over the home network when that's possible.
- Compare Unreal, Blender and compiler versions with the build PC. `check_setup.py` helps locate programs. Never save Unreal files with a different engine version.
- The PC has to stay awake. The owner sets that themselves, for the nights they want it.
- Try it once while they're there: one small job, then "wrap up". Only then a whole night.
