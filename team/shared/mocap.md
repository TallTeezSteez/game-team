# Mocap at home

The owner films themselves with one phone, and you turn it into an animation. The page for them, with what to get and how to film, is "Mocap at home" on the cheat sheet (`savepoint/cheat-sheet.html` in the game-team repo). This is your side. Checked in Epic's pages on December 28, 2026, not yet run by us: write what really worked into the game's `.team/lessons.md`.

## Before they film
- **Is it the right tool?** Good for work, gestures, sitting, limping, cutscenes and the timing of a hit. Walks, runs and climbs come from the Game Animation Sample. Two people touching, rolls and spins: tell them it will need handwork.
- **Give them a shot list:** the name of each move, how long, which side faces the camera, what they hold. One move per video, three tries each.
- **PC:** Windows, a DirectX 12 card like an RTX 3070 with 8 GB or better, 32 GB of memory. Unreal 5.8 or newer, best 5.9. The MetaHuman Animator plugin on, and Epic's free Markerless Motion Capture plugin: the owner gets it on Fab themselves. It takes Unreal's turn on that PC (`.team/builders.md`).

## Check the video first
Send it back before solving, not after: 60 fps and steady, HD or more, whole body from head to feet with space around it, one person, nothing in front, even light, clothes and shoes that stand out from wall and floor. People reported trouble with 29.97 and 30 fps, and with a frame rate that reads 0 in the capture data.

## Do it
1. Keep the videos outside Git and outside every public place. They're in them, and maybe their home.
2. Import with Capture Manager in Live Link Hub, or its Python calls. That makes the capture data asset.
3. A MetaHuman Performance asset, body tracking on, process, export an animation sequence. Leave tilt correction on. In 5.9 every step has a Python call: look it up in the installed engine, don't guess names.
4. Retarget. 5.9 solves in the size of the performer on a new skeleton (`RTG_SMPLFN_MH` is the retargeter for MetaHumans), so it always needs this step. A game character with another skeleton needs its own retargeter.
5. Face apart, filmed close: Live Link Face on an iPhone 12 or newer, or a webcam. Join face and body in a level sequence.
6. Clean up: feet pinned to the floor, hands on the prop, start and end cut, loops closed, the hit on the exact frame gameplay expects. Then exaggerate a little.
7. Show it in the game at normal speed, next to the old one.

Solved with 5.8's plugin before? Solve the video again in 5.9 for the better hands, so keep the videos until the move is approved.

## Limits
Beta. One performer, a camera that stands still, Windows only. It runs on their own PC, nothing is uploaded. Any website that does this gets their video: ask first.
