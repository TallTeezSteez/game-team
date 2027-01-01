# Word book: plain words to game-dev words

Agents: search this file for the words you need. Don't read it all into the thread.
The owner's own shortcuts are in `.team/my-words.md`, and they win over this file.

Each row: what the owner might say | the game-dev term | what it means.

## Look and light

| You might say | Game-dev term | What it means |
|---|---|---|
| the overall look | art direction | The agreed style everything has to match |
| the picture we're copying the feel of | reference, concept art | The image the result is judged against |
| the light bounces around like real life | global illumination (Lumen) | Light that hits one thing and softly lights the things near it |
| shiny or mirror-like water and metal | reflections, ray tracing | Surfaces that show what's around them |
| sunbeams through the trees | volumetric light, god rays | Light you can see in fog, dust or mist |
| too washed out, too pale | contrast, colour grading | The final colour pass over the whole picture |
| too bright, too dark | exposure | How much light the game camera lets in |
| glow around bright things | bloom | Soft halo on lamps, sun and fire |
| blurry background | depth of field | Only the thing you look at is sharp |
| dark corners where things touch | ambient occlusion | Soft shadow in cracks and under objects |
| the sun moves | day/night cycle | Time of day changes the light and sky |
| jagged edges, shimmer | aliasing | Stair-step edges; fixed by anti-aliasing |
| smeary when I move | ghosting | Leftover trails from the smoothing method |
| the mood | tone, atmosphere | What the light, colour and sound make you feel |
| real fog the light shines through | volumetric fog | Mist with depth that catches sun and lamps, and holds shadows |
| mist sitting low over the water | height fog | Thicker near the ground, thinner higher up |
| light beams from a window or lamp | light shafts | Visible rays where light cuts through dust or mist |
| the most real light there is | path tracing | Follows light the full way, for pictures and films. Too slow to play |
| soft light from the whole sky | sky light | Fills shadows with the sky's own colour |
| a sky that changes by itself | sky atmosphere | Real air colours: blue noon, red sunset, haze far away |
| real clouds with shape | volumetric clouds | Clouds with depth that the sun lights and that cast shade |
| the low sun just before evening | golden hour | Long shadows and warm light |
| light from a real photo of a sky | HDRI, image-based lighting | A wrap-around picture that lights the scene |
| bright parts shine, dark parts keep detail | HDR, dynamic range | More steps between black and the brightest white |
| fits all that light on my screen | tone mapping | Squeezes real brightness into what a monitor can show |
| eyes getting used to the dark | auto exposure, eye adaptation | The picture slowly brightens or darkens |
| warm light, cool light | colour temperature, white balance | Orange lamps against a blue evening |
| a ready-made colour look | LUT, film look | One table that shifts every colour |
| sharp shadows up close | virtual shadow maps | Very fine shadows that hold up at 4K |
| soft edge on a shadow | penumbra, soft shadows | Shadows blur the farther they fall |
| tiny shadow right where things touch | contact shadows | Keeps small things from looking like they float |
| light from behind around the edges | rim light, backlight | Lifts a person off the background |
| main light, soft light, edge light | key, fill and rim | The three lights that shape a face |
| light saved ahead of time | baked lighting, lightmaps | Fast, but it can't move |
| light worked out as you play | dynamic lighting | Sun and lamps can move and change |
| reflections only of what's on screen | screen-space reflections | Cheap, but they vanish at the screen edge |
| mirrors the whole room, even behind me | ray-traced reflections | Real reflections, also of things off screen |
| a saved reflection of one spot | reflection capture, cubemap | Cheap stand-in for real reflections |
| surfaces shine more at a low angle | Fresnel | Water is see-through below you and a mirror far out |
| speed blur | motion blur | Smears fast movement like a film camera |
| colour fringes or dots like old film | chromatic aberration, film grain | Lens effects. A little goes a long way |
| dark corners of the picture | vignette | Draws the eye to the middle |
| crisp, clean picture | clarity, sharpening, texture filtering | Enough pixels, sharp textures and a light touch of sharpening |

