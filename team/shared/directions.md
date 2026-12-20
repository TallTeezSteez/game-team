# The owner's directions

One pinned GitHub issue says what the owner wants now for each part of the game, and what it replaced. His newest direction wins over older docs, models, pictures, pull requests and anything a chat remembers.

## Before you change how something looks, sounds or plays
Run `.team/run.cmd directions.py WORD`, with a word for the part, like `spells`. Build what's under "wants now". Never bring back anything under "don't use", even when its files are still there: approved and earlier work is kept on purpose.

- **No row for it?** Use the game's design and style pages.
- **The card, a doc or an old model says something else?** The row wins. Still unclear: ask the owner one short question.

## When the owner gives a direction
Do this in the same turn, before building. Keep his words.

| When | Run |
|---|---|
| He changes something | `.team/run.cmd directions.py --set PART --by NAME --want "..." --not "..." --where "#12"` |
| It's the first time for this part | `.team/run.cmd directions.py --add PART --by NAME --want "..."` |

- `--not` names what it replaces. The new texts take the place of the old ones, so repeat everything that still holds, word for word, as its own sentence. The script stops and lists what would disappear. Only add `--drop` when every line in that list is really over.
- A question, an idea or "maybe" isn't a direction. Ask, or put it under Next on the board.
- Your own guess never goes here. Neither does a setting he hasn't seen.
- Helpers don't change this page. They tell the Lead.
- An approved model also gets a page in the model book (`.team/model-book.md`). The row names the current version and its page, like `docs/models/hat`.

## The first one
`--new` makes and pins the page. Fill it from his own messages and approvals, newest first, then show him the list so he can correct it.

```markdown
**What the owner wants now, for every part of the game.** The newest direction wins over older docs, models and pictures. How to use this page is in `.team/directions.md`.

Last updated: not yet

## What the owner wants now

| Part | What the owner wants now | Don't use any more | Said |
|---|---|---|---|
```
