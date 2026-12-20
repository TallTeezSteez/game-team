# The model book

One page per model the owner approved, in `docs/models/<name>/`. It holds what made that model good, so the next one can be as good, and a variation starts from the real thing instead of from scratch.

## The page
Make it the day he approves, from the files he approved. `README.md` is for people, `model.json` is for the checker.

```markdown
# <Name>

Approved by the owner on <date>: "<his words>" (<link>)

![Front](front.jpg)

## Why it works
What he liked, in his words. Then the 3 to 5 things in the model that do it, like "layers with real thickness" or "wool, leather and metal each shine differently".

## Turned down
What he didn't want, and the version that had it. Don't try these again.

## Recipe
The scripts in order with the exact commands, the settings that matter, the tool versions, and the steps done by hand.

## Keep and change
- **Keep:** what makes it this model
- **Free to change:** colours, trims, shapes, and how far

## Variations
| Variation | What changed | The owner said |
|---|---|---|
```

`model.json`, with the parts from `model_book.py --measure FILE`:

```json
{"name": "Storm hat", "approved": "2026-01-31", "kept": "which PC or folder holds the files, and the second copy",
 "model": "ArtSource/Hats/Storm/v1/hat.blend",
 "files": {"ArtSource/Hats/Storm/v1/hat.blend": "<sha256>"},
 "parts": {"Hat": {"triangles": 0, "detail": 0, "materials": 0, "texture": 0, "uv": true, "size_cm": [0, 0, 0]}}}
```

- **Model:** the file that opens with its colours. Make one `--sheet` and look: an `.fbx`, or a `.blend` saved for export, can come back plain white.
- **Files:** everything needed to open and change the model: the editable file, its exports, textures and measurements. Keep them in a versioned folder under `ArtSource`, with Git LFS. Files that can't go in Git are listed too, with where they and their second copy are.
- **`.team/run.cmd model_book.py`** checks every page: are the files there, and unchanged? FIX means an approved file changed or is gone. Restore it; never approve by overwriting. LOOK means nothing is broken but you should know: a file is only on one PC, kept elsewhere, or not downloaded yet (`git lfs pull`). `--compare` and `--sheet` stop when the approved file itself isn't here unchanged.
- The row in `.team/run.cmd directions.py` names the version to use now. The book can hold older approved models too.

## Making a variation
Use the `team-variation` skill.
