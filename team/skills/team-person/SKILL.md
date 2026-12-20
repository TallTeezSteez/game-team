---
name: team-person
description: Make a new person for the game (hero, shopkeeper, villager, enemy) with their own face, in the look the owner already likes. Use when he asks for a new character, player model, face or body, or says the characters don't look good enough.
---

# A new person in our style

1. **Read before you ask.** `docs/people.md` in the game, then `.team/run.cmd directions.py` with characters, bodies or the person's name. No page yet? Make it first with `.team/people.md`, from what he approved. Don't ask him anything those pages answer.
2. **Tell him in three lines** who this is, what they share with the others, and what's different. Ask only for what's really open, one question at most.
3. **Make a face sheet, not one face.** 8 different people in one picture, with a number on each. Same camera, light and plain clothes. Each one follows the page and differs from the cast and from the other seven, as "Same family, new face" in `.team/people.md` says. Save the settings of all 8 in one file, with the number.
4. **Throw out the weak ones yourself.** Put them beside the approved people. Replace any that look like someone in the cast, like each other, or like a mannequin. He only sees good ones.
5. **He picks by number,** and can mix: "3 with the nose of 5". Write his pick, the ones he passed over and his words on the page in the same turn.
6. **Build the whole person** from the saved settings at the quality for their part, `.team/metahuman.md`: body, skin, eyes, hair, then clothes. New clothes for a known cut use `team-variation`.
7. **Check in the game,** not in the editor, with "Good enough up close" in `.team/people.md`. Beside an approved person, same light. Then walk, run and turn, and the speed check.
8. **Show him** front, side and play camera in one picture. Liked: add the row to the cast and the page in the model book. Turned down: add his words under "Never".

## Tools
MetaHuman for the person, Blender for clothes and gear, Unreal for the final look. In the background by script, MCP only when it has to be live: "Tools" in `.team/original-art.md`. All 8 faces and their picture come from **one** background run with a settings file, so another 8 only needs new numbers. The steps, ranges and quality levels are in `.team/metahuman.md`. No script for it in this game yet? Make it once, from the engine's own examples, and write its name on the people page.

## Went wrong before
Add a line each time something costs a day.
- A head copied out of the **preview** has small textures, simple eyes and a frozen face, however good it looks in the editor. Use the full build.
- A number changed by hand in the editor and not written down can't be made again.
- Full quality needs the owner signed in to Epic on the build PC. Ask once, before the run, not halfway.