## Models and textures

| You might say | Game-dev term | What it means |
|---|---|---|
| the 3D thing itself | mesh, model | The shape |
| the rough version first | greybox, blockout | Plain shapes to test size and fun before any art |
| the picture wrapped on it | texture | Colour and detail images on a model |
| how the surface acts (wet, rough, metal) | material, PBR | Settings for how it takes light |
| looks plastic | roughness, specular | Too evenly shiny; needs rough and smooth variation |
| bumps that aren't really there | normal map | Fakes small detail with light |
| I can see the pattern repeat | tiling, texture repetition | The same square showing over and over |
| worn, weathered, beat up | wear, weathering, edge wear | Scratches, dirt, fading and salt where they'd really be |
| too much detail, slows it down | poly count, triangles | How many little faces make up the shape |
| super detailed rocks without lag | Nanite | Unreal's system for very detailed models |
| it changes shape when I back up | LOD pop | Swapping to a simpler version too visibly |
| flattening the model to paint it | UV unwrap | How the texture is laid out on the shape |
| the size feels wrong | scale | Real-world size compared with the character |
| ladder, crate, barrel, small stuff | props | Objects that dress the world |
| pieces that snap together | modular kit | Walls, planks and rails built to combine |
| the outline of it | silhouette | Can you tell what it is from its shape alone? |
| the star piece people will remember | hero asset | Gets the most time: the ship, the main character |
| the pure colour, no light in it | albedo, base colour | The first picture of a PBR material |
| is it metal or not | metallic | On or off. Almost nothing real is in between |
| small bumps that really stick out | displacement, tessellation | Real depth in the surface, not faked with light |
| depth in bricks without more model | parallax occlusion | Looks deep from most angles, flat at the edge |
| light glowing through skin, wax or leaves | subsurface scattering | Ears and fingers glow against the sun |
| soft fuzz on velvet or wool | sheen, cloth shading | A light edge on fabric |
| lacquer over paint | clear coat | A second shiny layer, like on a car |
| shine that runs one way, like hair or brushed steel | anisotropy | The highlight stretches along the lines |
| glows by itself | emissive | Lamps, screens, embers |
| see-through, or cut-out holes | translucency, opacity mask | Glass against leaves and nets |
| all the surface maps in one picture | packed texture, ORM | Saves memory: shadow, roughness and metal together |
| extra fine detail up close | detail map, detail normal | A small pattern that shows when you lean in |
| one material, many looks | master material, material instance | Change one, or change all |
| no stretching on slopes and cliffs | triplanar mapping | Lays the texture on from three sides |
| hides the repeat | macro variation, stochastic tiling | Big soft changes across a repeating texture |
| texture from photos of the real thing | photogrammetry, scans | Real stone or bark turned into a model |
| copy the detail of a fine model to a light one | baking, high to low poly | Looks rich, runs fast |
| same sharpness on everything | texel density | Texture pixels for each metre, kept equal |
| blurry until it loads | texture streaming, mipmaps | Loads the size that's needed for the distance |
| softened edge that catches light | bevel, chamfer | Real edges are never razor sharp |
| layout of bricks or paving | bond, coursing, joints | Rows that line up, with the seams shifted evenly |
| two surfaces flicker through each other | z-fighting | Two faces in the same place |
| poking through clothes or walls | clipping | One model passes through another |

## World and nature

