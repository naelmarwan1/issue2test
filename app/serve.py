"""Serve the todo app with a chosen set of defects switched on.

    python -m app.serve --port 8000                  # fixed build
    python -m app.serve --port 8001 --bug no-trim    # build with one defect
"""

from __future__ import annotations

import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
KNOWN_BUGS = {
    "no-trim",
    "allow-empty",
    "plural",
    "count-completed",
    "clear-removes-active",
    "toggle-all-one-way",
    "escape-saves",
    "edit-empty-keeps",
    "active-filter-shows-all",
    "no-persist",
}


class _Handler(SimpleHTTPRequestHandler):
    bugs: tuple[str, ...] = ()

    def do_GET(self):  # noqa: N802 (http.server naming)
        if self.path.split("?")[0] == "/bugs.js":
            body = f"window.BUGS = {json.dumps(list(self.bugs))};\n".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def serve(bugs: list[str] | tuple[str, ...] = (), port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    """Start the app on a background thread. Returns (server, base_url); call server.shutdown() when done."""
    unknown = set(bugs) - KNOWN_BUGS
    if unknown:
        raise ValueError(f"unknown bug ids: {sorted(unknown)}")
    handler = type("Handler", (_Handler,), {"bugs": tuple(bugs)})
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(handler, directory=str(APP_DIR)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--bug", action="append", default=[], choices=sorted(KNOWN_BUGS))
    args = parser.parse_args()
    server, url = serve(args.bug, args.port)
    print(f"serving {url} with bugs={args.bug or 'none'} (Ctrl-C to stop)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
