---
name: team-new-game
description: Take a brand-new game from a loose idea to a first playable test, one decision at a time. Use when the owner wants to start a new game.
---

# New game

One step per message. He brings the feeling; you bring the words and a best guess for everything. The files are already there from the installer's starter set; fill them in as you go.

When the game has a GitHub origin, `install.py <game> --new` creates or reuses its pinned board. If setup was offline or the origin comes later, the next successful Test upload retries. Use `.team/run.cmd board.py --ensure` to retry sooner.

On a PC with `"autoAdd": true` and a working `tool` in `~/.game-launcher`, the same install runs `.team/run.cmd launcher.py add` for the private launcher. Retry that command if setup had to wait for the game files. No build is published.

As soon as the premise is agreed, use the game's brief and any supplied story or production plan to write `launcher/line.txt`, `launcher/about.md` and two spoiler-free paragraphs in `launcher/story.md`. Use player-facing details only. Save the title art in `launcher/background.jpg`. Keep an existing `launcher.json` in sync and run `.team/run.cmd launcher.py add` again. Check the private listing in both the sidebar and Manage, and add the build's changes to `whats-new.txt` before every Test.

1. **The idea.** Ask what he pictures himself doing in the game, and what he'd tell a friend about it. Nothing else yet.
2. **The type.** Match it in `.team/game-types.md`. Say which one, what must feel great, and the usual trap.
3. **The one-page design** in `docs/design.md`: the minute-to-minute loop, 3 or 4 things that make it ours, solo or together, the smallest version that's fun, and what it is not. If he has other games, name three things this one does differently, so it doesn't turn into the last one. Show it and wait for his yes. The repo and its folder get the same name: lowercase with dashes.
4. **Size check.** Say honestly how big it is, and cut until the first version is a few weeks of evenings. Put the rest under "later", so nothing feels lost.
5. **His settings and the look.** Copy `.team/my-team.md` from his last game, or ask the questions in `team-setup`. Set "Clean up by itself" back to `list only`, "Saves in old builds" to `keep` and "Build folders" to `Saved`: he decides those again for this game, after seeing its first list. Then use the `team-style` skill. Don't make final art yet.
6. **The rules.** Fill in the blanks in `AGENTS.md`: which PC builds it, for Windows, Mac, Linux or all three (`.team/platforms.md`), the speed target and the smallest PC it has to run on (`.team/pc-check.md`), where things live, the launcher (`.team/launcher.md`) and where the story is written (`.team/notes-app.md`).
7. **First playable.** Use `team-slice` to brief a grey-box of the core loop: plain shapes, one place, no art. Send that first build with `.team/run.cmd launcher.py test <folder>`: the game shows up in the owner's launcher by itself (`.team/launcher.md`). He plays it before anything else is built. If it isn't fun, change the design, not the graphics.
8. **The two menus.** Esc with full settings (`.team/settings.md`), then F10 so he can change things while he plays. Use "Fitting it to the game" in `.team/dev-menu.md`: show him a list made for this game, then build the first version.
9. **Then** fill in the board (`.team/board.md`) with the goal and the next 3 to 5 jobs. Put the bigger steps in `docs/milestones.md`, each ending in something he can play, and ask for one yes to the whole page. After that the Lead keeps going without asking per job ("keep going" in `.team/lead.md`).

Already have a game going? Ask which one gets the time. Keep one active by default.
