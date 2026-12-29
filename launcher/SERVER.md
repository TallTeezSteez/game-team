# Your own server for the launcher

Only needed when a game costs money, when you want to choose who may play, or to see who played and what they wrote. It can run on a home server or a rented one. **It has to be reachable by name over HTTPS** (`https://games.example.com`), also from a friend's home. Until that works, nothing here is live.

## What runs there
`service/service.py`, a small Python program without anything to install. It holds the private downloads and two small lists: who owns what (`library.sqlite`) and who may play (`people.sqlite`). Codes are kept as fingerprints only. Card numbers never come near it, Stripe has its own page for that.

| Setting | What |
|---|---|
| `LIBRARY_BRAND` | The folder with your `brand.json` |
| `LIBRARY_ROOT` | The folder for downloads and lists. `launcher.py official` fills `<builds folder>/<word>/library`: copy or share that |
| `LIBRARY_OWNER_HASH` | From `launcher.py fingerprint`. It is no secret, the key itself stays on your PCs |
| `LIBRARY_BEHIND_PROXY` | `1` when your HTTPS proxy sets `X-Forwarded-For` |
| `LIBRARY_PAYMENTS` | `off`, `practice`, `stripe-test`, `stripe-live` |
| `LIBRARY_SALES` | `on`, or `paused`: nobody can buy, and refunds, disputes and payments on their way still arrive |
| `LIBRARY_STRIPE_KEY` | A **restricted** key (`rk_...`) that can only write and read Checkout Sessions and read charges and payment intents |
| `LIBRARY_STRIPE_WEBHOOK` | The signing secret (`whsec_...`) |
| `LIBRARY_ITCH_CLIENT` | Only for games you [sell on itch.io](#selling-on-itchio). It is no secret |

Keys go into the server's own settings or a password manager. Never into a file here, a repo, a chat, or the launcher.

## Two doors
| | For players | For you |
|---|---|---|
| Runs | `service:application`, behind HTTPS on the internet | `python service.py private`, in your Tailscale or home network only |
| Answers | the list, buying, keys, downloads, the start check | Manage, new keys, who plays, `launcher.py keeper` and `heard` |
| Your owner key | **refused, always**, so a stolen one is worth nothing out there | needed for everything |

The private one needs `LIBRARY_PRIVATE_BIND` (the server's address in that network) and `LIBRARY_PRIVATE_NAME` (its name there, like `server.your-net.ts.net`), and listens on `LIBRARY_OWNER_PORT` (8443). It refuses to start on an address the internet can reach. It makes its own certificate and shows a fingerprint. Read that on the server itself, then tell your PCs once:
```
python launcher/launcher.py private --address https://server.your-net.ts.net:8443/library/ --fingerprint <64 letters and digits>
```
From then on your launcher talks to exactly this server and no other. The certificate is good for five years. A new one means a new fingerprint.

**Friends without a public server:** set `LIBRARY_FRIENDS_PORT` too, and only that port opens for them in your network. Build their launcher with `launcher.py build --invited` and put a file `invitation.json` into `%LOCALAPPDATA%\<Word>` on their PC: `{"privateLibrary": "https://server.your-net.ts.net:<that port>/library/", "libraryPin": "<fingerprint>"}`. There is no key in it, they still need one from you.

A locked game asks the same private server when it starts. So run `private` on your PC **before** `gate`: the fingerprint goes into the build, the address never does. A build from before that only knows the public server, and `launcher.py official` tells you. After a new certificate the games need a new build too.

## Setting it up
**In Docker** there are samples ready to fill in: [settings](service/settings/README.md). By hand:
1. **Try it on one PC:** the settings above with `LIBRARY_PAYMENTS=practice`, then `python service.py check` and `python service.py serve`.
2. **On the server:** the folders `service/` and `definition.py`, a folder for the lists that only this program can write, the folder with your `brand.json`, and a WSGI server. Waitress is free: `pip install waitress`, then inside the folder `service`: `waitress-serve --listen=127.0.0.1:8174 --call service:application`. With `--call`, because `application` makes the service. `practice` only runs with `serve`, so set `off` or `stripe-test` here.
3. **In front of it** an HTTPS proxy, like Caddy, that passes on only `/library/` and `/api/`. It must not write headers or addresses with codes into its log.
4. **From a phone without Wi-Fi** open `https://games.example.com/library/list.json`. It shows the list of games, and no file addresses.
5. **Then** `setup --service ... --access locked`, build the launcher again, and give it to one friend first.
6. **Each night** `python service.py backup`, and the folder `backups` onto another disk.

## Players and keys
In **Manage**, choose a game, then **Create key**: a name, Official or Test or both. That is all. Every way to play that the game has is in it. A key works once, on one PC, and ends after seven days if nobody used it.

- **Without the server** you can still make one. It waits on your PC as a fingerprint, and you activate it under Keys when the server is back.
- **Advanced limits** switch off single ways to play for one PC: alone, hosting, joining a friend, the server. What is off stays off, whatever that PC buys or types later.
- **Block** shuts a game on one PC. The purchase and the saves stay, and Restore opens it again.
- **Server invitations** are a page of their own. A key for the game never lets anybody onto your server by itself.

## A locked game
- Before each Official build: `launcher.py gate official --build <build name>`. It writes the start check into the game (`game/LauncherGate.h` says where it goes). `launcher.py` refuses a build without it.
- A start gets a ticket that counts once, for two minutes, for this game, this version and this way to play. It never stands on a command line.
- `LauncherGate.cpp` also asks the private server when your friends use one, and only believes the one with the fingerprint in the build.
- Another engine than Unreal: read the variable `<WORD>_LAUNCH` at the start, delete it, and send an empty POST to `https://<your server>/library/start/<id>/<official or test>/<build name>` with the headers `X-<Word>-Launch` and `X-<Word>-Mode` (`solo`, `host`, `invite` or `server`, by its own start words). 204 means yes, anything else means no.
- Without internet a locked game doesn't start. Players should know that before they pay.

## Money, in this order
1. `practice`: no internet, no Stripe. The tests go through buying, refunds, disputes, lost answers and wrong amounts this way.
2. `stripe-test`: Stripe's sandbox and its test cards, with lists of its own that never count as real. Webhook address: `https://games.example.com/library/payment`, events `checkout.session.completed`, `checkout.session.expired`, `checkout.session.async_payment_succeeded`, `charge.refunded`, `charge.dispute.created`.
3. `stripe-live`: **the owner's own decision, on their own Stripe account.** Buy a game yourself, get the money back, and see the game lock again. Taxes, refunds and your country's rules for selling are yours to settle first.

**To stop selling,** set `LIBRARY_SALES=paused` and start the server again. Never switch `LIBRARY_PAYMENTS` to `off` once somebody bought something: then no refund or dispute arrives, and a game that was given back stays open. `service.py check` warns about that.

**A price is a whole number in the smallest piece of its currency,** as Stripe counts: `499` is 4.99 USD, and `500` is 500 JPY, because yen have no cents. `launcher.py new` takes what you type and writes it down right. Currencies with three places, like KWD, aren't supported.

The price comes from the server's list, never from the launcher. Only `launcher.py price` changes the price of a game that is out: no new version, Test build or new look ever does. Whoever asks for the checkout after that gets one at the new price, and the older one is closed. One that is open in a browser and never asked for again keeps the price it shows for up to a day. A payment counts only after the server asked Stripe itself: the right checkout, the right amount, really taken, and real or practice as this server is.

**Giving money back:** you do it at Stripe, and the game locks again by itself. What you promise buyers stands in `brand.json`, and the launcher shows it before they pay: `"refund": {"days": 14, "hours": 2}`. Nothing is paid back by itself. `launcher.py heard` shows how long somebody played. Whoever switched that off in Settings isn't in it.

## Selling on itch.io
Instead of Stripe, for one game or all of them. itch.io takes the payment, and your page there gives out **the launcher, never the game**. The player signs in with itch.io inside the launcher, your server asks itch.io whether they own the game, and Install appears. Your own server stays necessary, with `--access locked`.

1. **The game's page:** make it on itch.io as a draft, with the same price as in `launcher.json`. Its number stands in the address when you edit it: `itch.io/game/edit/1234567`.
2. **Tell your server who it is:** with the itch.io account that owns the page, open [OAuth applications](https://itch.io/user/settings/oauth-apps) and register one with your launcher's name and the callback `http://127.0.0.1:34567/callback`. Put its client ID into `LIBRARY_ITCH_CLIENT` and start the server again. There is no secret to keep.
3. **In the game's `launcher.json`:** `"itch": {"page": "https://you.itch.io/river-town", "id": 1234567}`. A new game brings it along with its first Official version. For one that is out, say `launcher.py price`.
4. `python service.py check` names the games it asks itch.io about.
5. **Upload the players' launcher** to the page, the file `Launcher.exe` from your launcher's folder `Saved`. Never the one with (Owner) in its name, a game folder or a Test version.
6. **Try it before the page is public:** give yourself a key for the game on itch.io, claim it with another account, sign in on a PC that never had the launcher, install, play. An account without the game has to stay locked out.

- **One itch.io account starts games on one PC at a time.** Signing in on another PC asks first, then moves it. From then on nothing starts on the old PC, but a game that is open there stays open until it is closed. It is the same after a Stripe purchase moves or you take a key back: a game asks your server once, when it starts, so a bad connection never throws somebody out. Saves, Test and server invitations stay where they are.
- **When itch.io says no,** the game locks at the next look, on whichever PC that account is signed in, at the latest after about ten minutes with the launcher open. When itch.io doesn't answer, whoever was let in before can go on for a day.
- **Limits and Block in Manage** count here too. What you switch off belongs to that PC and to the itch.io account that is signed in there at that moment, and it goes along wherever the account signs in next. It is about one game: the others the player bought stay open, also on a new PC. Somebody else who signs in on that PC later finds the game switched off there, but not on their own PC. To switch it on again, change it on the PC where the player is signed in now. If they signed out, the PC where they did works too, as long as nobody else is signed in there and you changed nothing there for somebody else.
- **Each game needs a page and a number of its own.** `launcher.py` refuses a number another game has already, because one purchase would open both.
- **Refunds** happen on itch.io. What you promise in `brand.json` is shown beside the button, so keep it the same as on your page.
- `LIBRARY_SALES=paused` takes the Buy button away, and whoever owns the game still gets in. Your page on itch.io goes on selling until you stop it there.
- **After somebody bought it there, keep the page, its number and `LIBRARY_ITCH_CLIENT`.** Without them nobody can ask itch.io any more, and those players are locked out a day later. Without the setting the game isn't sold through Stripe instead, so nobody pays twice. `service.py check` says so.
- What is kept: a fingerprint of the itch.io account number and of the sign-in, on your server. "Disconnect" deletes the sign-in at once, also when the player's PC never heard that it had worked. What itch.io said about that account goes a day later, with the next look at itch.io by anybody. Only if you switched something off for the account, its fingerprint stays with what is off, the name you gave that player in Manage and the fingerprint of the PC, until you switch it on again. The sign-in itself is kept on the player's PC only, locked by Windows. Your server uses it to ask itch.io and doesn't keep it. Nothing else from itch.io: no name, no mail address, no payment. itch.io shows the player exactly what they agree to.
- The launcher for friends in your private network (`--invited`) has no itch.io in it.

**Not tried with a real itch.io page yet.** The tests use a pretend one, built after [what itch.io writes about signing in](https://itch.io/docs/api/oauth) and [about who owns a game](https://itch.io/docs/api/serverside).

## Five rights that never grant each other
| Right | Who gives it | Where |
|---|---|---|
| Bought Official | Stripe says it is paid, or itch.io says it is theirs | `library.sqlite` |
| Free Official copy | the owner, a code for one PC | `library.sqlite` |
| Test | the owner, a code for one PC | `library.sqlite` |
| The dedicated server | the owner, a code for each person | `people.sqlite` |
| A private game | the host, an invite code that ends with the game | nowhere. It never comes here |

## Dedicated servers for games
`launcher.py keeper` makes a folder for a game's server: `keeper.py`, its settings and its key. Copy it to Unraid, an AMP instance or any PC, and start `python3 keeper.py` there. **One folder for each game**, so each has its own program, ports, settings, saves, backups and log. It updates itself, waits for the players first, copies the saves, starts again after a crash, and gives up after four crashes in a quarter of an hour. Memory and processor limits are set in AMP or Docker.

A Windows server on Linux runs through Wine. The port for playing has to be open in the router, and players only ever see the server's name: `launcher.py server --name "Long Pond" --address play.example.com:7777 --asking play.example.com:7778`.
