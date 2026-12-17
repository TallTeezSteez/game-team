# Studio audit · 1.4 to 1.5

Reviewed the shared team at `c9600b7`, including the installer, generated Claude and Codex files, 12 specialist roles, skills, starter, T3 actions, local helpers and tests. This repository supplies the production process. Each game supplies its Unreal project and its own standards.

## What to keep

One Lead talks with the owner. A short brief precedes production. The designer, writer, programmer and artists already have distinct jobs. Both AI providers use the same role sources. Keep these roles and assign decision owners per feature. A permanent second management layer would repeat context on every job.

## Findings and changes

| Priority | Finding in 1.4 | Response in 1.5 |
|---|---|---|
| High | Windows could report success after Python failed. | The launcher returns the script's status and can run the whole test suite. |
| High | A stale approval only raised a warning. A large job could pass with two names for three responsibilities. | Require current commit, distinct labels, and a complete final CHECK line. Read all pages and filter by GitHub association. |
| High | Broken project instructions could stop an install after writes. Redirected paths and a failed Git check could put unrelated work at risk. | Plan starter and team changes together, check paths before writing and stop clean-up when Git cannot verify tracking. |
| High | Moving a file could conceal its old location. A big file could pass after adding a storage rule without migrating the data. | Check both paths and the committed file size. |
| High | Shared play lacked repeatable tests for contested actions, poor connections and reconnects. | [Multiplayer workflow](team/skills/team-netplay/SKILL.md) assigns authority and compares server and client results. |
| Medium | A handoff could lose evidence or the next owner between threads. | [Job cards](team/shared/handoff.md) check the branch, base, scope and reported evidence before review. |
| Medium | The team covered genres separately. It lacked a joined test of story, progression, failure and replay. | [Playable section](team/skills/team-slice/SKILL.md) ties two runs together and asks what would disprove the idea. |
| Medium | Original artwork lacked a consistent record of source files and texture recipes. | [Art workflow](team/shared/original-art.md) tracks sources, checks exports and requires a player-camera review. |
| Medium | Reset-driven work encouraged spending. The usage tool could treat a changed log as a new measurement. | Remove spend targets, stream logs, prefer observation times, and mark expired readings unknown. |

## What still needs people or a real game

- The PR check reads declarations. It cannot authenticate the person behind a shared account, prove the reviewers were independent, or enforce a GitHub merge rule. Inspect the linked results. A card checks for evidence text, not its truth.
- The installer checks paths and plans changes before writing. A disk failure can still interrupt an update. Preview on a branch, inspect the diff and keep game customizations. Existing starter pages and settings stay game-owned.
- The optional Khronos check covers GLB structure. Other export formats, source ownership, visual quality, player feel, accessibility, audio and licensing still need review.
- The setup script checks local programs. It cannot guarantee a provider accepts a model, a remote handoff works or another PC can run a build. Local usage readings may be stale. There is no reliable combined token total across providers.
- No multiplayer runtime, backend or hosted service is bundled. Actual performance, save migration, packaged play and network behaviour must be tested in the target game.

## Verification

The original Windows run passed 35 tests and skipped one. Version 1.5 passed all 50, including a Windows junction fallback. All eight skill files passed the skill format check. A disposable game installed cleanly, repeated installation produced an empty preview, and a practice card accepted a completed report and blocked an untested check. The optional validator passed a Blender export and rejected a truncated copy. An existing game's upgrade was previewed only.

## First production trial

Use the next approved feature to test the team. Pick one encounter, two routes and a choice that changes the next visit. If online, prove one shared interaction with two players before expanding. Finish one small area to the target quality and measure the same route in a packaged build. Record time to first playable, send-backs, missing evidence and the player's verdict alongside actual usage when available. Use those results to improve routing.
