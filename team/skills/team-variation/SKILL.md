---
name: team-variation
description: Make a variation of a model the owner already approved, or a new model that has to match its quality, without losing detail. Use when he wants another colour, outfit, shape or version of something, or says "like this one" or "same quality". A different person with their own face is `team-person`.
---

# A variation as good as the original

1. **Read what he wants now:** `.team/run.cmd directions.py <part>`. Then open the original's page in `docs/models/` and look at its pictures. No page yet? Make it first with `.team/model-book.md`, from the approved files.
2. **Check the original:** `.team/run.cmd model_book.py`. FIX for this model stops the job: the approved file was changed or lost. LOOK because files aren't here? Get the ones this job needs from where the line says. A clothes job doesn't need the body, for example. The page's own `model` file always has to be here. LOOK because they're only on this PC is fine to go on with.
3. **Say what changes.** Two short lists for the owner: what stays, what changes. Skip anything under "Turned down". He said exactly what he wants? Then don't ask again.
4. **Start from the approved recipe,** in a new named folder. Import the original's script and give it new settings; don't copy the whole script and drift. Add a setting where it has none. Never save over an approved file.
5. **Make it, then look at it.** One sample first, then the rest. Keep the same construction: thickness, layers, seams, edges that catch light, wear.
6. **Compare the numbers:** `.team/run.cmd model_book.py --compare docs/models/<name> <file>`. FAIL means fix it, or say why fewer is right, like a simpler shape. The numbers catch lost detail. They don't prove it looks good.
7. **Put both side by side:** `.team/run.cmd model_book.py --sheet <picture> docs/models/<name> <file>`. Same camera, same light. Find the three places where the original still looks better and fix them. Then do the same in Unreal, up close and from 30 metres.
8. **Show the owner** the side-by-side picture, with 3 choices at most.
9. **Write down his answer in the same turn.** Liked: add the variation to the page, and `directions.py --set` if it's the one to use now. Turned down: put it under "Turned down", in his words.

Blender or Unreal in use on this PC? Ask whoever has it for a turn.
