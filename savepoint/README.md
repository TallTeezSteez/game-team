# Save Point

One page over all your games, apps and websites. It looks like a game's load screen: each project is a save slot with its picture and last save. It reads GitHub by itself every two minutes and can never change anything there.

- **Waiting on you:** every open question from every board, with answers to tap. One button copies them and opens that Lead's chat.
- **Two ways in, on every question, job and pull request:** T3 Code opens the chat that is on it, GitHub opens its page.
- **Each game:** milestones, what's new to try, pictures, and the workbench: being built, to check, parked, and everything done so far.
- **Presenting view:** your storyboard, scene list or any other page from your notes, one slide at a time or as a whole. It's off on stream.
- **Finished in the last 7 days**, and **days built**, by project or by person.
- **Go on stream:** the same page, safe to show. Hidden projects, lines and words never reach that browser, and neither do your notes, links and typed answers.
- **Cheat sheet:** game words with moving examples, GitHub in plain language, and what to say to the team.

## On this PC
Needs Node 24 or newer, nothing else. Works on Windows, Mac and Linux.

1. `node savepoint/server.mjs --local` starts it. Keep that window open.
2. Open http://127.0.0.1:48172, then Settings.
3. Connect a GitHub key there. The page lists the clicks. The key can only read, and stays in `savepoint/data`.
4. Add your projects.

Only want the cheat sheet? Open `savepoint/cheat-sheet.html`. It works without anything else.

## On a home server, for your phone and other PCs
Copy this folder to the server and use [Tailscale](https://tailscale.com/docs/features/tailscale-serve), a private network for your own devices.

1. Make `data/settings.json`: `{"owner": "your Tailscale login", "url": "https://your-server.your-net.ts.net:8443", "viewers": []}`
2. `SP_UID=$(id -u) SP_GID=$(id -g) docker compose up -d` starts it and brings it back after a restart.
3. `sudo tailscale serve --bg --https=8443 http://127.0.0.1:48172` gives it a private address. Check first that nothing else uses 8443. Never use Funnel: that puts it on the public internet.

**Somebody you build with:** put their Tailscale login in `viewers` and restart. They see the stream page with days built by person, and can't change anything.

## Show your storyboard and notes
Works with a folder of Markdown pages and Excalidraw boards, like Drift or Obsidian keep.

1. Tell it where the folder is: put `SAVEPOINT_NOTES=/path/to/notes` before the start command (on Windows, `set SAVEPOINT_NOTES=C:\path\to\notes` on a line of its own first), or `SP_NOTES=/path/to/notes` with Docker. It only reads there, and only the pages you link.
2. In Settings, press Links next to a project and add the page: `Storyboard | drift://open?page=Notes/My Game/Storyboard.md`. In Drift, right-click the page and pick Copy link. In Obsidian, use Copy Obsidian URL.

A frame on a board is one slide. A page is cut at `---` lines, or else at its headings. Without the folder the same button opens the notes app.

## Your computers
Settings starts with every PC on your list: working, ready, yours or offline, what it's doing and what it can do. The list comes from the team (`team/shared/pcs.md`): say "add this PC to my list" in a chat on each one. The buttons copy the right words and open the right chat, because this page can only read. Viewers never see it.

## Good to know
- Your own things live in `data/`, `art/` and `snapshot.json`. Git ignores them. Never put them in a public repo.
- A line shows on stream unless you hid it, used one of your secret words, or it says `(spoiler)` or `(private)` on the board. Look at Settings once before the first stream. A project with a secret word in its name stays off too. What's in a picture isn't checked, but viewers only get pictures of projects that are on stream.
- Update: stop it, copy `data/` somewhere safe, replace the other files, start it.
- `node savepoint/test.mjs` checks it with made-up boards.
