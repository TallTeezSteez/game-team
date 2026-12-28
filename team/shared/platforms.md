# Windows, Mac and Linux

The team can make games for all three, and work on all three. The owner picks at setup. The answer stands in the game's `AGENTS.md` under PCs: `Platforms: Windows, Mac, Linux`. **No line? Ask once.** Best guess: all three, with Windows first.

## Pick
Keep the game **able** to run on all of them from day one, even if only one is released now. That is nearly free early and costly later. Building, testing and supporting each one costs time for every release, so only the picked ones get builds.

| | What makes the build | What you need |
|---|---|---|
| Windows | A Windows PC | Unreal and Visual Studio's C++ tools |
| Linux | A Windows PC, with Epic's cross-compile toolchain for that Unreal version, or a Linux PC. Not from a Mac | Epic supports x86_64 only. A Linux PC to test on |
| Mac | A Mac | Unreal and the Xcode version Epic lists for it. To hand it out without scary warnings: Apple's paid developer membership, signing and notarizing. Ask the owner before anything that costs money |

**Linux and Steam Deck without a Linux build:** Steam's Proton runs most Windows games. Try it first, and tell players which of the two they get. Kernel-level anti-cheat and Windows-only launchers are the usual trouble.

## Build it so it travels
- **Names:** Linux sees `Ship` and `ship` as two files. Keep the exact case everywhere, never two names that differ only in case.
- **Folders:** Unreal's own path functions (`FPaths`), never `C:\` or a backslash in code. Saves go where Unreal puts them for that system.
- **Windows-only code** goes behind Unreal's platform layer, in one small file, with an answer for the other systems. The same for plugins: check each one's supported platforms before it goes in, and note it in `docs/assets.md`.
- **Graphics:** DirectX 12 on Windows, Vulkan on Linux, Metal on Mac. Each needs its shaders compiled and its own speed check. On a Mac, Nanite and hardware ray tracing need an M2 or newer and aren't finished at Epic. Every look needs a version without them.
- **Only what works there shows in Settings:** DLSS needs an NVIDIA card, for example.
- **Keys:** Command and Control, no F-row without Fn on many Macs, so F10 also gets a command. Button pictures match the controller.
- **Playing together across systems:** every PC runs the same version. Never count on two processors giving the same last digit; the server decides. Test one of each before promising it.
- **Movies and sound:** formats that play everywhere, not Windows' own.

## The launcher
The team's own launcher runs on Windows only. Find out what the owner's runs on before promising a Mac or Linux version through it. Windows only? Then those players get a zip or a store page, or the launcher gets its own job. Each game's entry says which systems it has.

## Check it
- Each release: it starts, saves, loads, joins a friend and passes the speed check **on a real machine of each picked system**. A build that packaged isn't tested. No machine for it? Say "made, never started" and don't send it to friends.
- Between releases a compile for the other systems once per batch finds most trouble early, when that toolchain is there.

## The team's own scripts
Pages say `.team/run.cmd X.py`. On a Mac or Linux type `sh .team/run.sh X.py`: same scripts, same words. The buttons in `t3.json` are for Windows; change `.\.team\run.cmd` to `sh .team/run.sh` there on the others. That file is the game's own.

Epic changes versions often: look up "development requirements" for Linux and macOS in the docs of the game's Unreal version before installing anything. Checked Dec 28, 2026.
