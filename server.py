"""Serves the BoloTicket kiosk. Standard library only, no keys, no .env needed."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent / "public"
PORT = int(os.environ.get("PORT", "3000"))


class KioskHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mp3": "audio/mpeg",
        ".svg": "image/svg+xml",
    }

    def do_GET(self):
        if self.path == "/health":
            body = json.dumps({"ok": True, "app": "BoloTicket"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Permissions-Policy", "microphone=(self)")
        if not self.path.startswith("/audio/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    handler = partial(KioskHandler, directory=str(PUBLIC))
    with ThreadingHTTPServer(("0.0.0.0", PORT), handler) as server:
        print(f"BoloTicket is running on http://localhost:{PORT}", flush=True)
        server.serve_forever()
