---
name: team-style
description: Pick or change a game's art style, mood and game type, and write the style page every role follows. Use when starting a game, when the owner wonders about styles, or wants a different look.
---

# Style

**First look at "Look across games" in `.team/my-team.md`.** *House style:* start from the page it names, show what carries over and what this game's place and story change, and write `docs/style.md` from that. Skip steps 1 to 3 unless he wants something else. *Its own:* read the style pages of his other games and stay clearly away from them. *Ask me:* ask which of the two.

1. Ask what he wants the player to feel, and for one or two pictures, films or games he likes the look of. He doesn't need the style names; you find them in `.team/art-styles.md` and `.team/game-types.md`.
2. If the game fits, include grounded realism and one distinctive art direction. Offer at most 3 looks, in plain words, with what each costs in work and speed. Recommend one.
3. Show, don't tell: before anything is rebuilt, make the same small scene in the top one or two looks, in a test map. A character, a prop, ground, water and sky are enough. He picks from that.
4. On his pick, write `docs/style.md` in the game, one page:
   - Style, mood and main game type, in one sentence
   - Shapes, surfaces, light and sky, movement, effects and water, screens: one or two lines each, made specific to this game
   - Colours: 5 or 6, with what each is for
   - Reference pictures
   - What must react to the player (from `.team/world-feel.md`)
   - **Always** and **never**: 3 each
   - What makes it ours
5. Link it in the game's AGENTS.md if it isn't there.

**Changing a game that already has a style** touches nearly everything: models, textures, light, animation, effects, screens. Say what can stay, what has to be redone and roughly how much work it is. Do the test scene on a branch. Change the real game only after a clear "go", one area at a time.