| You might say | Game-dev term | What it means |
|---|---|---|
| the ground | landscape, terrain | The big sculpted ground surface |
| plants and trees everywhere | foliage, scatter | Many copies placed by rules |
| looks planted in rows | procedural placement (PCG), variation | Random size, turn and spacing so it feels natural |
| making a spot look lived in | set dressing | Props that tell you who was here |
| the world shows the story by itself | environmental storytelling | A wreck, a grave, a cold campfire |
| I don't know where to go | leading lines, landmark, wayfinding | Shapes, light and tall things that guide your eye |
| a place worth finding | point of interest (POI) | A spot that rewards exploring |
| how the place is laid out | level design | Routes, cover, views and pacing |
| things appear out of nowhere | pop-in, streaming | Objects load too close to you |
| big world without loading screens | World Partition, level streaming | Loads only the part near you |

## Water, weather and ships

| You might say | Game-dev term | What it means |
|---|---|---|
| how the boat floats | buoyancy | Pushing up on the hull where it sits in water |
| rocks side to side / front to back / turns | roll / pitch / yaw | The three ways a ship tips and turns |
| feels too light, like a toy | mass, inertia, damping | Weight, how slowly it starts and stops, how fast rocking dies |
| rough seas | sea state, wave amplitude | How tall and steep the waves are |
| long rolling waves | swell, wavelength | Distance between wave tops |
| white tops on waves | whitecaps, crest foam | Foam where waves break |
| trail behind the ship | wake | Foam and waves left by the hull |
| water off the front of the ship | bow spray | Splash when the bow hits a wave |
| waves rolling up the beach | shoreline, run-up, swash | Water sliding up and back on sand |
| see-through shallow water | absorption, scattering | Why shallows are turquoise and deep water is dark |
| light wobbling on the sea floor | caustics | Moving light patterns under water |
| the storm builds up | weather blend, storm intensity | One value that drives waves, wind, rain and sky |
| flips over | capsize | Tips past the point it can come back from |
| puddles and wet stone after rain | wetness, puddles | Darker colour and smoother shine, with water in the low spots |
| rain you can see falling | rain streaks, splashes | Drops in the air, and rings where they land |
| fine mist off breaking waves | sea spray, spindrift | Droplets the wind carries |
| water shape from real wave maths | FFT ocean, Gerstner waves | Two ways to build moving waves |
| things behind water or glass look bent | refraction | Light turns when it passes into water |
| how clear the water is | turbidity, clarity | Silt and algae shorten how far you see |
| far mountains turn pale and blue | aerial perspective | Air between you and them. Makes distance feel real |
| ship breaks where you hit it | destruction, fracture (Chaos) | Pieces break off at the point of impact |

## Characters and animation

| You might say | Game-dev term | What it means |
|---|---|---|
| the bones inside | rig, skeleton | What lets a character move |
| the skin bends weird | skin weights, deformation | Which bone pulls which part of the skin |
| feet slide on the ground | foot sliding | Step speed doesn't match move speed |
| feet float or sink on slopes | foot IK | Bends the legs so feet land on the ground |
| smooth between walk and run | blending, motion matching | Picks and mixes moves with no jerks |
| the wind-up before a swing | anticipation, startup | Tells you a hit is coming |
| the bit after a swing | recovery, follow-through | The time before you can act again |
| stiff, robotic | weight, easing, overlap | Needs slow-in, slow-out and parts that lag behind |
| standing around moves | idle | Breathing and small shifts |
| clothes and hair move | cloth simulation, physics bones | Moves by itself with motion and wind |
| the face talking | facial animation, lip sync | Mouth and expression matching the voice |
| grabbing the wheel in the right spot | hand IK, interaction alignment | Hands land exactly on the object |
| goes limp when dead | ragdoll | Physics takes over the body |
| takes bigger or smaller steps | stride length, stride warping | Step size matched to the speed she moves |
| how fast the legs go | cadence, step rate | Steps a minute |
| hips and shoulders move with the step | weight shift, counter-rotation | They turn against each other in a real walk |
| eases in and out of walking | start and stop transitions | No sliding, no snapping |
| leans into a turn | lean, banking | Weight moves before the feet do |
| the animation moves the person | root motion | The body drives the distance, so feet stay put |
| real person's movement recorded | motion capture | Played back on the character |
| blinks, and looks at things | eye tracking, look-at, saccades | Small eye moves that make a face alive |
| expressions as sliders | blend shapes, morph targets | Smile, blink and brow mixed by numbers |
| real strands of hair | groom, strand hair | Single hairs, or cards when it has to be cheap |
| looks almost human, but creepy | uncanny valley | Close to real, with something a little off |

