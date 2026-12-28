---
name: team-cleanup
description: Find junk building up in the game and its work copies (old builds, test runs, logs, crash files, leftover copies, duplicates, big files) and list it for the owner. Nothing is deleted until he says so.
---

# Clean-up

Two scripts, both only look until told otherwise. `tidy.py` finds old builds, test runs and logs in every work copy, and can run by itself after each build (`.team/builds.md`). `cleanup.py` finds the rest in this one folder.

1. Run `.team/run.cmd tidy.py`, then `.team/run.cmd cleanup.py`.
2. Give the owner a short list: what it is in plain words, how big, and your advice (remove, keep, or look first). Biggest first. Skip anything tiny.
3. Wait. Remove only what he names.
   - Everything on the first list: `.team/run.cmd tidy.py --do <code>`, with the code under the list he said yes to. It clears that list and nothing else. "This is a new one"? Something changed, so show him the new list and ask again. He wants that by itself from now on? Set "Clean up by itself" to yes in `.team/my-team.md`.
   - For groups marked "safe to remove": `.team/run.cmd cleanup.py --remove <name> <name>`
   - Finished work copies: `git worktree remove <path>`. Never add `--force`: a refusal means there is unsaved work in it.
   - Files in the repo: on a branch with a pull request, so they can be brought back. Check nothing uses them first.
4. Run step 1 again and tell him how much space came back.

**Work copies piling up?** T3 Code can tidy finished ones by itself: Settings > Worktrees > Cleanup. It's off by default. Suggest it once, with "Any local files" kept safe.

**Unused Unreal assets** can't be judged by file name. In the editor, right-click the asset > Reference Viewer. No references can still mean code loads it by name, so search the code for the name too. Then list it; don't remove it on your own.

**Is it doing its job?** Compare free space with the last time, and look at "clean-up" in `.team/run.cmd worklog.py`. A big folder in `Saved/` that isn't on either list has a name the scripts don't know: rename it where it's made, don't delete by hand.

Never touch: the references, source Blender files, licence notes, saved games, or another open job's files.
