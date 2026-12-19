"""Serve only the static build at the Pages project path during browser tests."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'dist'
PREFIX = '/melbourne-tram-access/'


class PagesHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def send_head(self):
        if not self.path.startswith(PREFIX):
            self.send_error(404)
            return None
        self.path = '/' + self.path[len(PREFIX):]
        return super().send_head()


if __name__ == '__main__':
    if not (ROOT / 'index.html').is_file():
        raise SystemExit('Build the demo first with pnpm build')
    with ThreadingHTTPServer(('127.0.0.1', 4321), PagesHandler) as server:
        server.serve_forever()
