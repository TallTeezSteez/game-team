# The PC check: every player gets settings that run well

For the people who play the game. It looks at their PC, picks graphics that run smoothly, and says so in plain words. Two moments: in the launcher before the download, and in the game at the first start.

**Three rules**
- It helps, it never locks anybody out. Only "won't start at all" stops a download, with the reason.
- It never promises a speed nobody measured. A guess is called a guess.
- The player's own choices win. A new check never writes over them without asking.

## What the game needs: `docs/pc-needs.md`
One table the launcher, the store page and the friends' page all read. Every line comes from a real PC that played it.

| Level | Card and its memory | Memory | Screen | Measured: average, slowest 1% | Which PC, version, date |
|---|---|---|---|---|---|

Plus the free space it needs, the Windows version and DirectX 12. Nothing measured for a level yet? Write "not measured". **The smallest PC** the owner wants to reach is in `.team/my-team.md`. "Typical" is a card with 8 GB, 16 GB of memory and a 1920 x 1080 screen, the most common in Steam's survey of October 2026.

## 1. In the launcher, before the download
Read the Windows version, card, its memory, the PC's memory and the free space. Compare, and show one line:

| Line | When |
|---|---|
| **Runs well** | At or above a measured level that reached the target |
| **Runs on lower settings** | Between the lowest measured level and that one |
| **Probably too slow** | Below the lowest measured level. Say what is short, and let them download |
| **Won't start** | No DirectX 12, too old a Windows, or no room. Say how to fix it if they can |
| **We don't know this card** | The game checks itself at the first start |

- With two cards, take the one the game will use. Laptops often have a slow and a fast one.
- It all stays on that PC. Nothing is sent, unless they send feedback and see what's in it.
- It's the launcher's own job in its own repo (`.team/launcher.md`). The game only delivers its needs.

## 2. In the game, at the first start
One short screen, "Getting the game ready for your PC", with a bar and **Skip**.

1. **Prepare first.** Wait until the shaders are done (`FShaderPipelineCache::NumPrecompilesRemaining()` at 0). Measured before that, every PC looks slow.
2. **Guess.** `UGameUserSettings::RunHardwareBenchmark` with work scale 10, then `ApplyHardwareBenchmarkResults`. The screen freezes for a moment. Its limits (`PerfIndexThresholds` in `DefaultScalability.ini`) are Epic's until we set our own from measured PCs.
3. **Correct the guess.** Too little card memory: textures down. High resolution: upscaling on. A laptop on battery: say that plugged in is faster.
4. **Test drive.** About 20 seconds along a fixed path through the heaviest place in the game, with the game's own sounds and people. Take the average and the slowest 1%.
5. **Too slow? One step down, then measure again,** at most three times. Order, from what you notice least:
   1. Upscaling a step stronger, down to 58% of the screen's width
   2. Shadows
   3. Light bounce and reflections
   4. Fog, clouds and effects
   5. Plants and view distance
   
   **When the processor is the slow part** (the card waits for it), upscaling does nothing: start with view distance, crowds and shadows.
6. **Still too slow at the lowest?** Aim for a steady 30 instead of a shaky 45, and say so.
7. **Tell them,** in one line with two buttons: "Your PC runs this well on Medium, about 60 pictures a second. **Play** / **Change it**."

**Never touch** what changes the play or how easy it is to read: text size, field of view, brightness, enemies at a distance, input.

## 3. Later
- **Settings > Graphics > Check my PC again** shows what it found, what it changed, and **Put it back**.
- Slow for a minute while playing, outside loading: one small offer to make it smoother, once. "No" means no for this version.
- A new card, or a new version that's much heavier: offer the check again.

## Low has to be a real look
- Look at each level in the game's darkest and brightest place. In Unreal 5.9 Low turns Lumen off and Medium uses a lighter one, so a room that was lit by bounced light can go black. Give it its own light there.
- Low still has to match `docs/style.md`: simpler, never broken. The styles with flat color and few textures are the cheapest to run.
- Nobody on Low may see through grass another player hides in. Playing against each other: the same cover on every level.

## Check it
- **F10 > Pretend a smaller PC:** less memory for textures, a lower first guess, and the first-start screen again. That tests the steps and the words. It can't make this PC slow, so it proves nothing about speed.
- A first start like a new player's: `-clearPSODriverCache`, no settings file.
- **A real small PC before the first version for friends.** Any old laptop will do. Ask the owner for one, or ask a friend who has one. Write what it measured in `docs/pc-needs.md`.
- Skip, a window that isn't in front, a resolution change and quitting halfway leave settings that work.
- Two runs on the same PC pick the same level.

**Size:** two medium jobs, the first start and then the launcher's line. Do the first with the graphics settings (`.team/settings.md`), and set the limits once the game has its real places.

Sources, read on December 28, 2026: [Epic on Lumen's levels](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-performance-guide-for-unreal-engine), [Epic on preparing shaders](https://dev.epicgames.com/documentation/en-us/unreal-engine/pso-precaching-for-unreal-engine), [Tom Looman on the benchmark](https://tomlooman.com/unreal-engine-optimal-graphics-settings/), [Steam's numbers](https://ixbt.games/en/news/2026/11/29/bolsinstvo-pk-geimerov-v-steam-igraiut-v-1080p-valve-predstavila-srednestatisticeskii-pk-v-oktiabre-2026-goda.amp.html). Check the names against the game's Unreal version before building. Nobody on this team has built this screen yet.
