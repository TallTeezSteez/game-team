#pragma once

// For games that not everybody may play. Copy LauncherGate.h and LauncherGate.cpp into the game's module, and run
//     python launcher.py gate official --build <build name>
// before each build that goes out. It writes LauncherEdition.h beside them (keep that one out of Git).
//
// Call it on the main thread before a save is loaded, and close politely with a sentence when it says no. Without a version in
// LauncherEdition.h, as in the editor and on the owner's own Test versions, it always says yes.
// A dedicated server is a program of its own and never asks. Never skip the check because of something on the command line.
bool LauncherMayStart();
