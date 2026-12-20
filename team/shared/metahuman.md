# MetaHuman by script

How to get a full-quality person out of MetaHuman Creator without opening a window. Read from Unreal 5.9's own files on December 20, 2026, not all of it run yet: try a step on one person before eight. The scripts to copy from are in the engine, `Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples`. Everything goes through `MetaHumanCharacterEditorSubsystem`. Work in a separate studio project, never in the game.

## The order matters
1. **Copy a preset** (29 in `/MetaHumanCharacter/Optional/Presets`), then `try_add_object_to_edit`. Always end with `remove_object_to_edit`, or the next run can't open it.
2. **Shape:** face, then body with `set_body_constraints` and `commit_body_state`.
3. **Look:** `commit_skin_settings`, `commit_eyes_settings`, `commit_makeup_settings`, `commit_head_model_settings` (teeth, lashes), then hair, brows and beard.
4. **Faces to choose from stop here.** The preview is free, local and quick. It's 1024 pixels, so it's for choosing only.
5. **For the one he picked:** `request_auto_rigging` with joints and blend shapes, so the face can move.
6. **Then** `request_texture_sources`. Ask for 4k on `face_albedo`, `face_normal` and `face_cavity` in `desired_texture_sources_resolutions`. It's 2k if you don't ask. Changing the skin afterwards throws these away.
7. **Then** `build_meta_human`. Without 5 and 6 it refuses.

5 and 6 run on Epic's servers: free, but the PC needs an Epic sign-in. Without one a browser opens and the script hangs, so the owner signs in once, by hand. Use `blocking=True` and `report_progress=False`.

## A different face each time
| What | Range | Good to know |
|---|---|---|
| Starting face | 29 presets | Never one the cast already uses, unless the bones change a lot |
| Mix of 2 or 3 presets | weights adding up to 1 | `get_face_model_coefficients` and `set_...`. Blending by name isn't open to scripts. Averaging is our idea: test it on one face first |
| Bones | about 79 points, in centimetres | `translate_face_landmarks`. Small moves, 0.1 to 0.5 cm. It doesn't mirror, so move left and right yourself, a little unequal. Check how many points there are |
| Skin | `face_texture_index` 0 to 152, tone `u` and `v` 0 to 1, `roughness` 0.85 to 1.15 | This is also age: `texture_attributes.json` says how wrinkled, stubbled and marked each one is. There's no age slider |
| Fine detail | `HighFrequencyDelta` 0 to 1 | 0 takes the person's own fine shape away. Look at 1 first. Scripts can't set it yet in 5.9: pick a preset that has it, or set it by hand and write it down |
| Freckles, eyes, teeth, makeup | 3 freckle masks, 9 iris patterns | Teeth and lashes count too |
| Hair | 38 heads, 18 brows, 32 beards and moustaches, 6 lashes | `try_add_item_from_wardrobe_item`. Colour: melanin, redness, dye |
| Body | height, chest, waist, hip, neck, arms, thigh in cm | Nobody else's numbers |

## Which quality to build
| | Cine | Optimized, High | Medium and Low |
|---|---|---|---|
| Use for | Pictures, scenes, the top version of a main character | People the player stands next to | Crowds |
| Face colour and normal | up to what you downloaded | at most 1024 and 2048 | 1024 and less |
| Hair | all strands | fewer strands, and cards further away | cards, or none on Low |
| Moving face | full | nearly full | half or less |

Main characters: build High and Cine, put both beside an approved person in the game, and measure the speed with everyone on screen. Raising High's limit on the face colour is the first thing to try if the skin looks soft.

**In the game** it arrives as separate face and body meshes with their own materials and hair. The game needs the hair and face plugins on (HairStrands, RigLogic). Our clothes go on top: fit them to the final body, and hide the skin underneath.

**Don't** export the head from the preview and glue on cards. That gives small textures, painted eyes and a frozen face.

## Head shapes MetaHuman can't reach
`example_conform_from_custom_mesh.py` turns our own full figure into a MetaHuman. It needs the mesh, eyes open, and a front portrait rendered with a camera whose exact position you pass on. Google's GNM Head (tool shelf) can make such a head shape. Only worth it when presets and bones can't do it.

## Whose it is
MetaHuman people are free in a game under Unreal's licence. Epic limits using them to train AI, so never do that, and don't send the files to any other service. Read Epic's current terms before selling the game or making the files public.
