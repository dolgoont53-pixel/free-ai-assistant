"""Loopback-only chat UI. Browser state is sent per turn, with no transcript on the server."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time
import webbrowser
import shutil

from . import assistant, lite

ROOT = Path(__file__).resolve().parent
SLOT = threading.Lock()
MAX_REQUEST = 42_000_000


def static_files(edition):
    """Keep the HTTP paths stable and expose only the selected interface."""
    return {
        "/": (f"ui/{edition}/index.html", "text/html"),
        "/app.css": (f"ui/{edition}/app.css", "text/css"),
        "/app.js": (f"ui/{edition}/app.js", "text/javascript"),
        "/voice.js": ("voice/voice.js", "text/javascript"),
        "/voice/capture.js": ("voice/capture.js", "text/javascript"),
        "/voice/speech-worker.js": ("voice/speech-worker.js", "text/javascript"),
        "/voice/en-us-0.15.tar.gz": ("voice/en-us-0.15.tar.gz", "application/octet-stream"),
    }


class App(BaseHTTPRequestHandler):
    browser_lite = False
    files = static_files("desktop")

    def log_message(self, *args):
        pass

    def _allowed(self):
        host = "127.0.0.1:%s" % self.server.server_port
        origin = self.headers.get("Origin")
        if self.command == "GET" and self.path == "/" and self.headers.get("Sec-Fetch-Mode") == "navigate":
            return self.headers.get("Host") == host
        return (self.headers.get("Host") == host and origin in (None, "http://" + host)
                and self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin"))

    def _headers(self, content_type, size=None):
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if size is not None:
            self.send_header("Content-Length", str(size))
        self.send_header("X-Content-Type-Options", "nosniff")
        scripts = "script-src 'self' 'wasm-unsafe-eval'; " if self.path == "/voice/speech-worker.js" else ""
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src data:; media-src blob:; "
                         "worker-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; " + scripts)
        self.send_header("Permissions-Policy", "microphone=(self), camera=()")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()

    def do_GET(self):
        if not self._allowed():
            return self.send_error(403)
        self.server.last_active = time.monotonic()
        if self.path in self.files:
            filename, mime = self.files[self.path]
            path = ROOT / filename
            if not path.is_file():
                return self.send_error(404)
            self._headers(mime, path.stat().st_size)
            try:
                with path.open("rb") as handle:
                    shutil.copyfileobj(handle, self.wfile, 128 * 1024)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        elif self.browser_lite and self.path == "/lite-ping":
            self._headers("text/plain",0)
        elif self.browser_lite and self.path == "/info":
            self._headers("application/json")
            self.wfile.write(json.dumps(lite.info()).encode())
        elif self.path == "/info":
            self._headers("application/json")
            self.wfile.write(json.dumps({"model": assistant.MODEL, "deepModel": assistant.DEEP_MODEL, "search":
                "SearXNG" if os.getenv("SEARXNG_URL") else "Wikipedia"}).encode())
        else:
            self.send_error(404)

    def emit(self, event, data):
        self.wfile.write((json.dumps([event, data], ensure_ascii=False) + "\n").encode())
        self.wfile.flush()

    def do_POST(self):
        if self.browser_lite and self.path != "/chat":
            return self.send_error(403)
        if (not self._allowed() or self.path != "/chat" or self.headers.get("X-Local-Chat") != "1"
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or len(length) > 9 or not 0 < int(length) <= MAX_REQUEST:
            return self.send_error(413)
        data = self.rfile.read(int(length))
        self.server.last_active = time.monotonic()
        self._headers("application/x-ndjson")
        if not SLOT.acquire(blocking=False):
            return self.emit("error", "Another answer is finishing. Try again in a moment.")
        try:
            body = json.loads(data)
            if self.browser_lite and (body.get("online") or body.get("deep")):
                raise ValueError("Browser Lite supports small local models only. Open the desktop app for advanced modes.")
            sources = body.get("sources", [])
            measurements=assistant.project.measure(sources)
            if body.get("action")=="measure":
                return self.emit("done",measurements)
            answer, new_sources = assistant.respond(
                body["prompt"], body.get("history", [])[-40:], sources, body.get("image"),
                body.get("note", ""), body.get("deep", False), self.emit, body.get("preferred"), body.get("coding") is True,
                lite=self.browser_lite)
            if new_sources is not sources:
                self.emit("sources", new_sources)
            self.emit("done", answer)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            try:
                self.emit("error", str(exc))
            except OSError:
                pass
        finally:
            self.server.last_active = time.monotonic()
            SLOT.release()


class LiteApp(App):
    browser_lite = True
    files = static_files("lite")


def serve():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--idle", type=int, default=0, help="Optional idle timeout in seconds")
    args = parser.parse_args()
    # Start the UI only. No model is loaded just by opening this page.
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), LiteApp)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), LiteApp)
    url = "http://127.0.0.1:%s/" % server.server_port
    print(f"\n  Browser Lite   {url}\n  Keep this window open. Press Ctrl+C to stop.\n", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    if args.idle:
        server.last_active = time.monotonic()
        def idle_shutdown():
            while True:
                time.sleep(15)
                if not SLOT.locked() and time.monotonic() - server.last_active >= args.idle:
                    server.shutdown()
                    return
        threading.Thread(target=idle_shutdown, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
