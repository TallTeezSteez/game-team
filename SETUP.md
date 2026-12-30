# Set it up, from zero

You don't need to know how to code. You need a Windows PC, a Mac or a Linux PC, a free GitHub account, and an AI app that can work with files on your PC, like Claude Code or Codex. Your AI does most of it. You click, sign in and say yes.

## The quick way: one message

1. Open Claude Code or Codex. Start a new chat in an empty folder, or in your game's folder if you have a game.
2. Paste this:

```text
Set me up with this team of AI helpers for making games:
https://github.com/TallTeezSteez/game-team

Read SETUP.md and team/skills/team-setup/SKILL.md there, and do as much
as you can for me. I'm not a developer, so use plain words.
Look at what my computer has first. Then show me ONE list of everything
that's missing, with what it's for, how big it is and what it costs.
After my one yes, download all of it now, at the start.
Then take me through what only I can do, one thing at a time.
```

Already have a game? Add: "My game is in this folder. Show me what you'd add before you change anything."

Then it goes like this:

| | Your AI | You |
|---|---|---|
| 1 | Asks five short questions: your computer, a new game or one you have, what it's made with, which AI you have, and whether you want a launcher | Answer, or say "you pick" |
| 2 | Looks at what's there, and shows **one list** of what's missing with sizes and costs | Say **yes** once |
| 3 | Downloads and installs all of it | Click **Yes** when Windows asks if a program may change your PC |
| 4 | Tells you the clicks for Unreal, the biggest download | Sign in to Epic and press **Install**. It can run for hours, so it goes first |
| 5 | Meanwhile sets up GitHub, your game's private place online, and the team | Sign in to GitHub in your browser |
| 6 | Makes your launcher, if you want one, and checks that everything works | Open it |
| 7 | Asks what you picture yourself doing in the game | Tell it |

You can start on your idea while Unreal is still downloading.

Want to pick everything yourself first? Say "open my team settings", or double-click `savepoint/team-settings.html` in your copy. You tap, and it writes the message for you.

Chat apps that can't open files on your PC, like the normal ChatGPT or Claude website, can explain the steps but can't do them.

## The same steps by hand

### 1. Make a GitHub account
GitHub keeps an online copy of your game and every older version of it.
1. Go to [github.com/signup](https://github.com/signup) and follow the steps.
2. Turn on two-step sign-in: your picture at the top right, **Settings**, **Password and authentication**, **Enable two-factor authentication**.

### 2. Install the basics
On a Mac or Linux let your AI do this step; the lines below are for Windows.

Press the Windows key, type `powershell`, press Enter. Paste this one line and press Enter. It installs everything in it, one after the other. Click **Yes** each time Windows asks:

```
winget install Git.Git GitHub.GitLFS GitHub.cli Python.Python.3.13 BlenderFoundation.Blender EpicGames.EpicGamesLauncher --accept-package-agreements --accept-source-agreements
```

| Part | What it is |
|---|---|
| `Git.Git` | Git, which saves every version |
| `GitHub.GitLFS` | Git LFS, for big files like models and sounds |
| `GitHub.cli` | The GitHub tool, so your AI can use GitHub |
| `Python.Python.3.13` | Python, which runs the team's small scripts |
| `BlenderFoundation.Blender` | Blender, for your own 3D models. Leave it out for a 2D game |
| `EpicGames.EpicGamesLauncher` | Where you get Unreal. Leave it out if you use another engine |
| the last two parts | Say yes to each program's terms, so it doesn't stop to ask |

Close PowerShell and open it again. Then:

| Paste this | What it does |
|---|---|
| `git lfs install` | Switches on big files, once |
| `gh auth login` | Signs you in. Pick **GitHub.com**, **HTTPS**, **Yes**, **Login with a web browser**, and type the code it shows in your browser |
| `gh auth status` | Should say "Logged in to github.com" |

**Unreal:** open the Epic Games Launcher and sign in, or make a free account. Click **Unreal Engine** on the left, then **Library** at the top, then the **+** next to "Engine versions". Click **Install**. The size is shown before it starts. Keep about 100 GB free, and let it run overnight if you have to. Games with their own C++ code also need Visual Studio, your AI knows which parts.

### 3. Make a home for your game
1. Go to [github.com/new](https://github.com/new).
2. **Repository name:** small letters with dashes, like `space-game`.
3. Pick **Private**. Leave everything else as it is, and click **Create repository**.

### 4. Put the team in
Open your AI app in your game's folder and paste this repo's link with "use this team". It shows you what it will add before it does.

### 5. Answer six questions
Your AI asks these, with a suggestion for each. "You pick" is a fine answer.

| Question | You can say |
|---|---|
| Should your games look alike? | **Each its own** (normal), **my house style** in all of them, or **ask me** each time |
| Where do projects live? | **Keep my folders**, or **one tidy Developer folder** with Games, Apps, Websites, Tools and so on |
| How should it talk to you? | **Short**, **teach me** the words as we go, or **everything** |
| What may it decide alone? | **Small things**, **most things**, or **ask me everything** |
| May old builds and logs go by themselves? | **Show me the list first** (normal), or **yes** |
| Want Save Point, one page over all your projects with a cheat sheet? | **Not now** (normal), **on this PC**, or **on my home server** |

The answers are on one page in your game, `.team/my-team.md`. Say "open my team settings" whenever you like, tap what you want, and paste the message it writes.

### 6. Say hello
Start a new chat in the game and type `/team` in Claude, or "You're the Lead, read AGENTS.md" in Codex. Then tell it your idea in your own words.

## Good to know
- **Which computers can play it?** Windows, Mac and Linux, one or more of them: your AI asks. A Mac version needs a Mac to make it.
- **What it costs:** this repo and GitHub's free account cost nothing. The AI needs its own plan. Big files on a free GitHub account have a limit, and the team watches it.
- **One AI or two?** One works. With two, one checks the other's work.
- **Your models may differ.** The names in `team/roster.json` are the ones this owner uses. Your AI can switch them to yours.
- **Your story in a notes app?** The team can read it there. Say "connect my notes app".
- **Friends want to play?** Say "I want friends to play" once there's something to play. Your AI makes one download page, and you send that link.
- **Never paste a password, key or code into a chat.** No step here needs it.
- **Stuck?** Say "set me up" and what you see on the screen. A picture helps.
