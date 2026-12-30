"""Desktop process. Bound to the host window through its private input pipe."""
import json
import os
import secrets
import sys
import threading
from http.cookies import SimpleCookie
from http.server import ThreadingHTTPServer

from . import assistant, desktop

SMALL = 'qwen3.5:4b'
LARGE = 'qwen3.5:9b'
COOKIE = 'assistant_local'
SESSION = secrets.token_hex(32)
PULL = threading.Lock()

def inventory(start=False):
    try:
        if start:
            assistant.ensure_ollama()
        with assistant.local_request('/api/tags', timeout=2) as f:
            installed = [m['name'] for m in json.load(f)['models'] if m.get('name') in (SMALL, LARGE)
                         and not m.get('remote_model') and not m.get('remote_host')]
        return dict(running=True, installed=installed)
    except (OSError, ValueError, KeyError, RuntimeError, TypeError):
        return dict(running=False, installed=[])

def choose_model(installed):
    preferred = SMALL
    if preferred not in installed and installed:
        preferred = installed[0]
    assistant.MODEL = os.getenv('OLLAMA_MODEL', preferred)
    assistant.DEEP_MODEL = os.getenv('OLLAMA_DEEP_MODEL', os.getenv('OLLAMA_MODEL', LARGE))

class NativeApp(desktop.App):
    def _allowed(self):
        if not super()._allowed():
            return False
        cookies = SimpleCookie(self.headers.get('Cookie',''))
        return COOKIE in cookies and secrets.compare_digest(cookies[COOKIE].value.encode(), SESSION.encode())

    def reply(self, obj):
        data = json.dumps(obj).encode()
        self._headers('application/json', len(data))
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/models':
            if not self._allowed():
                return self.send_error(403)
            return self.reply(inventory())
        super().do_GET()

    def do_POST(self):
        if self.path not in ('/model-start', '/get-4b', '/get-9b'):
            return super().do_POST()
        if not self._allowed() or self.headers.get('X-Model-Setup') != '1':
            return self.send_error(403)
        if self.path == '/model-start':
            return self.reply(inventory(True))
        self._headers('application/x-ndjson')
        if not PULL.acquire(blocking=False):
            return self.emit('error', 'A download is already in progress.')
        try:
            name = SMALL if self.path == '/get-4b' else LARGE
            with assistant.local_request('/api/pull', {'model':name, 'stream':True}, timeout=180) as stream:
                for line in stream:
                    if not line.strip():
                        continue
                    item = json.loads(line)
                    if item.get('error'):
                        return self.emit('error', str(item['error'])[:240])
                    status = item.get('status','')
                    if status == 'success':
                        return self.emit('done', name)
                    if item.get('total'):
                        percent = min(100, int(100 * item.get('completed',0) / item['total']))
                        status = 'Downloading ' + name + ' · ' + str(percent) + '%'
                    self.emit('progress',status)
            self.emit('error','Download was interrupted. Check your connection and try again.')
        except (ConnectionError, BrokenPipeError):
            pass
        except Exception as exc:
            try:
                self.emit('error',str(exc)[:240])
            except OSError:
                pass
        finally:
            PULL.release()

def run():
    choose_model(inventory()['installed'])
    try:
        server = ThreadingHTTPServer(('127.0.0.1', 18766), NativeApp)
    except OSError:
        server = ThreadingHTTPServer(('127.0.0.1', 0), NativeApp)
    with server:
        print(server.server_port, COOKIE, SESSION, flush=True)
        # If the native app closes or crashes, its input pipe reaches EOF.
        def parent():
            try:
                sys.stdin.buffer.read(1)
            finally:
                server.shutdown()
        threading.Thread(target=parent,daemon=True).start()
        server.serve_forever(poll_interval=0.15)

if __name__ == '__main__':
    run()
