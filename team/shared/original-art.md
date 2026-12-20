# Original models and textures

Start with one representative asset. For realism choose plausible dimensions, construction and surface response. For a distinctive look set a repeatable shape, palette and wear rule. Check against the game's style page.

1. Sketch the silhouette, player-scale reference and a detail tied to this world's history. Check a rough version from the actual play camera before detailing.
2. Keep editable geometry, UV layout and material graphs or layered paint. Make the base colour, roughness, metallic and normal inputs from our own paint, geometry bakes or procedural masks. Record units, tiling size, seed and tool version. Check seams, repeating patterns and surface response under moving light. Log any approved outside inputs separately.
3. Save one row per asset or generated family in `docs/assets.md` with source, texture recipe, export, in-game path and evidence. Keep the editable source reproducible on a second machine.
4. For a self-contained GLB model use the optional local check below. For other formats inspect in the source tool and Unreal. Check import scale, pivot, collision, normals, texture colour space, material count, level of detail and memory against the brief.
5. Show the player view, 2 m and 30 m in the game's own light. Include fast motion and shadow. For an FPS test hand grip, sight alignment, camera clipping, and the distant silhouette another player sees. Test in the packaged build.

## Tools, and the cheapest way to run them

Use every tool that makes the model better, each for what it does best. The owner wants the best quality we can make for the least usage, and no new subscriptions.

| Tool | Use it for |
|---|---|
| MetaHuman in Unreal | People: face, body, skin, eyes, hair, and the skeleton that moves them |
| Blender | Clothes, gear, props, sets, fitting, baking detail into textures, all measuring |
| Unreal | Final materials, the game's own light, cloth, movement, the speed check, every picture he judges |
| Others on the tool shelf (`.team/tools.md`) | When they beat these at one step. Free only, unless he says yes. An idea shape is fine, a finished model isn't |

**1. In the background first.** Write a script and run the program without its window. One run does the whole job and costs almost no usage, and the script is the recipe for next time.
- Blender: `blender --background --factory-startup -t 2 --python-exit-code 1 --python FILE -- SETTINGS`
- Unreal without pictures: `UnrealEditor-Cmd.exe GAME.uproject -run=pythonscript -script=FILE -unattended`
- Unreal with pictures or MetaHuman: `UnrealEditor.exe GAME.uproject -ExecCmds="py FILE" -RenderOffscreen -unattended -nosound`. The script closes the editor itself when it's done, also after an error. Set a time limit on the run.

**2. MCP when it has to be live:** trying a shape or light in an editor that's already open, or finding out why something looks wrong. One call with a whole script in it, not twenty small ones. What worked goes into the script file, so the result can be made again.

**3. Never by clicking through screens** with screenshots. That costs the most and can't be repeated.

**In all of them:** answer with a few numbers, not lists of every object. Numbers first, then one picture with all the views in it. Make 8 versions in one run, not in 8 runs. Switch an MCP server on only in the chat that needs it. One program at a time on the build PC.

## Optional GLB check

The [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) checks export structure. The team pins the Apache-2.0 npm package in its lock file. No model uploads. From the game root, with Node and npm available and installation approved, run `npm ci --prefix .team/art-check --ignore-scripts --no-audit --no-fund` once per lock file change. Keep dependencies local.

Run `node .team/art-check/check.cjs "path/to/model.glb"`. Errors and empty models fail. Resolve or explain warnings. This cannot prove authorship, visual quality or Unreal compatibility. If unavailable, record the gap and inspect the import directly.
