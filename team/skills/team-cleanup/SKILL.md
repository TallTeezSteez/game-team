---
name: team-cleanup
description: Find junk building up in the game folder (old logs, crash files, leftover work copies, duplicates, big files) and list it for the owner. Nothing is deleted until he says so.
---

# Clean-up

Old builds, test runs and logs already go by themselves with each new build (`.team/builds.md`). This is for the rest.

1. Run `.team/run.cmd cleanup.py`. It only looks; it changes nothing.
2. Give the owner a short list: what it is in plain words, how big, and your advice (remove, keep, or look first). Biggest first. Skip anything tiny.
3. Wait. Remove only what he names.
   - For groups marked "safe to remove": `.team/run.cmd cleanup.py --remove <name> <name>`
   - Finished work copies: `git worktree remove <path>`. Never add `--force`: a refusal means there is unsaved work in it.
   - Files in the repo: on a branch with a pull request, so they can be brought back. Check nothing uses them first.
4. Run step 1 again and tell him how much space came back.

**Work copies piling up?** T3 Code can tidy finished ones by itself: Settings > Worktrees > Cleanup. It's off by default. Suggest it once, with "Any local files" kept safe.

**Unused Unreal assets** can't be judged by file name. In the editor, right-click the asset > Reference Viewer. No references can still mean code loads it by name, so search the code for the name too. Then list it; don't remove it on your own.

Never touch: the references, source Blender files, licence notes, saved games, or another open job's files.
