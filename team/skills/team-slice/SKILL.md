---
name: team-slice
description: Plan one playable section that proves a game's core loop, progression and story before scaling up. Use for a first playable, vertical slice or a feature spanning several roles.
---

# One playable section

Read the game's goal, design, current queue and relevant rows in `.team/game-types.md`. Reuse settled decisions. Show the owner a short brief and one recommended way to test it. Keep future work in Later until approved.

1. **Name the bet.** What will the player risk, what can they win, and what observed behaviour would prove us wrong? Choose a target session length, camera, audience, hardware and frame budget. For online play use `team-netplay` before movement, loot or saves.
2. **Make a second run matter.** Trace one choice through success, failure and retry. State what resets, what persists, and one visible story consequence that changes the next decision. Record the starting numbers and how to tune them. For competition give the newcomer a viable counter.
3. **Choose only relevant tests.** Put the smallest version in plain shapes first. Get the owner's play verdict before multiplying content.

| Focus | First test | What to record |
|---|---|---|
| First-person combat | One encounter with cover and two routes. Fire near a wall, interrupt reload, swap shoulders if supported. | Aim vs impact, ammo after interruption, input response, readability of hit and death from both views |
| Open world | Ride the fastest route out of one dense area and back, then approach from the opposite side. | Worst hitch, memory after repeat visits, late collision, saved changes, landmark visibility at night |
| Survival | Spend the last supply to press on or retreat. Try each and recover from an empty inventory. | Time to first choice, dead ends, cost and time to recover |
| Competition | Swap sides, spawns and starter gear, repeat the same objective. | Time to contact, exposed spawns, lead reversals and why each loss happened |
| Story and rewards | Resolve the dilemma both ways, die during payout, reload and replay. | Changed world or dialogue, exact reward count, next goal, reason to return |

4. **Queue owners in order.** Lead records each output, next owner, blocking dependency and acceptance test in the issue. Use `.team/handoff.md` for one card at a time. Designer owns rules and tuning, writer owns the consequence, programmer owns a playable interaction, world builder owns the test route. Assign only work the slice needs. One owner per Unreal file.
5. **Prove the finish.** Once the rough loop works, finish one representative corner with original art, sound, animation and HUD. Build-and-speed packages and measures the same route. Tester tries to break it, reviewer judges large work. Compare against the brief. Give the owner exact play steps and one question about feel. Record his verdict and choose expand, revise or stop.

Example of a linked choice for a survival shooter. One portable battery can power the lift out or a rescue beacon. The lift banks supplies immediately. The beacon exposes the player's position but brings a mechanic who opens a new route next run. Test whether anyone takes the risk, including after losing gear. Keep this example out of unrelated games.
