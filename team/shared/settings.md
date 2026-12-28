# Settings, the full list

Every game gets full settings from its first Esc menu, so the owner never has to ask for a missing one. Search this page for the group you need.

## Everything is on the list, only working ones show
All settings below go in the game's one list in code from the start. Each has a state:

| State | What the player sees | When |
|---|---|---|
| **On** | It's in the menu | It changes something you can see, hear or feel, and it's saved |
| **Waiting** | Nothing | The game doesn't have that part yet. The list says what it waits for, like "music" |
| **Not here** | Nothing | It will never fit this game, with the reason |

- **The owner sees them all:** F10 > **All settings** shows every one with its state and what it waits for, with a count, like "41 on, 12 waiting, 6 not here". `docs/dev-menu.md` doesn't repeat the list.
- **A new system isn't done until its settings are On.** Music goes in: music volume goes On in the same job.
- **Never show a dead one.** A setting that does nothing yet is Waiting, not greyed out.
- **Grey out** only what the player can fix here, with the reason beside it: "Needs VSync off". What this PC can't do (HDR, frame generation) is hidden from players and named under All settings.

## The list
**Bold** ones are On in the first version. The rest starts as Waiting or Not here. Leave out what the type of game never uses.

| Group | Settings |
|---|---|
| Keyboard and mouse | **mouse sensitivity**, across and up/down apart, aiming sensitivity, **flip up/down**, mouse smoothing (off), swap mouse buttons, scroll direction, **hold or press once** for sprint, crouch and aim |
| Key binds | **every action can be changed**, a second key for each, mouse buttons and wheel too, **warn when a key is taken, with Swap and Cancel**, **reset one**, **reset all**, search |
| Controller | **sensitivity**, **flip up/down**, **dead zone** for each stick, response curve, trigger point, **vibration strength**, swap sticks, left-handed, ready-made layouts, **change every button**, aim assist, **button pictures that match** (Xbox, PlayStation), which player has which controller |
| Display | **full screen, borderless or window**, **resolution**, which screen, **frame limit**, frame limit in the background, **VSync**, **brightness with a test picture**, HDR and its brightness, safe area for a TV, frame counter |
| Graphics | **Low, Medium, High, Epic and Custom**, **pick for this PC**, **check my PC again**, **upscaling (TSR, DLSS, FSR, XeSS: only what the PC has) and its quality**, frame generation, **render scale**, sharpness, view distance, shadows, light bounce (global illumination), reflections, textures, effects, plants, clouds and fog, water, anti-aliasing, ray tracing, motion blur, film grain, lens effects, depth of field |
| Sound | **everything**, **music**, **effects**, voices, surroundings, menu, which speakers or headphones, headphones or speakers mix, small or big loudness range, **quiet when the game is in the background**, mono |
| Game | difficulty, **field of view** (first and third person apart), camera distance and side, **camera shake**, head bob, hints, HUD size, HUD parts on or off, crosshair, damage numbers, units, saving by itself, **language** |
| Easier to play and see | **text size**, subtitles, their size and background, who is speaking, sounds shown as signs, colour-blind help with any colour choice, high contrast, less movement on screen, less flashing, hold instead of repeated pressing, longer time limits, menu read aloud |
| Playing together | voice chat, push to talk, its key and volume, which microphone, text chat, mute and block, show names, who may join, connection quality on screen |
| This game | save folder, delete saves (asks twice), what is sent and a switch for it, version, credits and licences |

## How they behave
- Changes show right away. No Apply button, except for screen mode and resolution: they go back by themselves after 15 seconds unless the player keeps them.
- Every setting has a plain line that says what it does, and for graphics how much speed it costs. The changed ones have a mark and their own reset. Each page has **Back to normal**.
- **The whole menu works with only a mouse, only a keyboard and only a controller.** The first start checks the PC and picks graphics that run well on it, and the launcher says before the download what to expect: `.team/pc-check.md`.
- Saved on the PC, apart from the save games, with a version number. A damaged or older file never stops the game: keep what can be read, use normal for the rest and say so.
- Reachable from the title and from Esc. Closing never loses a change.

## How to build it in Unreal
- One list, the same one the dev menu draws from (`.team/dev-menu.md`): name, group, plain line, kind, range, normal value, state, what it waits for, how it's read and set. The pages, the search, All settings and the test below all come from it.
- Graphics and screen: build on `UGameUserSettings`. "Pick for this PC" starts with its hardware benchmark and then measures the real game (`.team/pc-check.md`). Presets are Unreal's scalability groups. Offer an upscaler only when its plugin says the PC supports it.
- Keys and controller: Enhanced Input with its user settings and mappable keys, so rebinding, saving and button pictures use one source. Escape stays Esc. F10 stays fixed or can be moved, but nothing else may take it.
- Sound: a sound class or audio bus for each volume from the first sound on, so a new sound only has to pick its group.
- Check the class and plugin names against the Unreal version of the game before building.

## Check it
- A script goes through the list: every On setting changes its real value, is still there after a restart, and resets.
- Nothing On is dead, nothing Waiting shows, and every Waiting one names what it waits for.
- Unplug the controller, change screens, use the smallest window and the biggest text.
- Take a key that's in use, cancel, swap, reset. Nobody can end up without a way to open or leave the menu.

The "easier to play and see" group follows Microsoft's Xbox Accessibility Guidelines. Look there for the details of one.
