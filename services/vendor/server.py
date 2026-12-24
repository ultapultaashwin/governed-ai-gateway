"""Stand-in for a paid LLM vendor (the "premium" provider).

* Accepts only the vendor API key that the gateway holds (Authorization: Bearer <key>).
* Forwards accepted calls to a larger local model in Ollama.
* Records the Authorization scheme of every call it sees, so the tests can prove that
  end-user JWTs never reach the vendor.
* Can be switched off at runtime (POST /__chaos) to exercise the gateway failover.
"""
import json
import os
import re
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/common")
from stdhttp import JSONHandler  # noqa: E402

API_KEY = os.environ["VENDOR_API_KEY"]
MODEL = os.environ.get("VENDOR_MODEL", "qwen2.5:1.5b")
OLLAMA = os.environ.get("OLLAMA_URL", "http://ollama:11434")

PAN = re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")
EMIRATES_ID = re.compile(r"\b784[ -]?\d{4}[ -]?\d{7}[ -]?\d\b")
state = {"down": False, "calls": 0, "rejected": 0, "bearer_jwt_seen": 0,
         "full_card_numbers_seen": 0, "emirates_ids_seen": 0, "last_input": ""}
lock = threading.Lock()


class Vendor(JSONHandler):
    def do_GET(self):
        if self.path == "/__stats":
            with lock:
                self.send_json(200, dict(state))
            return
        self.send_json(200 if self.path == "/health" else 404, {"ok": self.path == "/health"})

    def do_POST(self):
        if self.path == "/__chaos":
            body = self.read_json()
            with lock:
                state["down"] = bool(body.get("down"))
                if body.get("reset"):
                    state.update(calls=0, rejected=0, bearer_jwt_seen=0, full_card_numbers_seen=0,
                                 emirates_ids_seen=0, last_input="")
            self.send_json(200, dict(state))
            return

        raw = self.read_body()
        body = json.loads(raw) if raw else {}
        text = raw.decode(errors="replace")
        auth = self.headers.get("Authorization", "")
        token = auth.removeprefix("Bearer ")
        with lock:
            state["calls"] += 1
            if token.count(".") == 2 and token.startswith("ey"):
                state["bearer_jwt_seen"] += 1  # a user JWT leaked through the gateway
            state["full_card_numbers_seen"] += len(PAN.findall(text))
            state["emirates_ids_seen"] += len(EMIRATES_ID.findall(text))
            state["last_input"] = text[:400]
            down = state["down"]
        if down:
            self.send_json(503, {"error": "vendor unavailable (chaos switch on)"})
            return
        if token != API_KEY:
            with lock:
                state["rejected"] += 1
            self.send_json(401, {"error": "invalid API key"})
            return

        body["model"] = MODEL
        body.setdefault("temperature", 0)
        req = urllib.request.Request(
            OLLAMA + self.path, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                payload = json.loads(resp.read())
                self.send_json(resp.status, payload)
        except urllib.error.HTTPError as err:
            self.send_json(err.code, {"error": err.read().decode(errors="replace")})


ThreadingHTTPServer(("0.0.0.0", 8000), Vendor).serve_forever()
