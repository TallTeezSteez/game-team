# Playing together, the same in every game

The launcher gives each game one **Multiplayer** page: the servers, **Host a private game** and **Join a friend**, in this order. What a game can't do yet isn't offered. Each game keeps its own colours and typeface, but the words, their order and the codes are the same everywhere. **No player ever sees or types an address, a port or a password.** This page is for whoever builds the game's side.

## Two ways
| | **The dedicated server** | **A private game** |
|---|---|---|
| On the page | A line in the list: name, Official or Test, version, status, players, ping, and **Join** | **Host a private game**, **Join a friend** |
| Where it runs | On a server, day and night | On one player's own PC, only while they play |
| What lets you in | A code of your own from the owner. Typed once, in the launcher | An invite code that ends when the host closes the game. The host copies it, the friend pastes it |
| Who can end it | The owner, for one person at a time | The host |

A game says in its `launcher.json` what it really has: `"multiplayer": {"server": true, "host": true, "invite": true, "most": 8, "reach": ["home", "tailscale", "internet"]}`. A solo game leaves it out, and its page says so. **Never switch one on before it was played with two PCs.**

## The words for how a server stands
| Dot | Word | When |
|---|---|---|
| green | Open, nobody there yet / Open, 2 playing | It answers and has your version |
| amber | Full, 8 playing | As many as fit |
| amber | Starting | It was open less than four minutes ago and is silent |
| amber | Updating | It has an older version than the official one, or had it when it went silent |
| amber | Different version | It has another version than you |
| gray | Looking, Closed, No internet | Not asked yet, no answer, no internet at all |
| red | Not let in | Taken out, sent away, or a code that has ended |

`game/together.py`, function `stands`, has the sentences.

## From the launcher into the game
1. The launcher keeps `servers\<game>.txt` in its own folder in `%LOCALAPPDATA%` up to date: `name`, `address`, `asking`, `code`, `you`. The game shows the name and never the rest.
2. **Join** starts the game with `-JoinServer -Launcher={who}`. `{who}` is a number the launcher made up for itself, 32 hex digits. The game shows it to the dedicated server and never to another player's PC. It goes straight in, without a title, without a list of servers of its own and without a second question.
   **A Test server** is another world. The launcher then adds `-LauncherServer="<file>"` with a file of its own, to Join and to Play. The game reads that one instead, and never falls back to the Official server.
3. **Join a friend:** the launcher writes `servers\<game>-invite.txt` with one line, `code = ACC-WDM-XBW-CY8-2C3-GMW-GV4`, and starts the game with `-JoinInvite`. Other programs can read a command line, so the code never stands there. **The game reads the file, deletes it, then joins.** One older than two minutes is deleted and not used.
4. **Host a private game:** the launcher starts the game with `-HostPrivate`, and the game opens that page. The game makes the code, because only the game knows its door.
5. `launcher.py` looks into each Unreal version for these words and offers only what that version knows.

A game whose networking wants a key before it starts can name a `pipe` word in `launcher.json` instead. Then the launcher makes the code itself and hands a key made from it to the game through its standard input, never on the command line. That way works at home and over Tailscale only.

## The invite code
It holds everything, so no website is asked and nobody's address is stored anywhere. `app/Invite.cs`, `game/together.py` and `game/LauncherLink.h` all write the same codes, and the tests hold them to these examples.

- **21 symbols in groups of three:** `ACC-WDM-XBW-CY8-2C3-GMW-GV4`. When reading: make letters big, throw away spaces and dashes.
- **The alphabet** has 31 symbols and none that look alike: `23456789ABCDEFGHJKMNPQRSTUVWXYZ`. The first one counts as 0, the last one as 30.

| Symbol | What |
|---|---|
| 1 | Version of this format: `A` |
| 2 | The game: its own letter, given out by `launcher.py` |
| 3 to 20 | One whole number of 88 bits, written with base 31, the biggest digit first, always 18 digits. From its top: **32 bits** IPv4 address, **16 bits** port, **40 bits** secret. That is 11 bytes in the order one reads them |
| 21 | Check: the 1st symbol times 1, the 2nd times 2 ... the 20th times 20, all added up, the rest after dividing by 31 |

| Letter | Address and port | Secret | Code |
|---|---|---|---|
| C | 203.0.113.7, 7777 | `0123456789` | `ACC-WDM-XBW-CY8-2C3-GMW-GV4` |
| B | 198.51.100.23, 7779 | `c0ffee4711` | `ABC-NEA-8AY-UMC-25Z-VDU-CN6` |
| P | 192.0.2.200, 50123 | `ffffffffff` | `APC-B4T-Z63-BNR-CB9-EDG-G2H` |
| C, only at home | 0.0.0.0, 7777 | `5eed5eed5e` | `AC2-222-222-CFF-A6H-M8D-4M2` |

