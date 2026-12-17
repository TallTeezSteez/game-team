# Original models and textures

Start with one representative asset. For realism choose plausible dimensions, construction and surface response. For a distinctive look set a repeatable shape, palette and wear rule. Check against the game's style page.

1. Sketch the silhouette, player-scale reference and a detail tied to this world's history. Check a rough version from the actual play camera before detailing.
2. Keep editable geometry, UV layout and material graphs or layered paint. Make the base colour, roughness, metallic and normal inputs from our own paint, geometry bakes or procedural masks. Record units, tiling size, seed and tool version. Check seams, repeating patterns and surface response under moving light. Log any approved outside inputs separately.
3. Save one row per asset or generated family in `docs/assets.md` with source, texture recipe, export, in-game path and evidence. Keep the editable source reproducible on a second machine.
4. For a self-contained GLB model use the optional local check below. For other formats inspect in the source tool and Unreal. Check import scale, pivot, collision, normals, texture colour space, material count, level of detail and memory against the brief.
5. Show the player view, 2 m and 30 m in the game's own light. Include fast motion and shadow. For an FPS test hand grip, sight alignment, camera clipping, and the distant silhouette another player sees. Test in the packaged build.

## Optional GLB check

The [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) checks export structure. The team pins the Apache-2.0 npm package in its lock file. No model uploads. From the game root, with Node and npm available and installation approved, run `npm ci --prefix .team/art-check --ignore-scripts --no-audit --no-fund` once per lock file change. Keep dependencies local.

Run `node .team/art-check/check.cjs "path/to/model.glb"`. Errors and empty models fail. Resolve or explain warnings. This cannot prove authorship, visual quality or Unreal compatibility. If unavailable, record the gap and inspect the import directly.
