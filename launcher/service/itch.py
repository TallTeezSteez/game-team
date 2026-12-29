"""Games that are sold on itch.io. The library asks itch.io itself whether somebody owns one, and believes nobody else.

The player signs in on itch.io in their own browser. What comes back lets this server see who they are and whether they own your games there, and nothing
else: no password, no mail address, no payment. It needs no key of yours. The player's launcher keeps the sign-in, this server only its fingerprint.
Off until LIBRARY_ITCH_CLIENT is set. https://itch.io/docs/api/oauth and https://itch.io/docs/api/serverside say how itch.io wants it.
"""
import hashlib
import http.client
import json
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ALLOWED = {"profile:me", "game:view:ownership"}
TOKEN, WAIT, ALL = re.compile("[!-~]{1,1024}"), 5, 8  # seconds for one question, and until no new one about a game begins. The launcher waits 25 for everything


class Rejected(Exception):
    """itch.io doesn't take this sign-in."""


class Unavailable(Exception):
    """itch.io didn't answer, or not in a way that says yes or no."""


class Still(urllib.request.HTTPRedirectHandler):
    """A sign-in never travels on to another address."""

    def redirect_request(self, *_, **__):
        return None


class Itch:
    def __init__(self, client, api="https://api.itch.io/"):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", client):
            raise ValueError("LIBRARY_ITCH_CLIENT is the client ID of your application on itch.io, letters and digits only")
        self.client, self.api, self.opener = client, api, urllib.request.build_opener(Still())

    def ask(self, path, token=None, form=None):
        headers = {"Accept": "application/json", "User-Agent": "game-library", **({"Authorization": "Bearer " + token} if token else {})}
        body = urllib.parse.urlencode(form).encode() if form else None
        try:
            with self.opener.open(urllib.request.Request(self.api + path, data=body, headers=headers), timeout=WAIT) as reply:
                found = json.loads(reply.read(65536))
        except urllib.error.HTTPError as problem:
            problem.close()
            raise (Rejected if problem.code in (400, 401, 403) else Unavailable)() from None
        except (OSError, ValueError, http.client.HTTPException):
            raise Unavailable() from None
        if not isinstance(found, dict) or "error" in found or "errors" in found:
            raise Unavailable()
        return found

    def login(self, code, verifier, port):
        """(who it is, as a fingerprint, and their sign-in), for the code that works once and came to the launcher on this port."""
        if not (type(port) is int and 1024 <= port <= 65535 and isinstance(code, str) and TOKEN.fullmatch(code) and isinstance(verifier, str) and re.fullmatch(r"[\w.~-]{43,128}", verifier, re.A)):
            raise Rejected()
        got = self.ask("oauth/token", form={"grant_type": "authorization_code", "client_id": self.client, "redirect_uri": f"http://127.0.0.1:{port}/callback", "code": code, "code_verifier": verifier})
        token = got.get("access_token")
        # Only what was asked for, never more: the player read that on itch.io
        if not (isinstance(token, str) and TOKEN.fullmatch(token) and str(got.get("token_type")).lower() == "bearer" and set(str(got.get("scope")).split()) == ALLOWED):
            raise Rejected()
        user = self.ask("profile", token).get("user")
        number = user.get("id") if isinstance(user, dict) else None
        if type(number) is not int or number < 1:
            raise Unavailable()
        return hashlib.sha256(f"itch:{number}".encode()).hexdigest(), token

    def owns(self, token, number):
        found = self.ask(f"games/{number}/ownership", token)
        if found.get("game_id") != number or type(found.get("owns")) is not bool:
            raise Unavailable()
        return found["owns"]

    def look(self, token, numbers, noes, another):
        """({game: (True or False, turn)} for those itch.io answered, "linked", "denied" or "unavailable"). What it says about one game, or doesn't,
        never hides the others, and their order changes, so a slow one can't keep the same game waiting each time.
        turn: for a yes how many noes had come in when it was asked, for a no its own number among them, taken as soon as it is here."""
        found, refused, end = {}, 0, time.monotonic() + ALL
        for game, number in random.sample(list(numbers.items()), len(numbers)):
            if time.monotonic() > end:
                break
            before = noes()
            try:
                found[game] = (True, before) if self.owns(token, number) else (False, another())
            except Rejected:
                refused += 1
            except Unavailable:
                continue
        return found, "linked" if len(found) == len(numbers) else "denied" if refused == len(numbers) else "unavailable"