## Effects and transitions

| You might say | Game-dev term | What it means |
|---|---|---|
| smoke, sparks, splashes, fire | VFX, particles (Niagara) | Unreal's effects tool |
| the flash when a gun fires | muzzle flash | Quick light and smoke at the barrel |
| marks left behind | decals | Footprints, scorch, blood, bullet holes |
| the screen shakes | camera shake | Small jolts that sell an impact |
| hits feel weak | impact feedback, game feel, juice | Sound, shake, flash and pause working together |
| tiny freeze when you hit | hit stop | A split-second pause that makes a hit feel heavy |
| fade between places | transition | Fade, cut or wipe from one scene to another |
| the movie parts | cutscene, cinematic (Sequencer) | Scenes you watch |
| little specks floating in the light | dust motes, light particles | Tiny particles that catch the sun |
| sparks and glowing ash | embers | Small bright particles that rise and fade |
| picture made of a few frames, like a flame | flipbook, sprite sheet | A small film on a flat card |
| lots of particles without slowing down | GPU particles | The graphics card moves them |
| smoke that really swirls | fluid simulation | Worked out live, or baked first |
| particles that fade into things | soft particles, depth fade | No hard line where smoke meets a wall |
| heat wobble in the air | heat haze, distortion | Bends the picture behind it |
| ribbon behind a sword or a boat | trail, ribbon | A strip that follows the movement |

## Sound

| You might say | Game-dev term | What it means |
|---|---|---|
| background sounds | ambience | Wind, waves, birds under everything |
| little one-off sounds | SFX, one-shots | A footstep, a click, a crate opening |
| sound comes from where it is | spatial audio, attenuation | Direction, and fading with distance |
| muffled behind walls or under water | occlusion, low-pass filter | Cuts the high sounds |
| echo in a cave | reverb | The room's sound |
| music picks up in a fight | adaptive music | Layers added by what's happening |
| crew yelling things | barks | Short lines that react to events |
| everything's too loud together | mix, ducking | Turning some sounds down so others are heard |
| same footstep every time | sound variation | Several takes with small pitch changes |

## Gameplay and progression

| You might say | Game-dev term | What it means |
|---|---|---|
| what you do over and over | core loop | The main cycle: explore, gather, build, sail, fight |
| the fun of the first minute / hour / month | moment-to-moment, session loop, meta loop | The same question at three time scales |
| how it controls and feels | game feel | Response, weight and feedback |
| getting stronger over time | progression | New gear, skills and places |
| grindy but worth it | reward schedule | How often and how much the work pays off |
| too easy, too hard | difficulty curve, balance, tuning | Numbers that decide the challenge |
| where you get stuff and lose stuff | economy: sources and sinks | What gives resources and what uses them up |
| losing your gear when you die | death penalty, stakes, full loot | What dying costs |
| things that could go either way | risk versus reward | Better loot in more dangerous spots |
| it teaches you without telling you | onboarding, tutorialisation | Learning by doing |
| you can't go there yet | gating | Needs a tool, ship or skill first |
| different every time | replayability, emergent gameplay | Systems that mix into new situations |
| how wanted you are | heat, notoriety | How hard enemies hunt you |
| hunger, thirst, cold | survival meters, status effects | Needs you manage |
| making things from things | crafting, recipes | Turning resources into gear |
| what makes ours ours | unique selling point, pillars | The 3 or 4 ideas every feature must serve |
| the smallest version that's fun | vertical slice | One small part at finished quality |
| just to see if it works | prototype, spike | Quick throwaway test |

