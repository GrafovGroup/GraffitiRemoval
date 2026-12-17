#!/usr/bin/env python3
"""Build and preview the standalone GraffitiRemoval.ca working copy with Python 3.9+."""
import argparse
import html
import json
from pathlib import Path
import re
import shutil
import tempfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

HOME = Path(__file__).resolve().parent
TOKEN = re.compile(r'\{\{([a-zA-Z_0-9]+)\}\}')


def substitute(template, fields):
    return TOKEN.sub(lambda m: fields[m[1]], template)


def build(output):
    if output.exists():
        raise SystemExit('Choose a fresh export folder. Existing files are never overwritten.')
    if output.resolve().is_relative_to((HOME / 'public').resolve()):
        raise SystemExit('Do not export inside public/.')
    templates = {f.relative_to(HOME / 'templates').with_suffix('').as_posix(): f.read_text(encoding='utf8')
                 for f in (HOME / 'templates').rglob('*.html')}
    menus = {f.stem: json.dumps(json.loads(f.read_text(encoding='utf8')), ensure_ascii=False,
                                separators=(',', ':')).replace('<', r'\u003c')
             for f in (HOME / 'templates').glob('*-menu.json')}
    shutil.copytree(HOME / 'public', output)
    count = 0
    for spec in sorted((HOME / 'pages').rglob('page.json')):
        folder = spec.parent
        page = json.loads(spec.read_text(encoding='utf8'))
        fields = {k: html.escape(v) for k, v in page['values'].items()}
        components = {slot: substitute(templates[name], fields)
                      for slot, name in page['components'].items()}
        entities = json.loads((folder / 'schema.json').read_text(encoding='utf8'))
        for i, entity in enumerate(entities):
            components[f'entity{i}'] = ('<script type="application/ld+json">' +
                                        json.dumps(entity, ensure_ascii=False, separators=(',', ':'))
                                        .replace('<', r'\u003c') + '</script>')
        body = substitute((folder / 'body.html').read_text(encoding='utf8'), components)
        head = (folder / 'head.html').read_text(encoding='utf8')
        result = substitute(templates['layout'], dict(language=page['language'], head=head,
                                                       body=body, menu=menus[page['menu']]))
        target = output / folder.relative_to(HOME / 'pages') / 'index.html'
        if page.get('status') == 404:
            target = output / ('fr/404.html' if folder.name == 'fr' else '404.html')
        if target.exists():
            raise ValueError(f'Page collides with an existing file: {target}')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(result.encode('utf8'))
        count += page.get('status') != 404
    print(f'Built {count} page paths plus error pages in {output}', flush=True)


class Server(ThreadingHTTPServer):
    request_queue_size = 256
    daemon_threads = True


def serve(root, port):
    root = root.resolve()
    if not (root / 'index.html').is_file():
        raise SystemExit('Build the site first.')
    redirects = json.loads((root / 'redirects.json').read_text(encoding='utf8'))

    class Handler(SimpleHTTPRequestHandler):
        disable_nagle_algorithm = True
        protocol_version = 'HTTP/1.1'
        extensions_map = {
            **SimpleHTTPRequestHandler.extensions_map,
            '.woff2': 'font/woff2', '.webp': 'image/webp', '.svg': 'image/svg+xml',
            '.js': 'text/javascript', '.webmanifest': 'application/manifest+json',
            '.avif': 'image/avif', '.ico': 'image/x-icon', '.html': 'text/html; charset=utf-8'
        }

        def __init__(self, *args):
            super().__init__(*args, directory=str(root))

        def log_message(self, *args):
            pass  # Discard visitor URLs including form presets.

        def end_headers(self):
            self.send_header('X-Robots-Tag', 'noindex, nofollow')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Cache-Control', 'no-cache')
            super().end_headers()

        def redirect(self, code, destination, query):
            if (not destination.startswith('/') or destination.startswith('//')
                    or '\\' in destination or any(ord(ch) < 32 for ch in destination)):
                self.send_error(400)
                return
            if query and '?' not in destination:
                base, sep, frag = destination.partition('#')
                destination = base + '?' + query + sep + frag
            self.send_response(code)
            self.send_header('Location', destination)
            self.send_header('Content-Length', '0')
            self.end_headers()

        def send_head(self):
            u = urlsplit(self.path)
            decoded = unquote(u.path)
            if (u.netloc or u.scheme or '..' in decoded.split('/') or '\\' in decoded
                    or any(ord(c) < 32 for c in decoded)):
                self.send_error(400)
                return
            path = Path(self.translate_path(u.path))
            if not path.resolve().is_relative_to(root):
                self.send_error(403)
                return
            if u.path in redirects:
                return self.redirect(*redirects[u.path], u.query)
            if (u.path == '/index.html' or not path.exists()
                    or (path.is_dir() and not (path / 'index.html').is_file())):
                missing = root / ('fr/404.html' if u.path.startswith('/fr/') else '404.html')
                self.send_response(404)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(missing.stat().st_size))
                self.end_headers()
                return missing.open('rb')
            if path.is_dir():
                if u.path != '/' and u.path.endswith('/'):
                    return self.redirect(308, u.path.rstrip('/'), u.query)
                self.path = u.path.rstrip('/') + '/index.html'
            return super().send_head()

        def do_POST(self):
            self.send_error(405, 'Offline preview. No data is accepted.')

        def handle(self):
            try:
                super().handle()
            except (ConnectionResetError, BrokenPipeError):
                pass

    with Server(('127.0.0.1', port), Handler) as server:
        print(f'Preview at http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'serve', 'preview'))
    parser.add_argument('folder', nargs='?', type=Path, default=HOME / 'dist')
    parser.add_argument('--port', type=int, default=8797)
    args = parser.parse_args()
    if args.action == 'build':
        build(args.folder)
    elif args.action == 'serve':
        serve(args.folder, args.port)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'export'
            build(directory)
            serve(directory, args.port)
