# Game Team

My own AI game studio. I talk to one Lead in plain words. The Lead hands the work to specialists, gets it tested and reviewed, and signs off before it's done. It works with both Claude and Codex in T3 Code, and plugs into any of my games.

## How I use it

| I say (to the Lead) | What happens |
|---|---|
| `/team` | The Lead takes over the thread |
| "I want the storms to feel scarier" | I get a short brief back in plain words. Nothing is built until I say **go** |
| "What's next?" | One next job, and why |
| "Find us a better way to do sails" | The tool scout brings back one pick, with cost and licence |
| `/team-style` | Helps me pick an art style, mood and game type, and shows a test scene first |
| "60% Claude and 40% Codex left, resets Friday" | The team spends what's left on approved quality jobs |
| `/team-review` | The other AI checks a big piece of work |
| `/team-cleanup` | A list of junk on the PC. Nothing is deleted until I pick |

In Codex, say the same things in plain words.

## The team

| Role | Covers |
|---|---|
| **Lead** | Producer, creative director, technical director |
| **Game designer** | Loops, progression, balance, combat rules, level layout |
| **Writer** | Story, quests, dialogue, lore, names |
| **Gameplay programmer** | Code, physics, enemy AI, multiplayer, speed |
| **World builder** | Terrain, plants, water, weather, lighting, set dressing |
| **Modeler** | Original 3D models, textures, materials, outfits |
| **Animator** | Movement, combat, faces, cutscenes |
| **Effects and sound** | Particles, impacts, sound, music, voice |
| **UI artist** | Menus, HUD, icons, logo, transitions |
| **Tester** | Plays it, measures it, finds bugs |
| **Reviewer** | Says PASS or SEND BACK |
| **Tool scout** | Finds tools and methods worth using |

```
My idea -> Brief -> I say go -> One specialist builds -> Tester -> Reviewer -> Lead signs off -> I play it
                                      ^                              |
                                      +---------- send back ---------+
```

## House rules

- **We make our own models**, so every game feels original.
- **No usage left over:** the last two days before a reset go to approved quality work.
- **One job at a time** the rest of the week.

## Put it in a game, or update it

Ask the Lead: **"Update the game team."** For the Lead:

1. Keep this repo next to the game and pull the latest.
2. In the game, start a new branch.
3. `python install.py <game folder> --check` shows what would change.
4. `python install.py <game folder>` does it.
5. Open a pull request in the game.

Start a new thread afterwards so it picks up the new team.

The installer never overwrites a file the game already had, or a team file that was changed inside the game. It lists them instead. The game's own rules always win over the team's.

## What's where

- `team/roster.json`: who's on the team, and which model each one uses
- `team/roles/`: what each specialist knows
- `team/shared/`: the Lead's playbook, team rules, word book, art styles, game types, world feel (water, sand, skies), tool list
- `team/skills/`: the slash commands
- `install.py`: puts the team in a game
- `tests/`: checks that the installer and clean-up are safe
