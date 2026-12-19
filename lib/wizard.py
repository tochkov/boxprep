"""A one-use form on loopback. Installation and sign-in stay in the terminal."""

import json
import os
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from .recipes import CATALOG, MAX_BYTES, ROOT, validate


def page(mode="file"):
    data = json.dumps(dict(CATALOG, mode=mode)).replace("<", "\\u003c")
    return (ROOT / "web/index.html").read_text().replace("/*CATALOG*/null", data)


class Form(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # The secret URL must stay out of request logs.

    def send(self, code, message, kind="text/plain"):
        body = message.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        return self.headers.get("Host") == self.server.host and self.path == self.server.path

    def do_GET(self):
        if not self.authorized():
            return self.send(404, "Unknown setup link.")
        self.send(200, page(self.server.mode), "text/html")

    def do_POST(self):
        if (
            not self.authorized()
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send(403, "Use the link printed by Boxprep.")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BYTES:
                raise ValueError("Invalid recipe size.")
            recipe = validate(json.loads(self.rfile.read(size).decode()))
        except (ValueError, RecursionError) as err:
            return self.send(400, str(err))
        self.send(200, "Ready")
        self.server.recipe = recipe


def choose(dry_run=False, *, vm=None):
    with HTTPServer(("127.0.0.1", 0), Form) as server:
        port = server.server_port
        server.host = f"127.0.0.1:{port}"
        server.path = "/" + secrets.token_urlsafe(24)
        server.mode = f"vm/{vm}" if vm else ("preview" if dry_run else "install")
        server.recipe = None
        server.timeout = 1
        url = f"http://{server.host}{server.path}"
        print("Open this private setup link within 15 minutes:", url, flush=True)
        if os.environ.get("SSH_CONNECTION") or not (
            os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
        ):
            print(
                f"From another computer, first run: ssh -N -L {port}:127.0.0.1:{port} user@your-server",
                flush=True,
            )
        else:
            webbrowser.open(url)
        deadline = time.monotonic() + 900
        while server.recipe is None:
            if time.monotonic() >= deadline:
                raise ValueError("Link expired. Run boxprep setup again.")
            server.handle_request()
        return server.recipe
