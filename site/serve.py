"""Local preview with Cloudflare-style extensionless URLs and no SPA fallback."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
from urllib.parse import unquote, urlsplit

DIST = Path(__file__).resolve().parent / "dist"


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        translated = Path(super().translate_path(path))
        if not translated.exists() and not translated.suffix:
            candidate = translated.with_suffix('.html')
            if candidate.exists():
                return str(candidate)
        return str(translated)

    def list_directory(self, path):
        self.send_error(404)
        return None

    def _preflight(self):
        route = urlsplit(self.path)
        qs = '?' + route.query if route.query else ''
        if route.path in {'/_headers', '/_redirects'}:
            self.send_error(404)
            return True
        if route.path in {'/index', '/index/', '/index.html'}:
            self.send_response(301)
            self.send_header('Location', '/' + qs)
            self.end_headers()
            return True
        if route.path != '/' and (route.path.endswith('/') or route.path.endswith('.html')):
            canonical_path = route.path.removesuffix('/').removesuffix('.html')
            if canonical_path not in {'', '/404', '/index'} and (DIST / (unquote(canonical_path).lstrip('/') + '.html')).is_file():
                self.send_response(301)
                self.send_header('Location', canonical_path + qs)
                self.end_headers()
                return True
        translated = Path(self.translate_path(self.path))
        if translated.is_dir() and not (translated / 'index.html').is_file():
            self.send_error(404)
            return True
        return False

    def do_GET(self):
        if self._preflight():
            return
        super().do_GET()

    def do_HEAD(self):
        if self._preflight():
            return
        super().do_HEAD()

    def send_error(self, code, message=None, explain=None):
        if code == 404 and (DIST / '404.html').exists():
            body = (DIST / '404.html').read_bytes()
            self.send_response(404)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)
        else:
            super().send_error(code, message, explain)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=4173)
    args = parser.parse_args()
    if not (DIST / 'index.html').exists():
        raise SystemExit('Build first: python3 site/build.py')
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=str(DIST)))
    print(f'Local preview: http://127.0.0.1:{args.port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
