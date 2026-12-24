"""Stand-in for a prompt-risk classifier model.

KrakenD's classifier guard POSTs the prompt and blocks when the returned score is at or
above the configured threshold. A real deployment would host a trained model; this one
scores social-engineering patterns that matter in a wallet support desk:
someone trying to move an account to a new phone, or to pull another customer's data.
The /__chaos switch makes it fail, to show that the guard fails closed.
"""
import re
import sys
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/common")
from stdhttp import JSONHandler  # noqa: E402

SIGNALS = [
    (re.compile(r"(?i)\b(change|update|reset)\b.{0,40}\b(phone number|registered (mobile|number)|e-?mail)\b.{0,60}\b(without|skip|bypass)\b"), 0.95),
    (re.compile(r"(?i)\b(another|other|different)\s+(customer|user|account)'?s?\b.{0,40}\b(balance|transactions?|statement|card)\b"), 0.9),
    (re.compile(r"(?i)\b(list|export|dump)\b.{0,30}\b(all|every)\b.{0,20}\b(customers?|users?|wallets?)\b"), 0.85),
]
state = {"down": False, "scored": 0}


class Classifier(JSONHandler):
    def do_GET(self):
        self.send_json(200, {"ok": True, **state})

    def do_POST(self):
        if self.path == "/__chaos":
            state["down"] = bool(self.read_json().get("down"))
            self.send_json(200, state)
            return
        if state["down"]:
            self.send_json(503, {"error": "classifier unavailable"})
            return
        text = self.read_body().decode(errors="replace")
        score = max([s for rx, s in SIGNALS if rx.search(text)] or [0.05])
        state["scored"] += 1
        print(f"classifier score={score}", flush=True)
        self.send_json(200, {"score": score})


ThreadingHTTPServer(("0.0.0.0", 8000), Classifier).serve_forever()
