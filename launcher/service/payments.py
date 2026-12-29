"""How somebody pays. The library asks one of these and never believes the browser, the launcher or the price they name.

Stripe    the real thing, or its test mode. The key stays on the server
Practice  no internet, no money: for building a game and for the tests

Another provider needs the same four: create(order, title, amount, currency), read(session), expire(session) and event(env).
"""
import hmac
import json
import re
import secrets
import time
import urllib.parse
import urllib.request

DONE = ("checkout.session.completed", "checkout.session.expired", "checkout.session.async_payment_succeeded")


class Refused(Exception):
    """The library answers this with "no" and says nothing more."""


def require(right):
    if not right:
        raise Refused()


class Stripe:
    practice = False

    def __init__(self, key, signing, back, api="https://api.stripe.com/v1/checkout/sessions"):
        self.key, self.signing, self.back, self.api = key, signing, back, api
        self.practice = key.startswith("rk_test_")
        self.live = key.startswith("rk_live_")  # everything they send says which of the two it is, and it has to be this one

    def event(self, env):
        """A notification, once its signature is right. Even then it only says where to look."""
        length = int(env["CONTENT_LENGTH"])
        require(0 < length <= 512 * 1024)
        data = env["wsgi.input"].read(length)
        parts = [one.strip().partition("=") for one in env.get("HTTP_STRIPE_SIGNATURE", "").split(",")]
        stamp = next((value for name, _, value in parts if name == "t"), "")
        require(re.fullmatch(r"\d{1,12}", stamp) and abs(time.time() - int(stamp)) <= 300)
        right = hmac.new(self.signing.encode(), stamp.encode() + b"." + data, "sha256").hexdigest()
        require(any(name == "v1" and hmac.compare_digest(right.encode(), value.encode()) for name, _, value in parts))
        event = json.loads(data)
        require(event["livemode"] is self.live)
        return event

    def ask(self, path, form=None, once=None):
        headers = {"Authorization": "Bearer " + self.key}
        if once:
            headers["Idempotency-Key"] = once  # asked twice, it is still one checkout
        body = None if form is None else urllib.parse.urlencode(form).encode()
        with urllib.request.urlopen(urllib.request.Request(self.api + path, data=body, headers=headers), timeout=12) as reply:
            return json.load(reply)

    def create(self, order, title, amount, currency):
        return self.ask("", {
            "mode": "payment", "allowed_payment_method_types[0]": "card",
            "success_url": self.back + "?checkout=finished", "cancel_url": self.back + "?checkout=cancelled",
            "client_reference_id": order["id"], "metadata[game]": order["game"],
            "payment_intent_data[metadata][order]": order["id"],
            "line_items[0][quantity]": 1,
            "line_items[0][price_data][currency]": currency,
            "line_items[0][price_data][unit_amount]": amount,
            "line_items[0][price_data][product_data][name]": title,
        }, order["id"])

    def read(self, session):
        require(re.fullmatch(r"cs_[A-Za-z0-9_]+", session))
        return self.ask("/" + session + "?expand[]=payment_intent.latest_charge")

    def expire(self, session):
        """Closes a checkout nobody has paid yet. It says no when that is too late."""
        require(re.fullmatch(r"cs_[A-Za-z0-9_]+", session))
        return self.ask("/" + session + "/expire", {})


class Practice(Stripe):
    """Behaves like the real one, with buttons for a test to press: pay, refund, dispute, expire. Sends its notifications signed."""
    practice = True

    def __init__(self, back="http://127.0.0.1/"):
        super().__init__("", secrets.token_hex(32), back)
        self.sessions, self.practice, self.lose_answer = {}, True, False

    def create(self, order, title, amount, currency):
        found = next((one for one in self.sessions.values() if one["client_reference_id"] == order["id"]), None)
        if not found:
            name = "cs_practice_" + secrets.token_hex(8)
            found = self.sessions[name] = dict(id=name, status="open", livemode=self.live, payment_status="unpaid", mode="payment", amount_total=amount, currency=currency,
                                               client_reference_id=order["id"], metadata={"game": order["game"]}, url="https://checkout.invalid/" + name)
        if self.lose_answer:
            self.lose_answer = False
            raise OSError("the answer got lost")
        return dict(found)

    def read(self, session):
        require(session in self.sessions)
        return json.loads(json.dumps(self.sessions[session]))

    def pay(self, session, **changes):
        one = self.sessions[session]
        charge = dict(id="ch_" + secrets.token_hex(8), amount=one["amount_total"], currency=one["currency"], livemode=self.live, paid=True, captured=True, amount_captured=one["amount_total"], amount_refunded=0, disputed=False)
        one.update(status="complete", payment_status="paid", payment_intent={"latest_charge": charge}, **changes)
        return self.note("checkout.session.completed", one)

    def expire(self, session):
        if self.sessions[session]["status"] != "open":
            raise OSError("only an open checkout can be closed")
        self.sessions[session]["status"] = "expired"
        return self.note("checkout.session.expired", self.sessions[session])

    def refund(self, session):
        charge = self.sessions[session]["payment_intent"]["latest_charge"]
        charge["amount_refunded"] = charge["amount"]
        return self.note("charge.refunded", {**charge, "metadata": {"order": self.sessions[session]["client_reference_id"]}})

    def dispute(self, session):
        charge = self.sessions[session]["payment_intent"]["latest_charge"]
        charge["disputed"] = True
        return self.note("charge.dispute.created", {"id": "dp_" + secrets.token_hex(4), "charge": charge["id"]})

    def note(self, what, about, when=None, signing=None):
        """(body, signature) of a notification, as the provider would send it."""
        body, stamp = json.dumps({"type": what, "livemode": self.live, "data": {"object": about}}).encode(), str(int(time.time() if when is None else when))
        return body, f"t={stamp},v1=" + hmac.new((signing or self.signing).encode(), stamp.encode() + b"." + body, "sha256").hexdigest()
