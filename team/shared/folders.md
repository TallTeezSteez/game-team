# A tidy place for projects

For an owner who picked "developer folder" in `.team/my-team.md`. It's one folder for everything you make, so you and every AI know where to look. "Keep mine"? Leave the folders alone.

```text
Developer/
  Games/          one folder for each game, and the game-team repo beside them
  Apps/           programs and phone apps
  Websites/
  AI/             AI projects and local models' own files
  Tools/          small helpers you made or use for making things
  SharedAssets/   art and sound you may use in more than one project, with their licences
  Worktrees/      extra work copies the AIs make. Nothing here is the only copy
  Experiments/    tries that may be thrown away
  Documentation/  notes about the PC and the setup
  Archive/        finished or stopped projects
```

**Where:** in the user's own folder, like `C:\Users\<name>\Developer` or `~/Developer`. A small system drive? The biggest fast drive, like `D:\Developer`. A game with its caches takes 100 GB and more.

**Rules**
- One folder for one repo, with the same name as on GitHub: lowercase with dashes.
- Never inside OneDrive, Dropbox, Google Drive or iCloud. GitHub is the online copy, and two programs syncing the same files can break a project.
- Work copies go in `Worktrees/`, with short names. Windows trips over very long paths.
- Builds, test pictures and logs stay in the game's `Saved/`, where the clean-up finds them.
- No passwords or keys in any of these.

**For the agent setting it up**
1. Look at what's there. Show the owner the folders you'd add, only the ones they need now. Usually Games, Tools and Worktrees.
2. After their yes, make the missing ones. That moves nothing.
3. A project somewhere else? List it with its size and what uses its place: open programs, T3 Code projects, launchers, work copies, scheduled jobs, shortcuts. Move only what they name, one at a time: everything saved and pushed, programs closed, then move, `git worktree repair` in the main copy, open it from the new place, and run its checks before the next one.
4. Never empty or delete the old place yourself.
