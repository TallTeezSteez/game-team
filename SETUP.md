# Set it up, from zero

You don't need to know how to code. You need a Windows PC, a Mac or a Linux PC, a free GitHub account, and an AI app that can work with files on your PC, like Claude Code or Codex. Your AI does most of it. You click, sign in and say yes.

## The quick way: paste this to your AI

Open a new chat in Claude Code or Codex, in an empty folder or in your game's folder, and paste:

```text
I want to make a game with this team of AI helpers:
https://github.com/TallTeezSteez/game-team

I'm not a developer. Use plain words, one step at a time, with the exact
clicks, and tell me what I should see when it worked.

First read SETUP.md, README.md and team/skills/team-setup/SKILL.md in that
repo. Then walk me through the setup. Check what my PC already has before
you install anything. Ask before you install, delete, move or pay for
anything. I'll type passwords and codes myself, never in this chat.

When it all works, help me with my first idea. Ask me what I picture
myself doing in the game.
```

Already have a game? Add: "My game is in this folder. Don't change anything in it until you've shown me what the team would add."

Chat apps that can't open files on your PC, like the normal ChatGPT or Claude website, can explain the steps but can't do them.

## The same steps by hand

### 1. Make a GitHub account
GitHub keeps an online copy of your game and every older version of it.
1. Go to [github.com/signup](https://github.com/signup) and follow the steps.
2. Turn on two-step sign-in: your picture at the top right, **Settings**, **Password and authentication**, **Enable two-factor authentication**.

### 2. Install the basics
On a Mac or Linux let your AI do this step; the lines below are for Windows.

Press the Windows key, type `powershell`, press Enter. Paste one line at a time and press Enter. Each one installs one program:

| Paste this | What it is |
|---|---|
| `winget install --id Git.Git -e` | Git, which saves every version |
| `winget install --id GitHub.GitLFS -e` | Git LFS, for big files like models and sounds |
| `winget install --id GitHub.cli -e` | The GitHub tool, so your AI can use GitHub |
| `winget install --id Python.Python.3.13 -e` | Python, which runs the team's small scripts |

Close PowerShell and open it again. Then:

| Paste this | What it does |
|---|---|
| `git lfs install` | Switches on big files, once |
| `gh auth login` | Signs you in. Pick **GitHub.com**, **HTTPS**, **Yes**, **Login with a web browser**, and type the code it shows in your browser |
| `gh auth status` | Should say "Logged in to github.com" |

Making an Unreal game? Install Unreal Engine from the Epic Games Launcher, and Blender from [blender.org](https://www.blender.org/download/). Together they need well over 100 GB.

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

The answers are on one page in your game, `.team/my-team.md`. Say "change my settings" whenever you like.

### 6. Say hello
Start a new chat in the game and type `/team` in Claude, or "You're the Lead, read AGENTS.md" in Codex. Then tell it your idea in your own words.

## Good to know
- **Which computers can play it?** Windows, Mac, Linux or all three: your AI asks. A Mac version needs a Mac to make it.
- **What it costs:** this repo and GitHub's free account cost nothing. The AI needs its own plan. Big files on a free GitHub account have a limit, and the team watches it.
- **One AI or two?** One works. With two, one checks the other's work.
- **Your models may differ.** The names in `team/roster.json` are the ones this owner uses. Your AI can switch them to yours.
- **Your story in a notes app?** The team can read it there. Say "connect my notes app".
- **Friends want to play?** Say "I want a launcher" once there's something to play.
- **Never paste a password, key or code into a chat.** No step here needs it.
- **Stuck?** Say "set me up" and what you see on the screen. A picture helps.
