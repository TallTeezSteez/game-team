# World feel: a world that reacts to you

The things people remember: water that parts around your legs, tracks behind you in the sand, a sky you stop to look at. Agents: search for the part you need.

**The rule:** anything the player touches answers with at least two of these: movement, a mark left behind, a sound. The game's `docs/style.md` decides how it looks; this page decides that it happens.

**How to build any of these**
1. Small test map first, away from the main level.
2. Cheap version, in the game, judged in motion at the player's camera.
3. Full version only close to the camera, fading to the cheap one farther away.
4. Measure the cost in milliseconds, on the game's target PC, before it goes into the main level.
5. Methods below are starting points. Check them against the docs for this game's Unreal version.

## Water around a character
**Great looks like:** rings and a V-shaped trail when you walk, slower steps as it gets deeper, splashes that match your speed, foam that lingers, wet clothes after.
**How:** a small flat water simulation (Niagara "shallow water") that follows the player. Simple capsules on feet, legs and hands push it. The result bends the surface and adds foam on top of the big ocean waves. Full 3D fluid only for short, special moments; it's expensive.
**Cheap version:** ripples drawn into a small texture around the player, plus splash particles on each step.
**Also:** one shared answer to "how high is the water here?" for the picture, floating and swimming. Splash sounds by depth. Drips after leaving.
**Test:** walk, run, stop, turn, jump in, stand still in waves, two people close together.

## Ocean
**Great looks like:** big slow swells with small wind ripples on top, light glowing through thin wave tops, foam that breaks, streaks and fades, clear shallows, dark deep water.
**How:** many waves of different length and direction, never one repeating pattern. Colour from depth and light passing through. Foam kept in a texture so it fades over time instead of blinking. Underwater view with haze, sunbeams and moving light on the bottom.
**Test:** from the deck, at eye height in the shallows, from far up, in calm, storm, noon, sunset and night.

## Beach and wet sand
**Great looks like:** waves slide up and back, leaving dark shiny sand that dries slowly, with foam lines left behind.
**How:** a wetness texture: the wave paints it, time fades it. Wet sand is darker and smoother.

## Footprints and tracks
**Great looks like:** clear prints with a small raised edge, the right shape for a foot, deeper when running, filled in by waves, wind and rain.
**How:** each step stamps a texture around the player. The ground material uses it to change light, colour and, near the camera, real depth (Nanite displacement). Deep changes to the ground can cause shadow glitches, so test them in low sun.
**Cheap version:** foot-shaped decals with a limit and a fade. Often enough on hard sand.
**Also:** dry sand slumps, wet sand holds sharp, mud pulls, snow crunches. Each has its own sound and puff. Enemies and animals leave tracks too, and tracking can be a game mechanic.
**Test:** low sun from the side, slopes, the edge of the water, walking in circles.

## Sky, clouds and sunsets
**Great looks like:** a sky that tells you the time and what weather is coming. Sunsets that differ from day to day.
**How:** Sky Atmosphere for true sky colour, Volumetric Clouds, height fog, one sun that drives it all. The warm colour comes from low sun through haze, so change the haze and cloud cover by day instead of painting everything orange. Light clouds from below at dusk. Keep shadows cool so the warm light stands out.
**Plan it:** 4 or 5 "hero skies" matched to pictures, with the weather blending between them. Moon, stars and readable nights.
**Watch out:** clouds cost a lot. Auto exposure can wash out a sunset, so limit it.
**Test:** speed up a whole day and watch it. No pops, no black nights, no grey noon.

## Wind, weather and plants
**Great looks like:** one wind moves everything: grass, trees, sails, smoke, rain, waves and hair. You see a storm coming before it hits.
**How:** one shared wind and storm value that every material and effect reads. Plants bend away from the player using the same kind of texture as footprints.
**Rain:** surfaces darken, puddles fill, water runs off edges. It dries afterwards.

## Fire, smoke and light
**Great looks like:** flames that lean with the wind, sparks, smoke that catches the light, warm flicker on faces.
**How:** layered particles, with a small gas simulation only for hero fires. One light per fire, shadows only up close.

## Cloth, rope and sails
**Great looks like:** sails that fill and snap, coats that swing, ropes that sag and tighten.
**How:** cloth simulation for the player's outfit and nearby sails; simple moving materials farther away.

## Hits and breaking things
**Great looks like:** the thing breaks where it was hit, in pieces that suit the material, and stays broken.
**How:** pre-cut pieces (Chaos destruction) that swap in on impact, with dust, splinters, sound, camera shake and a tiny pause. Clean up small pieces after a while.

## Living world
**Great looks like:** birds take off when you run, crabs hide, fish scatter, insects at dusk, sound changes by place and hour.
**How:** simple flocks with a few rules. A handful near the player beats hundreds far away.

## Changing these by style
- **Realistic:** simulation close up, small true detail, quiet effects.
- **Stylized or painted:** same triggers, designed shapes: clear rings, chunky foam, bold prints.
- **Cel or comic:** flat foam lines, drawn splashes, two-tone prints.
- **Low-poly or voxel:** facets or blocks that bob, small solid pieces for splash and dust.
- **Retro:** sprites and scrolling textures, few colours.
