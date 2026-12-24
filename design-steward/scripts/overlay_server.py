#!/usr/bin/env python3
"""Serve the page scripts on 127.0.0.1 so a browser can load them by address.

Loading by address costs a few hundred characters of context; passing the
overlay's contents through a browser tool costs about 40,000.

Serves two fixed files, read-only, and nothing else. Stops by itself.

    python overlay_server.py [--minutes 120]

Prints one JSON line: {"overlay": "<javascript>", "measure": "<javascript>"}.
Evaluate either string in the page. It returns "loaded", "blocked" or "timeout".
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading

HERE = Path(__file__).resolve().parent
FILES = {'/overlay.js': 'critic-overlay.min.js', '/measure.js': 'measure.js'}
LOADER = ("new Promise(function(done){var s=document.createElement('script');s.src=%s;"
          "s.onload=function(){s.remove();done(window.%s?'loaded':'blocked')};"
          "s.onerror=function(){s.remove();done('blocked')};"
          "document.documentElement.appendChild(s);setTimeout(function(){done('timeout')},15000)})")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body=b''):
        self.send_response(code)
        self.send_header('Content-Type', 'text/javascript; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        # Let a page being reviewed load the file from this machine.
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Cross-Origin-Resource-Policy', 'cross-origin')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.reply(204)

    def do_GET(self):
        name = FILES.get(self.path)
        self.reply(200, (HERE / name).read_bytes()) if name else self.reply(404)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--minutes', type=float, default=120)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    base = f'http://127.0.0.1:{server.server_port}'
    print(json.dumps({'overlay': LOADER % (json.dumps(base + '/overlay.js'), '__CRITIC__'),
                      'measure': LOADER % (json.dumps(base + '/measure.js'), '__DS_MEASURE__')}), flush=True)
    timer = threading.Timer(args.minutes * 60, server.shutdown)
    timer.daemon = True
    timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