## Combat and enemies

| You might say | Game-dev term | What it means |
|---|---|---|
| how long it takes to kill | time to kill (TTK) | Pace of a fight |
| where the hit counts | hitbox, hurtbox | The shapes used to decide a hit |
| the hit registered wrong | hit registration | Whether the game agrees with what you saw |
| instant bullet / bullet that flies | hitscan / projectile | A musket ball or cannonball is a projectile |
| gun kick | recoil | How the aim jumps when firing |
| bullets go wide | spread | Random aim error |
| blocking at the right time | parry window | The short time a block counts as perfect |
| cancel out of a move | animation cancelling | Ending a move early |
| enemy warns you first | telegraph, tell | A sign you can react to |
| how enemies think | AI, behaviour tree, state tree | Rules for what they do next |
| enemies find their way | navigation, pathfinding, NavMesh | The map of where they can walk |
| enemies notice you | perception, aggro | Sight, hearing and when they attack |

## Camera, controls, menus

| You might say | Game-dev term | What it means |
|---|---|---|
| through his eyes / behind him | first person / third person | Where the camera sits |
| how wide I can see | field of view (FOV) | Wider shows more, but stretches the edges |
| feels delayed | input lag, latency | Time from press to seeing it |
| stuff on screen while playing | HUD | Health, compass, ammo |
| less stuff on screen | diegetic UI, minimal HUD | Shown in the world: a real compass in hand |
| menus and buttons | UI (UMG) | Screens you click |
| how easy the menus are to use | UX, flow | Steps and clarity |
| little moves on buttons | UI animation, micro-interaction | Small feedback on hover and press |
| a menu to change things while testing | debug menu, dev menu, cheats | Time of day, camera, jump to places; not in the finished game |
| fly around without the character | free camera, noclip | Look at anything from anywhere |
| where you start or come back | spawn point, checkpoint | Places the game can put you |
| the "press E" message | interaction prompt | Tells you what you can use |
| settings so more people can play | accessibility options | Text size, colour-blind modes, key changes |
| the menu when I press Esc | pause menu | Resume, settings, quit |
| change what a key does | key binds, remapping | Any key for any action |
| stick moves when I don't touch it | dead zone, stick drift | How far a stick moves before it counts |
| aim helps me on a controller | aim assist | Slows or pulls the aim near a target |
| pictures of the buttons | button glyphs, prompts | Match the controller that is plugged in |
| full screen without the black flash | borderless window | Fills the screen and lets you switch fast |
| the list of all settings in code | settings registry, data-driven menu | Add one entry, and the menu shows it |
| a switch that hides unfinished parts | feature flag | On, off or waiting, without removing the code |
| commands you type | console commands | Like dev.time 18.5 |

## Story

| You might say | Game-dev term | What it means |
|---|---|---|
| the background of the world | lore | History the player can discover |
| the main thing that happens | main plot, critical path | What you must do to finish |
| side stuff | side quests | Optional stories |
| the big moments | story beats | Points where something changes |
| your choices change things | branching, consequences | Different results from what you do |
| notes and items that tell the story | collectibles, found documents | Story you pick up |

## Multiplayer

| You might say | Game-dev term | What it means |
|---|---|---|
| everyone sees the same thing | replication | Copying game state to each player |
| the computer that's in charge | server authority | The server validates actions and decides the outcome |
| a friend runs the game | listen server, player-hosted | One player's PC is the server |
| teleporting players | rubber-banding, desync | Two PCs disagree on where you are |
| moves right away even with lag | client prediction | Your PC guesses, then the server confirms |
| starting everyone over | wipe | Reset of saved progress |
| hop into my friend's game | listen server, peer-hosted | One player's PC runs the game |
| the server that's always on | dedicated server | Runs without a player |
| a code to get in | invite code, join code | Lets a friend in without an address |
| someone who keeps order | moderator, admin tools | Can send people away. The server checks it |
| who's allowed in | allow list, access control | People with a code that still counts |
| a server only for us | private session | Only invited people see it |

