# Save Point

One page over all your games, apps and websites. It looks like a game's load screen: each project is a save slot with its picture, last save and open questions, and the newest game is ready to continue. It reads GitHub by itself every two minutes and can never change anything there.

- **Waiting on you:** every open question from every board, with answers to tap. An answer is only saved here. One button copies the answers and opens that Lead's chat, and you paste them there. Until you copied them, the page says "not sent yet" and keeps counting the question. It leaves the page once the Lead takes it off the board.
- **A game's page goes in the order you need it:** what needs you, what's being built (where each job stands, what's next, and whether that's you), what's ready to try and what to look at, and what's finished.
- **While you were away:** after 45 minutes without you, Home says what each project finished, started and built since, and new things to try carry a mark. Only this browser remembers it, and it's off on stream.
- **Games in progress come first.** Questions for what's on hold are folded and don't count as waiting. After you copied one game's answers, a button leads to the next game with a question. **Check now** at the bottom reads GitHub at once, and so does coming back to the window.
- **Read question & context** shows the original request, the project's current goal and related issues. GitHub opens the issue or board. T3 Code opens a linked chat or the Lead. Without one, use **Copy question** to ask for an explanation in a chat you choose.
- **Every game, app and website gets the same full page:** milestones or versions, what's new, what it does, pictures, and the workbench: being built, to check, on the list, and everything done so far. With a team board it comes from there, without one from the README, changelog, releases, issues and pull requests on GitHub.
- **It fills itself:** pictures come from the project (README, `docs/showcase`, screenshots), then from its website. New GitHub projects can show up by themselves. "Edit this page" lets you pick, add or hide pictures, and a page with gaps has a message for its own AI that fills them.
- **Automatic updates** follow new or closed team boards. With automatic discovery on, a game board, game team manifest, game topic or game language can put a project in Games. Your own choice under Edit this page wins. A previously read repo missing twice from both GitHub and the full list drops out of view. If access returns, so do its settings.
- **Presenting view:** your storyboard, scene list or any other page from your notes, one slide at a time or as a whole. It's off on stream.
- **Finished in the last 7 days**, and **days built**, by project or by person.
- **Go on stream:** the same page, safe to show. Hidden projects, lines and words never reach that browser, and neither do your notes, links and typed answers.
- **Game Factory** opens on Home for all games or from a game's cover for just that game. One studio shows up to ten desks. Choose any job in Assignments to bring it into view. Pick a desk to read its update or filter by Active jobs, To check or On hold.
- **Active jobs** counts assignments in **Doing now**. **Active subagents** counts running T3 helpers for the game. Seven helpers can share one assignment and one desk. Home adds the counts from games reporting in the current view.
- **Tour jobs** visits a desk every ten seconds. If more than ten jobs are waiting, the last desk features a different one each round. Picking a job stops the tour. **Pause animation** stops the pixel art. Both start paused if you prefer reduced motion. The desks illustrate board jobs. They don't measure activity. On stream, the studio shows only visible jobs and leaves out thread names, work notes and chat links.
- **Cheat sheet:** game words with moving examples, GitHub in plain language, and what to say to the team.

