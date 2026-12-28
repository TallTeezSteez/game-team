# Save Point

One page over all your games, apps and websites. It looks like a game's load screen: each project is a save slot with its picture and last save. It reads GitHub by itself every two minutes and can never change anything there.

- **Waiting on you:** every open question from every board, with answers to tap. One button copies them and opens that Lead's chat.
- **Pull requests to look at:** opens the thread in T3 Code, or the page on GitHub.
- **Each game:** milestones, what's new to try, what's on the workbench, pictures, and your links, like the storyboard in your notes app.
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

## Good to know
- Your own things live in `data/`, `art/` and `snapshot.json`. Git ignores them. Never put them in a public repo.
- A line shows on stream unless you hid it, used one of your secret words, or it says `(spoiler)` or `(private)` on the board. Look at Settings once before the first stream. Pictures aren't checked.
- Update: stop it, copy `data/` somewhere safe, replace the other files, start it.
- `node savepoint/test.mjs` checks it with made-up boards.
