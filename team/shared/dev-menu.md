# The pause and test menu

Every game gets one early, right after the first thing you can walk around in. Wyatt uses it to change the game while he plays. The team uses the same controls to test. It grows with the game: **a new system isn't done until its main settings are in the menu.**

A game that already has one keeps it. Add what's missing from this list; don't rebuild it.

## Two parts, one menu
Press **Esc** (Start on a controller). The game pauses.

**For every player, stays in the finished game**
- Resume, settings, reset to normal, quit
- Mouse and stick sensitivity, flip up/down look, field of view
- Sound levels, text size, screen shake

**For testing, left out of the finished game**

| Group | What's in it |
|---|---|
| **World** | Time of day, length of a day, freeze time, weather from calm to worst |
| **Camera** | First or third person, distance, height, free-flying camera, hide everything on screen |
| **Go to** | Named places, back to start, save this spot, go to my saved spot |
| **Player** | Can't be hurt, fly or walk through walls, full health, give items, faster walking |
| **Game** | Slow motion and fast forward, spawn an enemy or object, enemies on or off, restart the area |
| **Show** | Frame rate and milliseconds, position, collision shapes, what the enemies see |
| **Report** | "Something's wrong here" (below) |

Put in only what the game has. No weather in the game, no weather slider.

## "Something's wrong here"
One button saves a picture and a short text file: build name and commit, map, position and where he's looking, time, weather, camera, frame rate, and everything changed from normal. It also copies the text, so he can paste it to the Lead. Nobody has to describe where the bug is, and the tester can go to the exact spot.

## How to build it
- **First version small:** pause, time of day, camera, go to, reset, frame rate. One medium job. Add the rest as the game needs it.
- **Changes show right away,** while the menu is open. Let the sky and water update even though the game is paused.
- **One list of settings in code:** name, group, lowest, highest, normal value, what it changes. The menu draws itself from that list, so adding a slider is one entry, not a new screen.
- **Same controls as console commands,** like `dev.time 18.5` or `dev.goto camp`. Then scripts can set up a test or a picture without clicking, which saves usage.
- **Change the real value** the game already uses. Never keep a second copy that can disagree.
- **Reset to normal** puts back the game's own values, and shows which settings are changed.
- **Remembers** player settings between runs. Test settings go back to normal at start, unless he ticks "keep".
- **Keep it out of the finished game:** build the testing part only into non-shipping builds (in Unreal, behind `!UE_BUILD_SHIPPING`), so it isn't only hidden. Play-test builds must therefore be Development builds, or it won't be there.
- **Playing with others:** an online game can't really pause. Open the menu without pausing, and only the host may use the test part.
- It costs nothing while closed: no work every frame.

## Check it
- Opens and closes everywhere: walking, in a vehicle, in water, while dying
- Every control does something you can see, and reset undoes all of it
- Go to never drops you under the ground or inside a wall
- The mouse is free in the menu, and back in the game afterwards
- Works in the packaged build, not just the editor
- The finished-game build has no test part
- Frame rate with the menu closed is the same as before

## Testers: use it
Set up the case with the menu or its commands: the worst weather, night, low health, the far end of the map. Write the settings in the report. **Measure speed with everything at normal,** because slow motion, free camera and the Show group change the numbers.
