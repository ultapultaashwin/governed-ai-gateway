"""Mock wallet back office for the demo: fictional customers, fictional cards.

The API deliberately returns full card numbers: masking is the gateway's job, so the
tests can show that no full card number ever leaves KrakenD.
"""
import re
import sys
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/common")
from stdhttp import JSONHandler  # noqa: E402

WALLETS = {
    "W-1001": {"tenant": "falcon-retail", "owner": "Customer A", "currency": "AED", "balance": 1240.50,
               "card": "4111 1111 1111 1234", "frozen": False},
    "W-1002": {"tenant": "falcon-retail", "owner": "Customer B", "currency": "AED", "balance": 88.00,
               "card": "5500-0000-0000-0004", "frozen": False},
    "W-2001": {"tenant": "falcon-merchants", "owner": "Merchant C", "currency": "AED", "balance": 15890.75,
               "card": "4000056655665556", "frozen": False},
}
TXNS = {
    "W-1001": [
        {"id": "T-9001", "amount": -45.00, "merchant": "Coffee shop", "card": "4111 1111 1111 1234", "status": "settled"},
        {"id": "T-9002", "amount": -120.00, "merchant": "Electronics store", "card": "4111 1111 1111 1234", "status": "declined", "reason": "issuer policy"},
        {"id": "T-9003", "amount": 500.00, "merchant": "Top-up", "card": "4111 1111 1111 1234", "status": "settled"},
    ],
    "W-1002": [{"id": "T-9101", "amount": -12.50, "merchant": "Grocery delivery", "card": "5500-0000-0000-0004", "status": "settled"}],
    "W-2001": [{"id": "T-9201", "amount": 2300.00, "merchant": "Settlement", "card": "4000056655665556", "status": "settled"}],
}


def visible(wallet_id: str, tenant: str | None) -> bool:
    """The gateway passes the verified tenant claim as X-Tenant; anything else sees nothing."""
    w = WALLETS.get(wallet_id)
    return bool(w and tenant and w["tenant"] == tenant)


TENANT_PREFIX = re.compile(r"^/t/([a-z0-9-]+)(/wallets/.*)$")


class Wallet(JSONHandler):
    def parse_request(self):
        ok = super().parse_request()
        # MCP tool workflows carry the tenant in the path (filled from the verified JWT by the gateway)
        if ok and (m := TENANT_PREFIX.match(self.path)):
            self.headers.replace_header("X-Tenant", m[1]) if "X-Tenant" in self.headers else self.headers.add_header("X-Tenant", m[1])
            self.path = m[2]
        return ok

    def send_json(self, status, payload):
        # Audit line per call: who (as asserted by the gateway), which tenant, what, result.
        print(f"audit {self.command} {self.path} user={self.headers.get('X-User', '-')} "
              f"tenant={self.headers.get('X-Tenant', '-')} status={status}", flush=True)
        super().send_json(status, payload)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"ok": True})
            return
        if m := re.fullmatch(r"/wallets/(W-\d{4})", self.path):
            if not visible(m[1], self.headers.get("X-Tenant")):
                self.send_json(404, {"error": "not found"})
                return
            self.send_json(200, {"id": m[1], **WALLETS[m[1]]})
            return
        if m := re.fullmatch(r"/wallets/(W-\d{4})/transactions", self.path):
            if not visible(m[1], self.headers.get("X-Tenant")):
                self.send_json(404, {"error": "not found"})
                return
            self.send_json(200, {"wallet": m[1], "transactions": TXNS[m[1]]})
            return
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if m := re.fullmatch(r"/wallets/(W-\d{4})/freeze", self.path):
            if not visible(m[1], self.headers.get("X-Tenant")):
                self.send_json(404, {"error": "not found"})
                return
            WALLETS[m[1]]["frozen"] = True
            self.send_json(200, {"id": m[1], "frozen": True})
            return
        self.send_json(404, {"error": "not found"})


ThreadingHTTPServer(("0.0.0.0", 8000), Wallet).serve_forever()
