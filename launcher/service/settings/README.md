# The server in Docker

Samples for your own server. Every name in here is made up, and **nothing is on until you fill it in**: without your fingerprint it doesn't start, payments are off, and it only listens to the server itself.

1. Make a private folder on the server, outside every website and game folder. Put your `brand.json` in, an empty folder `data`, and copies of `library.env.example` and `paths.env.example` without the `.example`. Only you and user `10001` may open it: `chown -R 10001:10001 data`.
2. Fill in `paths.env` (where things lie, your server's name, the word from your `brand.json`) and `LIBRARY_OWNER_HASH` in `library.env`.
3. In this folder: `docker compose --env-file /srv/game-library/paths.env up -d --build`. It downloads two free programs and starts both.
4. **Players' door:** point your name at the server, set `LIBRARY_BIND=0.0.0.0` and `LIBRARY_PORT=443`, open port 443 in the router, start again. Caddy gets the certificate by itself. Then open `https://<your name>/library/list.json` from a phone without Wi-Fi.
5. **Your own door:** fill in `LIBRARY_PRIVATE_BIND` and `LIBRARY_PRIVATE_NAME`, and add `--profile owner` before `up`. `docker compose logs owner` shows its address and fingerprint. Your PC learns them once with `launcher.py private`. This door never goes through the router.

| File | What |
|---|---|
| `compose.yaml`, `Dockerfile`, `Caddyfile` | The server, HTTPS in front of it, and the owner's door |
| `compose.tunnel.yaml`, `tunnel.example.yml` | Instead of an open port: a Cloudflare Tunnel, for keys, purchases and the start check. **Not for the downloads:** games are gigabytes, and Cloudflare's free plan isn't made for that |
| `library.env.example`, `paths.env.example` | What you fill in, in your private folder |
| `stripe-webhook.example.json` | What Stripe has to tell your server, for the day you sell |

**Not tried on a real server yet.** The service is tested on every change, and `Caddyfile` ran in front of it once on a test PC: players come through, the owner's key is refused. Docker, the tunnel and a real address are untried. Go through it with a made-up game first.
