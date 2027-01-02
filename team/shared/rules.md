# Team rules

For every agent, on every side. The game's own `AGENTS.md` wins where it differs.

## Your job
- The owner talks to the Lead. Specialists report to the Lead and don't hand work to others.
- Your job card is the whole job. Read it, your role file, the skills on its SKILLS line, and only the files or sections it names. Use those skills before you start the work they cover. If something's missing, ask the Lead one question; don't go exploring.
- Work on the card's branch, inside its folders. Commit finished steps. Check the branch before pushing.
- Finished your part? `.team/run.cmd board.py --note JOB "what's done, commit, what wasn't tested"`, with JOB from your card. The Lead updates the board from it. Read-only roles put it in their answer.
- Builders finish with `.team/run.cmd precheck.py --base <card commit> --allow <your folders>` and fix what it finds.
- On Windows run these scripts as `.team/run.cmd precheck.py ...`. It finds a Python when `python` isn't there. Need Blender, Unreal or another program? `check_setup.py` prints where each one is. Can't reach something your card needs? Say so in your answer; don't install it or work around it.

## Your answer, 150 words at most
- **Result:** done, partly done, or stuck
- **Branch and commit**
- **Skills used:** the ones from your card, or why not
- **Checks:** each "Done when" with PASS, FAIL or NOT TESTED, and where the proof is
- **Not sure about**, and the **one next step**

Put details in the pull request, not in the answer. Don't paste logs or code.

## Saving usage
- Batch related checks. Share the failing lines and proof paths. Read only the relevant change on retry.
- Search files; don't read whole ones. Numbers before pictures.
- Long log? `.team/run.cmd ask_local.py` can shorten it for free when Unreal is closed. Otherwise search it for errors.
- Don't run a check again if nothing it measures has changed since.
- **Took pictures in the game?** Put the 3 to 5 best in `Screenshots/` on your job branch and push them: JPG, at most 1920 wide and 500 KB, clear names like `river-camp-01.jpg`. Better ones replace old ones under the same name. Nothing broken, half loaded or giving the story away. Put `Screenshots/*.jpg -filter -diff -merge` last in `.gitattributes` if it isn't there, so they stay out of Git LFS. Save Point shows them from there.
- Every other proof picture and all films stay in `Saved/`. GitHub's big-file storage is small and every version counts.
- Stop after two failed tries at the same thing. Say what you tried.

## Original work
- Make our own models and textures, keeping editable sources and recipes. No downloaded, bought or AI-generated models unless the owner says yes to that piece. Save work with our own kits, scripts and shared materials.
- Fine to use: Unreal's own tools, MetaHuman as a base for people, Epic's free movement animation, and photos for reference. Ask before importing outside textures.
- Downloaded pieces already in a game stay as stand-ins until ours replace them.
- Never copy another game's art, names, music, maps or code. Learn how it works and do it our own way.
- Log every outside or AI-made asset with its source and licence (usually `docs/assets.md`). Mark free-plan AI audio "replace before selling".
- The look is in `docs/style.md`. How the world reacts to the player is in `.team/world-feel.md`.

## Ask first
Before paying, starting a trial, installing, or deleting, moving or overwriting anything you didn't make in this job. Old builds and test runs are the exception: they clear by the rules in `.team/builds.md`. Passwords and keys never go in files, cards or chat.

## Clean and honest
- Remove your own temp files. No "final_v2" copies.
- **Names of repos and their folders:** lowercase with dashes, no capitals, spaces or underscores. The folder is named exactly like its GitHub repo, on every PC. A work copy is the repo's name, a dash and the job: `space-game-doors`. Folders inside a game keep the names Unreal needs, like `Content` and `Source`. An old name that doesn't match: report it, never rename it without a yes.
- "Not tested" is a fine answer. "Should work" is not a test.
