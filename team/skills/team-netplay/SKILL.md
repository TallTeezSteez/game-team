---
name: team-netplay
description: Design and test Unreal multiplayer features including cooperative play, PvP, sessions, server decisions, reconnects and persistent rewards. Use before building shared state and again for multiplayer QA.
---

# Multiplayer from the first interaction

Treat as large work. Read the existing game rules and online code. The Lead puts these decisions in the issue. Missing decisions get a recommendation in plain words.

- Players per session, platform, private invite or matchmaking, how to join, what happens when full, host leaves or versions differ. Start with direct local play for a prototype. Test the actual online service separately.
- What players read and press is settled for every game: **Join** and the server's name, **Host a private game**, **Join a friend**, and one invite code. `launcher/TOGETHER.md` in the game-team repo has it, with code for the codes and the door, and `launcher/game/keeper.py` runs a dedicated server.
- For trusted co-op consider a player host. For competitive results prefer a separate server. Record build availability, target region, cost limit and who operates it before choosing hosting. Keep paid services outside the prototype unless approved.
- For each action write one row. Use the server's state for shared outcomes. Keep cross-session rewards in trusted persistent storage.

| Request | Immediate feedback | Server checks and decides | Shared outcome | Recovery |
|---|---|---|---|---|
| Fire | Local flash and kick | Alive, ammo, timing, aim bounds, hit rules | Confirm damage once, update ammo | Reconcile rejected shots |
| Take item | Pending pickup | In reach, still available, bag space | One owner and world removal | Losing player sees the correct state |
| Finish objective | Pending reward | Eligible, unique completion, prior grant | Record completion and grant together | Retry same grant ID, pay once |

Agree on late join, team visibility, prediction, respawn, save ownership, timeout and retries. Never trust client scores or inventory. Keep debug powers server-checked and out of public play.

## Fair play and safety

No separate agent: the tester runs this whenever a batch changes what one player's game may ask the server for, how people join, or what gets saved or shared. Play the cheater with a changed client or a made-up request, not only the normal buttons.

1. **Every request is checked on the server:** alive, in reach, owned, affordable, off cooldown, and the number is a real one. Wrong, old or repeated requests change nothing. Reward and "already paid" go in the same save.
2. **Floods:** too many requests are dropped, without a log line or a save for each.
3. **Movement:** the server works out speed and place. Try a client whose clock runs fast. Required before any PvP.
4. **Joining:** strangers stay out. A game reachable from the internet needs a password or a list of allowed players in the game itself. A hidden address isn't a lock.
5. **Test menu and probes:** a guest can't use them on others, and a public build doesn't contain them.
6. **Private things:** no keys, passwords, home addresses or real names in the build, logs, saves or GitHub.

The player who hosts can always change their own game and saves. Among friends that's fine, so don't spend time on it. Strangers, rankings or trading for real value need a separate server: tell the owner before that is planned. Don't add anti-cheat software unless he asks.

## Test in Unreal

1. Use a disposable test profile and map. Set two players in Play settings. For player-hosted games use a listen server and client. For dedicated play use two clients with a separate server. Confirm which process has authority. Repeat the critical path outside the editor on the intended packaged topology.
2. Start clean. Run from both sides, then act simultaneously. Compare server and player views after settling. Check contested items, damage, scoring, round end and reset as applicable.
3. In Editor Preferences > Level Editor > Play > Multiplayer Options enable [Network Emulation](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-network-emulation-in-unreal-engine). Repeat with delay and packet loss. Record actual settings and which side was affected. Restore the previous settings afterwards.
4. Join late, disconnect during payout, reconnect twice, leave as host. Verify the agreed recovery, exact balances, no duplicate items and no leaked private state. Try a normal client using the test menu. It must have no authority over the match.
5. Before claiming online readiness, test two machines and accounts through the intended service, a failed join, and target player load. Record server frame time and traffic per player. For repeated multi-process runs consider [Gauntlet](https://dev.epicgames.com/documentation/en-us/unreal-engine/gauntlet-automation-framework-in-unreal-engine).

Report commit, build, topology, map, network settings, action, expected and observed server and client results, proof paths and PASS / FAIL / NOT TESTED per case. A local test proves only local behaviour. Missing required evidence blocks sign-off.