## On your PC, like any other program
Needs [Node](https://nodejs.org) 22.13 or newer, nothing else. Works on Windows, Mac and Linux.

1. Windows: double-click `Install Save Point`. Mac and Linux: `node savepoint/desktop.mjs --install`. It's on your desktop or among your programs now, opens in a window of your main browser, and starts with the computer without a window.
2. Open Settings there and connect a GitHub key. The page lists the clicks. The key can only read, and stays in `savepoint/data`.
3. Add your projects, or switch on "New GitHub projects".

Rather start it by hand? `node savepoint/server.mjs --local`, then open http://127.0.0.1:48172. `node savepoint/desktop.mjs --remove` takes the icons away again. Only want the cheat sheet? Open `savepoint/cheat-sheet.html`. It works without anything else.

## On your phone and every other PC
Then it runs once, on a computer that is always on, like a home server. Copy this folder there. Two ways to reach it, both free for a few people:

**A normal web address with a sign-in (Cloudflare).** Nothing to install on the phone or the other PCs. You need a domain that Cloudflare looks after.
1. In Cloudflare, open Zero Trust. Make a tunnel on the server that leads `save.your-domain.com` to `http://127.0.0.1:48172`. Before that address goes live, make an Access application for it that lets in only your e-mail address.
2. Make `data/settings.json`: `{"owner": "you@example.com", "url": "https://save.your-domain.com", "access": {"team": "your-team", "aud": "the application's AUD tag"}, "viewers": []}`. `team` is the part before `.cloudflareaccess.com`.
3. `SP_UID=$(id -u) SP_GID=$(id -g) docker compose up -d` starts it and brings it back after a restart.
4. Open the address on the phone, sign in, and pick "Add to Home screen". On a PC, press "Get the app".

Save Point checks Cloudflare's signature on every request itself, so a mistake in the tunnel alone doesn't open it.

**A private network ([Tailscale](https://tailscale.com/docs/features/tailscale-serve)).** Every device needs its app, switched on. No domain needed.
1. Make `data/settings.json`: `{"owner": "your Tailscale login", "url": "https://your-server.your-net.ts.net:8443", "viewers": []}` and start it as in step 3 above.
2. `sudo tailscale serve --bg --https=8443 http://127.0.0.1:48172` gives it a private address. Check first that nothing else uses 8443. Never use Funnel: that puts it on the public internet.

**Somebody you build with:** write their names under **Edit this page**, and the game is marked as built together. To let them look too, put their sign-in in `viewers` (and in the Access application) and restart. They see the stream page with days built by person, and can't change anything.

## Pictures and sounds from GitHub

For each game, Save Point looks at the 30 branches that were pushed last. It takes model pictures (`ArtSource/.../look` or `pictures`), reference art (`docs/reference`, `ArtSource/ConceptArt`), screenshot folders, and sounds in a folder called Sound, Audio, Music, Voices or SFX. Git LFS files work too. Nothing to set up: the read-only key is enough. Each file comes down once, at most 300 MB a day and 2 GB a month, the newest game first, and stays in the private gallery. Names with "private" or "spoiler" are left out.

**Sounds** in the sidebar has all of them: search ("walking", "doors"), compare takes at the same loudness, pick one take, or ask for a different one. Copy the requests for the Lead like answers. `bell_b.mp3` counts as another take of `bell.mp3`, and a `sounds.json` beside them (`[{"name":"bell","says":"what was asked for","loop":true}]`) adds the description. Sounds never go on stream.

Screenshots that stay on a build PC, because the game's repo ignores them, still need the collector below.

## Game galleries

Open a game and choose **Add files**. Add PNG, JPEG, WebP or PDF files up to 32 MB each. Choose **Title art** for a logo in the sidebar. Without one, the game uses its icon or initials. Use **View all** to see the whole gallery, then open a picture and use the arrow keys.

Gallery imports are private. To share a picture, use **Approve for stream** and switch the project on in Settings. Viewers get the approved picture without its file name. Check the picture itself first. PDFs stay private. A changed image is a new entry that needs its own approval. Identical files appear once. The existing project cover and website pictures still use **Edit this page**.

For ongoing collection, choose a private folder outside the game that both computers can reach. On the computer making the pictures, run this at sign-in with a separate destination per game.

```
node savepoint/collect.mjs "/path/to/game" "/private/share/my-game" --watch
```

On the computer running Save Point, put the matching full GitHub name in lowercase and the folder as seen from that computer in `data/library.json`.

```json
{"owner/my-game":"/private/share/my-game"}
```

The collector checks every 12 seconds for root PDFs and title art, references in `Reference`, `References`, `docs/reference`, `ArtSource/ConceptArt` and `SourceArt`, and pictures in `Screenshots`, `Saved/Screenshots`, `Game/Saved/Screenshots`, `docs/showcase`, `LocalEvidence`, `Production/Evidence`, every `Saved/Runs/…-look` and every `look` or `pictures` folder inside `ArtSource`. New pictures in the game's other work copies (Git worktrees) come along. It skips hidden, private and spoiler-marked paths. Save Point checks the share every 15 seconds. Open pages refresh every 10 seconds. Imports are copies. Removing a source file leaves its gallery history in the private folder and in `data/library`.

### Live model previews

With Blender 5.3 on the build PC, add `--blender "/full/path/to/blender"` after `--watch`. Every five minutes the collector can turn one FBX export from `LocalEvidence` or `SourceArt` into a studio view of its shape. It looks back one hour, up to 160 MB per file, and gives unseen models a turn before revisiting the least recently shown. It never starts the game. When exports stop, the gallery catches up and waits.

The gallery and stream show one current preview per model. Earlier renders stay in private storage. Save Point uses the model's path within the game to tell same-named exports apart. Older previews only have their `Model preview -` title to go by. Hiding a preview keeps earlier versions off stream too.

To share these previews automatically, use only a game whose unmarked models are safe to show. Give the collector a separate private key file per game, outside the game and share. It creates the key on first use.

```
node savepoint/collect.mjs "/path/to/game" "/private/share/my-game" --watch --blender "/full/path/to/blender" "/local/my-game.pem"
```

Copy only the **public model key** it prints into the game's entry in `data/library.json` on the viewing PC.

```json
{"owner/my-game":{"folder":"/private/share/my-game","modelKey":"public model key here"}}
```

Turn the game on in Settings. Only previews signed by that collector get automatic approval. **Undo** hides one, even after a restart. Restore the plain folder setting to stop automatic sharing. Existing manual approvals still apply.

### Live subagent count

For a game with signed previews, run this alongside the collector on the build PC. Use the exact project folder opened in T3 and the same gallery folder and private key.

```
node savepoint/agents.mjs "/path/to/game" "/private/share/my-game" "/local/my-game.pem"
```

Every ten seconds it reads local T3 status in read-only mode. It starts no AI work and uses no paid API. Only a signed count and timestamp go to the share. The count covers the whole project, including helpers on private tasks. No names, messages, usage or cost data are collected. If the feed stops or the T3 database format changes, the count disappears once the last reading expires.

Choose **Go on stream**, open the game and select **Play updates** in Gallery. The latest 12 visible images rotate every 12 seconds with current jobs and recent changes. New images go first. Press Escape to leave.

## Show your storyboard and notes
Works with a folder of Markdown pages and Excalidraw boards, like Drift or Obsidian keep.

1. Tell it where the folder is: put `SAVEPOINT_NOTES=/path/to/notes` before the start command (on Windows, `set SAVEPOINT_NOTES=C:\path\to\notes` on a line of its own first), or `SP_NOTES=/path/to/notes` with Docker. It only reads there, and only the pages you link.
2. Open the project, press Edit this page and add the page under Links: `Storyboard | drift://open?page=Notes/My%20Game/Storyboard.md`. In Drift, right-click the page and pick Copy link. In Obsidian, use Copy Obsidian URL.

The page name opens that note in its app. When Save Point can read the file, the play button next to the name presents it here. A frame on a board is one slide. A page is cut at `---` lines, or else at its headings.

## Your computers
Settings starts with every PC on your list: working, ready, yours or offline, what it's doing and what it can do. The list comes from the team (`team/shared/pcs.md`): say "add this PC to my list" in a chat on each one. The buttons copy the right words and open the right chat, because this page can only read. Viewers never see it.

## Good to know
- Your own things live in `data/`, `art/` and `snapshot.json`. Git ignores them. Never put them in a public repo. In `snapshot.json` you can also set `"gallery": {"repo": "your-website", "folder": "images"}` for pictures that live in one place (`<project>-1.webp`), and `"skip": ["repo"]` for GitHub projects that should never show up.
- A line shows on stream unless you hid it, used one of your secret words, or it says `(spoiler)` or `(private)` on the board. Look at Settings once before the first stream. A project with a secret word in its name stays off too. What had the mark once stays off, also after you take the mark away or give it another name: to show it after all, make a new issue for it, with another name. A pull request that names private or hidden work in its title or text stays off too, and so does what names that one, and so on, also in other projects. An issue goes by its title and its row on the board, its text isn't checked: give the issue itself the mark. "Show on stream" shows that one line again, whatever else you hid, until you hide something that names it. Something you hid that isn't open anymore stays off too, with what names it. Settings lists those under "Still hidden on stream", with a button to let go of each. While something is hidden, lines without a number, like loose commits in that project, may stay off as well. A secret word only hides the lines it's in, not what names those lines. What names work of a project of yours that is off stream, isn't on the page or wasn't fully read stays off as well. A line from an older Save Point shows again once you press "Use this line" and Save on "Edit this page". When GitHub answers only in part, viewers see each project's lists as they were at the last full reading. A picture in a README isn't taken when the part it's in has the mark. What else is in a picture isn't checked, but viewers only get pictures of projects that are on stream.
- Update: copy `data/` somewhere safe and replace the other files. A copy started as a program or with Docker notices and starts again by itself.
- `node savepoint/test.mjs` checks it with made-up boards. `node savepoint/test-private.mjs` makes up hundreds of projects that change at random, with GitHub failing now and then, and looks for anything private on the stream page. `node savepoint/test-media.mjs` checks the pictures and sounds.
- The two fonts in `fonts/`, Figtree and Pixelify Sans, are free to use and share. Their licence is beside them.
