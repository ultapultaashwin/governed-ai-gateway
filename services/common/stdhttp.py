"""Tiny stdlib HTTP helpers shared by the demo services (no third-party packages)."""
import json
from http.server import BaseHTTPRequestHandler


class JSONHandler(BaseHTTPRequestHandler):
    server_version = "demo/1.0"

    def read_body(self) -> bytes:
        if "Content-Length" in self.headers:
            return self.rfile.read(int(self.headers["Content-Length"]))
        # KrakenD forwards request bodies with chunked transfer encoding.
        data = b""
        while (size := int(self.rfile.readline().strip() or b"0", 16)) > 0:
            data += self.rfile.read(size)
            self.rfile.readline()
        self.rfile.readline()
        return data

    def read_json(self):
        raw = self.read_body()
        return json.loads(raw) if raw else {}

    def send_json(self, status: int, payload) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep container logs for our own lines only
        pass
