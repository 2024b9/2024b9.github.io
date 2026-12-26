"""Serve only the generated site. Refresh the page after saving Markdown."""

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

from build import ROOT, build


def inputs():
    return {
        path: (path.stat().st_mtime_ns, path.stat().st_size)
        for folder in ("content", "templates", "images", "public")
        for path in (ROOT / folder).rglob("*")
        if path.is_file() and not path.name.startswith(".")
    }


class Preview(SimpleHTTPRequestHandler):
    lock = Lock()
    last_build = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "_site"), **kwargs)

    def send_head(self):
        path = self.path.partition("?")[0]
        if path.endswith(("/", ".html", "/notes.js")):
            with self.lock:
                try:
                    changed = inputs()
                    if changed != Preview.last_build:
                        build()
                        Preview.last_build = changed
                except Exception as error:
                    print(error, flush=True)
                    self.send_error(500, "Build failed", explain=str(error))
                    return None
        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4175)
    port = parser.parse_args().port
    with ThreadingHTTPServer(("127.0.0.1", port), Preview) as server:
        print(f"Local preview at http://127.0.0.1:{port}/notes/", flush=True)
        server.serve_forever()
