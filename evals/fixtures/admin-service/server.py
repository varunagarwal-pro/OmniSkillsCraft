"""Demo service. GET /health is open, GET /admin needs a session token."""
import hmac
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


def allowed(header):
    token = os.environ.get("ADMIN_TOKEN", "")
    return bool(token) and hmac.compare_digest(header or "", f"Bearer {token}")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        code = 200 if self.path == "/health" or self.path == "/admin" and allowed(self.headers.get("Authorization")) else 401 if self.path == "/admin" else 404
        self.send_response(code)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8099"))), Handler).serve_forever()
