# Pipelines

The usual steps for each kind of job. Search for the one you need. Skip a step that doesn't apply. **S** = script, no model needed.

| Kind of job | Steps | Proof that counts |
|---|---|---|
| **Playable section** | `team-slice` > rough loop > play verdict > one finished area | Success, loss, retry, next-run consequence, packaged speed |
| **Shared play** | `team-netplay` > agree authority > two players > poor connection > packaged test | Both views, server outcome, reconnect, no double rewards, made-up requests refused |
| **Save or progression** | Snapshot disposable saves > migrate old and new > interrupt > reload | Previous version loads, rollback works, no duplicate grant |
| **New mechanic** | One-page design > grey-box in a test map > the owner plays it > code it properly > its main settings go in the test menu > art, animation, effects and sound > speed (S) | Works in Play, one odd case, speed table |
| **Pause and test menu** | Follow `.team/dev-menu.md`: small first version > add to it with each new system | Every control works and resets, in a packaged build |
| **New model** | Follow `.team/original-art.md` > rough shape > the owner or Lead okays the shape > Blender script (S) > material > import (S) > look at 2 m and 30 m in the game | Size, collision, 1 picture next to the reference |
| **Rocks, plants, sets** | One script that makes many (S) > 5 to 8 versions > placement script (S) > speed (S) | No repeats seen, speed table |
| **Place or scene** | Big shapes > light > medium shapes > ground and plants > small props | Same camera before and after, speed table |
| **Water, weather, sky** | Test map > cheap version > full version near the camera > main level | Calm, storm, noon, sunset, night; speed table |
| **New person** | `team-person` > sheet of 8 faces (S) > he picks a number > full MetaHuman build (S) > outfit in Blender (S) > fit > movement > cloth | Good enough up close (`.team/people.md`); walk, run, slope, turn; 1 picture beside an approved person; speed table |
| **Animation** | Timing in rough > Lead okays it > polish > hook up events | Seen in Play at normal speed |
| **Animation from his own video** | `.team/mocap.md`: shot list > check the video > solve (S) > retarget > clean up feet and hands | Seen in Play at normal speed, beside the old one |
| **Effect or sound** | List the events > simplest version > layers > mix or limits | Triggers every time; the owner listens or looks |
| **Someone new plays it** | `.team/playtest.md`: one question > fresh save > 20 quiet minutes > five questions > top three | The page in `docs/playtests/`, and the same question again after the fixes |
| **Menu or HUD** | List what must be shown > sketch > okay > build | 1440p and 1080p, long text, empty list |
| **Bug** | Make it happen > find the cause > fix > make-it-happen steps no longer work | Those steps, before and after |
| **Too slow** | Measure (S) > find the one biggest cost > fix it > measure again (S) | Before and after table |
| **Story or text** | Local draft > writer edits > fits the lore | Names and facts match the lore notes |
| **Play-test build** | Merge into `play` > package (S) > starts cleanly (S) > `share_build.py` (S) > short "what to try" list. See `.team/builds.md` | Build name and commit |

## Cheap gates first
Cheapest first, so a model never reviews something a script would have caught. Stop at the first failure. 1 to 3 are for every job, before he plays it. 4 and 5 run once per batch (`.team/builds.md`), before it goes into the main version.
1. `.team/run.cmd precheck.py --base <card commit> --allow <job paths>` or verified card (S)
2. Compiles and opens with no new errors (S)
3. The one thing that changed works. He can play it now
4. All "Done when" checks, and the speed test if something in the batch can affect speed (S)
5. Only small jobs in it: the Lead. Otherwise one tester for the whole batch, then one reviewer if it holds large jobs, and only for those

Looks, sound and fun are the owner's call, at any point.

## Before a game goes public
Keep this list in the game and add to it as you go, not at the end:
- Three people who had never seen it played it (`.team/playtest.md`)
- Every outside asset's credit and licence, and every "replace before selling" item
- AI-use disclosure the store asks for
- Settings: graphics, sound, keys, text size
- Saves survive an update
- Runs on a PC that has never seen the project
- Fair play and safety list in `team-netplay` passed, on a release build without the test menu
- Game name checked against other games