## Speed and tech

| You might say | Game-dev term | What it means |
|---|---|---|
| laggy, choppy | low frame rate (fps) | Pictures per second; 60 is the usual goal |
| little freezes | hitch, stutter | One slow frame, often loading or shaders |
| time we have for each picture | frame budget | 16.6 ms per frame at 60 fps |
| finding what's slow | profiling | Measuring, not guessing |
| what slows it: brain or graphics card | CPU bound / GPU bound | Which part is the limit |
| too many separate things to draw | draw calls, instancing | Grouping copies is faster |
| waiting for shaders | shader compilation | Unreal preparing materials |
| the visual node stuff | Blueprints | Unreal's visual scripting |
| code | C++ | Faster, for the heavy systems |
| the playable file | build, package | A version you can run without the editor |
| it broke something that used to work | regression | Why we re-test old things |
| how to make the bug happen | repro steps | Exact steps, so it can be fixed |
| makes the game faster by drawing smaller | upscaling (TSR, DLSS, FSR, XeSS) | Draws fewer pixels and fills in the rest |
| fake frames in between | frame generation | Smoother to look at, not faster to react |
| picture tears in half | screen tearing, VSync | The screen and the game out of step |
| picks settings for my PC | hardware benchmark, auto-detect | A short test at the first start |
| all low, all high | scalability presets | One choice that sets many |
| swaps to lighter models far away | level of detail (LOD) | Less detail where you can't see it |
| doesn't draw what I can't see | culling, occlusion culling | Skips things behind you or behind walls |
| the small program that colours each pixel | shader | Runs on the graphics card |
| how full the graphics card's memory is | VRAM, texture pool | Too full gives blur and stutter |
| which cards can do the fancy light | hardware ray tracing (RTX) | Needs special cores. Others use the software way |
| sharpness kept by drawing at a lower size | screen percentage, render scale | The biggest speed switch at 4K |

## How the team works

| You might say | Game-dev term | What it means |
|---|---|---|
| the list of things to do | backlog | Issues waiting |
| a big chunk with an end | milestone | A goal you can play and judge |
| how we know it's done | acceptance criteria, definition of done | Checks written before starting |
| it keeps growing | scope creep | Extra work sneaking in |
| cleaning up messy old work | tech debt, refactor | Fixing how it's built without changing what it does |
| last bit of shine | polish pass | After it works and it's fun |
| a separate copy to work on | branch | Changes that don't touch the main version yet |
| asking to add the work in | pull request (PR) | Reviewed, then merged |
| two people changed the same thing | merge conflict | Someone has to pick |
| the program with all my games in it | game launcher | Installs, updates and starts them |
| the version friends get | release build, Shipping | No test tools inside |
| my own test version | Development build, internal channel | With F10 |
| test version and real version | release channels: test, official | Two lines of updates |
| push it out to everyone | release, ship, deploy | Can't be quietly taken back |
| only the changed parts download | patch, delta update | Small downloads |
| what's new | patch notes, changelog | One plain line for each thing |
| go back to the old one | rollback | Offer the last good version again |
| the project's folder online | repository (repo) | Holds the code and every older version |
| a saved step | commit | One change with a note |
| boxes drawn next to each other for the story | storyboard, animatic | A picture for each scene, before building |
| show people how it's going | devlog, dev stream | Progress for an audience |
| look back at how it went | retrospective, postmortem | What to keep and what to change |
| lots of agents at once | swarm, parallel agents | Only for jobs that don't touch |
| the slow part everybody waits for | bottleneck | More hands don't help there |
| works on Windows, Mac and Linux | cross-platform | Each one needs its own build and test |
| friends on a different system can join | crossplay | Same version for everybody |
| Windows games on Linux and Steam Deck | Proton, compatibility layer | Try before making a Linux build |