**Reading one, in this order.** The first two symbols and the check keep their places in every later version, so an old game can still say what is wrong.
1. A symbol that isn't in the alphabet, or a wrong check: "Something is wrong or missing in that code. Copy it again from your friend." Example: `ACC-WDM-XBW-CY8-2C3-GMW-GV5`, or two symbols that changed places.
2. Another game: "That code is for another game." The launcher knows its name and says so.
3. Another version than `A`: "That code comes from a newer version. Yours has to be updated first." Example: `BCC-WDM-XBW-CY8-2C3-GMW-GV5`.
4. Not 21 symbols, a number of more than 88 bits, or port 0: the sentence of 1.

**The rules around it**
- **The password of a private game is the whole code**, 21 big letters and digits without dashes. It goes the way passwords go today: only a proof of it is sent, and five wrong ones from one address wait a minute.
- **The secret stays the same until the host closes the game,** so friends can come back after the host opened another save. It comes from the system's own source of randomness and is never kept. **New code** ends it at once and makes another one: whoever is in stays in.
- **The address comes from the router** when it opens the door (UPnP). No outside service is asked. An address that isn't a real internet one (`10.`, `192.168.`, `172.16.` to `172.31.`, `100.64.` to `100.127.`) means the door leads nowhere.
- **At home the game finds the host by itself.** The friend's game asks the home network first, for a second, and tries whoever answers with the port from the code. Only then does it try the address. So the same code works in the living room and far away.
- **When the router won't open the door,** the code is made with address `0.0.0.0` and works at home. The page says so, with **Try again**, and **Join** for the dedicated server if there is one.
- 40 bits can't be guessed by knocking. Somebody who listens in on the line could work them out with a strong PC, so the secret ends with the game and must never open anything else.

## How players reach each other
| Way | Works today | What it needs |
|---|---|---|
| Same home | yes | nothing, the game finds the host by itself |
| Tailscale | yes | both have it and share a network |
| Internet | when the host's router opens the door (UPnP), or to a dedicated server with an open port | nothing from the friend |
| Internet, behind strict routers | **not built here** | a relay: Epic Online Services and Steam both have one that is free for games. Add it in the game, the launcher's pages stay the same |

## The server decides
- Who comes in, how many, and what happens in the world is decided on the host or the dedicated server. Whatever a player's PC says about itself doesn't count.
- `game/together.py`, class `Door`, is the reference: one challenge for each knock, a proof instead of the code, five wrong tries and a minute's wait, the version check, the limit, a seat that waits two minutes for whoever lost the line, sending somebody away, and a new code that ends the old one. Build the same in the game, with its own SHA-256.
- Every "no" has one of the words above. Never a bare error.

## The dedicated server's side
`game/keeper.py` runs it, one folder for each game. The game has to:
- **Start** with the words in `launcher.json` under `server`, without a picture or sound. `{saves}`, `{port}` and `{asking}` are filled in.
- **Answer** on the `asking` port (UDP): `<id> who is open?|<8 hex>` gets `<id> open|<same 8>|<id>|<port>|<version>|<1 when it needs a code>|<players>|<a short note>|<name>|<how many fit>`.
- **Read `Saved/server.txt`:** `password`, one code for everybody, and `name`. Never show or log the password.
- **Read `Saved/friends.txt`,** again when it changes, and send off within seconds whoever lost access:
```
shared = off                 on: the one password for everybody still opens
in <64 hex> <name>           SHA-256 of "<id>:" and the person's code, small letters, dashes between the words
out <32 hex> <name>          the number of a launcher that was taken out, whatever code it has
```
- **Close** when `Saved/close.txt` appears: tell the players, save, delete the file, end. The file says `update` when a new version is coming.
- **Write its diary** to `Saved/Logs/server.txt`, without codes, keys or addresses.

## Official and Test servers
Each is a folder of its own with its own `keeper.py`, ports, saves, backups, log and code. Both can run on one machine, and so can the servers of other games.

| | Official | Test |
|---|---|---|
| Folder | `launcher.py keeper` | `launcher.py keeper --test` |
| Takes | the version players have, once nobody plays | your newest Test version, within seconds, also with people on it |
| Its program comes with | `launcher.py official <game> --server <server>` | `launcher.py test <game> --server <server>` |
| Who hears of it | everybody with the game | only your own launchers |
| In `launcher.json` | `server` with `port` and `asking` | `server.test` with two other ports |

Deleting a save in the launcher only ever touches that PC. It can't reach a server's world.

## Before saying it works
Two PCs, two launchers, the real build. Tick each one off, or write down which weren't tried:
- [ ] host, join with the code, play five minutes, both see the same
- [ ] a wrong code, an old code after **New code**, a code for another game
- [ ] one more player than fit
- [ ] the friend has an older version
- [ ] pull the friend's network cable for ten seconds, and for three minutes
- [ ] send somebody away, and let them back in
- [ ] close the host in the middle
- [ ] the dedicated server: take somebody's access away while they play
- [ ] both on the same home network, then one on a phone's hotspot
