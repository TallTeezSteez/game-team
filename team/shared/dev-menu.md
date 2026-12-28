# The pause and test menu

It's different for each game; see "Fitting it to the game". Every game gets one early, right after the first thing you can walk around in. The owner uses it to change the game while he plays. The team uses the same controls to test. It grows with the game: **a new system isn't done until its main settings are in the menu.**

A game that already has one keeps it. Add what's missing from this list; don't rebuild it.

## Two keys, the same in every game
| Key | Opens | Who has it |
|---|---|---|
| **Esc** (Start on a controller) | The pause menu: Resume, Settings, Friends when you can play together, Save and Load when there are saves, Quit. Solo play pauses. Online play continues | Every player |
| **F10** | The developer menu, over the running game. F10 or Esc closes it | Test builds, and moderators (below) |

Nothing for testing stands under Esc, and nothing else uses F10. An older game with its test tools under Esc moves them to F10 with its next menu job.

**Settings** are the whole list in `.team/settings.md`, from the first version on: keyboard and mouse, key binds, controller, display, graphics, sound and game.

**F10, for testing, left out of the finished game**

| Group | What's in it |
|---|---|
| **World** | Time of day, length of a day, freeze time, weather from calm to worst |
| **Camera** | First or third person, distance, height, free-flying camera, hide everything on screen |
| **Go to** | Named places, back to start, save this spot, go to my saved spot |
| **Player** | Can't be hurt, fly or walk through walls, full health, give items, faster walking |
| **Game** | Slow motion and fast forward, spawn an enemy or object, enemies on or off, restart the area |
| **Show** | Pretend a smaller PC (`.team/pc-check.md`), frame rate and milliseconds, position, collision shapes, what the enemies see |
| **Report** | "Something's wrong here" (below) |
| **All settings** | Every setting there will ever be: on, waiting or not here, and why (`.team/settings.md`) |

Put in only what the game has. No weather in the game, no weather slider. A search box once there are more than 30.

**Moderators, only online and only when the owner asks for it**
The finished game has none of the test tools. For a server with friends it can have a small separate F10 page: who's here, send away and let back in, a message to everybody, save now, restart politely, and time or weather if the owner wants that. It's its own code, not the test menu with parts hidden. The server decides who is a moderator from the launcher's list (`.team/launcher.md`), checks every action itself and writes down who did what. Everyone else presses F10 and nothing happens.

## Fitting it to the game
The menu is three layers. The Lead puts the list together, so the owner doesn't have to think of it:
1. **The basics:** the tables above, minus what this game doesn't have.
2. **The game type:** the row below for its main type, plus the best few from its second type.
3. **This game's own:** go through the design page and what's already built. For each system ask, "what would he want to change, skip to, or see while testing this?"

Show him the list in plain words, at most 12 to start, the most useful first. After his yes, save it in the game's `docs/dev-menu.md`: what's in, and what comes later with which system. That page is the plan for the menu; keep it current.

| Type | Add to the test menu |
|---|---|
| First-person shooter, Battle royale, Team or arena PvP | Any weapon, endless ammo, recoil and spread, target dummies, show hits and damage, bots: how many and how good, start or end the round, safe-zone size, pick a side |
| Extraction | Fill or empty the bag, loot quality, open the exits, skip to the last minutes, die on purpose to test what's lost |
| Survival crafting | Hunger, thirst, warmth and health sliders, stop needs from dropping, give materials, build for free, unlock all recipes, make plants grow back |
| Third-person action adventure, Open world | Jump to any place or chapter, unlock abilities, show climbable spots, reveal the map, loading distance |
| Story adventure | Jump to any scene, see and change past choices, skip or repeat a line, text speed, unlock all endings |
| Role-playing (RPG) | Set level and skills, give gold and gear, start or finish any quest, what people think of you |
| Soulslike, Melee action, Fighting | Boss health, pick the enemy's next move, show hit shapes and timing windows, endless stamina, fight speed |
| Stealth | Show what guards see and hear, how alert they are, be invisible, reset the alarm |
| Horror | Trigger a scare, where the monster is, darkness, flashlight battery, turn the monster off |
| Naval and vehicle | Wave height, wind strength and direction, speed, weight and steering, flip upright, damage and repair, refuel |
| Racing | Any car and track, grip, engine and brakes, put back on the track, skip to the last lap, rivals' skill, ghost car |
| Simulation and tycoon, Cozy life | Money, skip a day or a month, number of customers, staff mood, set off an event, unlock everything |
| Strategy, Tower defense | Resources, reveal the map, instant building, control either side, skip turns, show what the computer plans |
| Roguelike, Card game | Pick any upgrade, jump to any floor, set the random seed, replay the same run, start at any difficulty |
| Platformer, Metroidvania | Unlock any ability, run speed, jump height, gravity, jump to any checkpoint, show the path of the last jump |
| Puzzle, Rhythm | Jump to any puzzle or song, solve it, undo, show the answer, reset only this one |
| Co-op, Party, MMO | Add a pretend second player, switch between players, make the connection worse, bring everyone to me |
| Sandbox | Spawn anything, endless resources, freeze moving things, clear everything, save and load a setup |

Most useful first means: what he'll touch every time he plays. Sliders that change how it **feels** (speed, jump, steering, recoil) beat ones that only skip ahead, because that's how the game gets good.

## "Something's wrong here"
One button saves a picture and a short text file: build name and commit, map, position and where he's looking, time, weather, camera, frame rate, and everything changed from normal. It also copies the text, so he can paste it to the Lead. Nobody has to describe where the bug is, and the tester can go to the exact spot.

## How to build it
- **First version:** two medium jobs. Esc with the bold settings in `.team/settings.md`, then F10 with time of day, camera, go to, reset, frame rate and All settings. Add the rest as the game needs it.
- **Changes show right away,** while the menu is open. Let the sky and water update even though the game is paused.
- **One list of settings in code:** name, group, lowest, highest, normal value, what it changes. The menu draws itself from that list, so adding a slider is one entry, not a new screen.
- **Same controls as console commands,** like `dev.time 18.5` or `dev.goto camp`. Then scripts can set up a test or a picture without clicking, which saves usage.
- **Change the real value** the game already uses. Never keep a second copy that can disagree.
- **Reset to normal** puts back the game's own values, and shows which settings are changed.
- **Remembers** player settings between runs. Test settings go back to normal at start, unless he ticks "keep".
- **Keep it out of the finished game:** build the testing part only into non-shipping builds (in Unreal, behind `!UE_BUILD_SHIPPING`), so it isn't only hidden. Play-test builds must therefore be Development builds, or it won't be there.
- **Playing with others:** an online game can't really pause. Open the menu without pausing, and the server checks permission for every test action. Keep these out of public sessions.
- It costs nothing while closed: no work every frame.

## Check it
- Esc and F10 each open only their own menu, and never both at once
- Opens and closes everywhere: walking, in a vehicle, in water, while dying
- Every control does something you can see, and reset undoes all of it
- Go to never drops you under the ground or inside a wall
- The mouse is free in the menu, and back in the game afterwards
- Works in the packaged build, not just the editor
- The finished-game build has no test part
- Frame rate with the menu closed is the same as before

## Testers: use it
Set up the case with the menu or its commands: the worst weather, night, low health, the far end of the map. Write the settings in the report. **Measure speed with everything at normal,** because slow motion, free camera and the Show group change the numbers.
