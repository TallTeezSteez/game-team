# MetaHuman by script

How to get a full-quality person out of MetaHuman Creator without opening a window. Written from Unreal 5.9's own files, then checked against a real run on December 20, 2026: 16 faces to choose from, and one person built in full. What nobody has tried yet is marked **untried**. Try a step on one person before eight. The scripts to copy from are in the engine, `Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples`. Everything goes through `MetaHumanCharacterEditorSubsystem`. Work in a separate studio project, never in the game.

## The order matters
1. **Copy a preset** (29 in `/MetaHumanCharacter/Optional/Presets`), then `try_add_object_to_edit`. Always end with `remove_object_to_edit`, also after an error, so the next run can open it.
2. **Shape:** face, then body with `set_body_constraints` and `commit_body_state`.
3. **Look:** `commit_skin_settings`, `commit_eyes_settings`, `commit_makeup_settings`, `commit_head_model_settings` (teeth, lashes), then hair, brows and beard.
4. **Faces to choose from stop here.** The preview is free, local and quick: about 40 seconds a face. It's 1024 pixels, so it's for choosing only. Read "Hair goes missing" below first.
5. **For the one he picked:** `request_auto_rigging` with joints and blend shapes, so the face can move. Check `has_face_dna_blendshapes`, then save.
6. **Then** `request_texture_sources`. Ask for 4k on `face_albedo`, `face_normal` and `face_cavity` in `desired_texture_sources_resolutions`. It's 2k if you don't ask. Changing the skin afterwards throws these away. Save again: a build that stops later can start from here, without going online.
7. **Then** ask `can_build_meta_human`, and run `build_meta_human`. Use a new output folder each time.

5 and 6 run on Epic's servers: free, but the PC needs an Epic sign-in. Epic remembers it, so later runs just work. The first time, ask the owner to sign in by hand before you start (**untried:** without a sign-in a browser should open and the script waits). Use `blocking=True` and `report_progress=False`.

**Time for one person:** rig 2 minutes, 4k skin half a minute, High 2.5 to 4.5, Cine 3.5. About 1.4 GB on disk.

## What went wrong, and what fixed it
- **Hair goes missing or bends** when one editor makes several faces. Make all the shapes in one run, then open a fresh editor for each picture. Leave the outfit empty and hide the shoulders behind a plain collar: the default outfit can break the hair.
- **Unreal crashes while loading hair** (`ShaderParameterStruct.cpp`). Four crashes, none after these were added together, so keep them all: start with `-norhithread`, run `Editor.AsyncAssetCompilationFinishAll` before and after `assemble_for_preview` and before placing the person, turn hair movement off, and don't switch off `asyncGroomBindingCompilation`.
- **`Face_ControlBoard_CtrlRig : Cannot break link`** at the end of a build. The person is already built by then, but the error stops your script before it saves. Catch it, save, and write it down. The cause isn't fixed, so check that the face really moves before anyone animates it.

## A different face each time
| What | Range | Good to know |
|---|---|---|
| Starting face | 29 presets | Never one the cast already uses, unless the bones change a lot |
| Mix of 2 or 3 presets | weights adding up to 1 | `get_face_model_coefficients` and `set_...`, then `commit_face_state`. Blending by name isn't open to scripts, but averaging these numbers works |
| Bones | 79 to 101 points, in centimetres | `translate_face_landmarks`. Small moves, 0.1 to 0.5 cm. The same number is a different spot on another face, so find each point by its position, after mixing. It doesn't mirror, so move left and right yourself, a little unequal |
| Skin | `face_texture_index` 0 to 152, tone `u` and `v` 0 to 1, `roughness` 0.85 to 1.15 | This is also age: `texture_attributes.json` says how wrinkled, stubbled and marked each one is. There's no age slider |
| Fine detail | `HighFrequencyDelta` 0 to 1 | **Untried.** 0 takes the person's own fine shape away. Look at 1 first. Scripts can't set it yet in 5.9: pick a preset that has it, or set it by hand and write it down |
| Freckles, eyes, teeth, makeup | 3 freckle masks, 9 iris patterns | Eyes work. Freckles, teeth and makeup are **untried** by script |
| Hair | 38 heads, 18 brows, 32 beards and moustaches, 6 lashes | `try_add_item_from_wardrobe_item`. Colour: melanin, redness, dye |
| Body | height, chest, waist, hip, neck, arms, thigh in cm | Nobody else's numbers |

## Which quality to build
| | Cine | Optimized, High | Medium and Low |
|---|---|---|---|
| Use for | Pictures, scenes, the top version of a main character | People the player stands next to | Crowds |
| Face colour and normal, from a 4k download | 2048 and 8192 | 2048 and 4096 | not measured |
| Hair | all strands | fewer strands, and cards further away | cards, or none on Low |
| Moving face | full | nearly full | half or less |

Main characters: build High and Cine, put both beside an approved person in the game, and measure the speed with everyone on screen (**untried**). The face colour is 2048 in both, so Cine won't make soft skin sharper. Its extra is in the bumps and the hair.

**In the game** it arrives as separate face and body meshes with their own materials and hair. The game needs the hair and face plugins on (HairStrands, RigLogic). Our clothes go on top: fit them to the final body, and hide the skin underneath.

**Don't** export the head from the preview and glue on cards. That gives small textures, painted eyes and a frozen face.

## Head shapes MetaHuman can't reach
`example_conform_from_custom_mesh.py` turns our own full figure into a MetaHuman. It needs the mesh, eyes open, and a front portrait rendered with a camera whose exact position you pass on. Google's GNM Head (tool shelf) can make such a head shape. Only worth it when presets and bones can't do it.

## Whose it is
MetaHuman people are free in a game under Unreal's licence. Epic limits using them to train AI, so never do that, and don't send the files to any other service. Read Epic's current terms before selling the game or making the files public.
