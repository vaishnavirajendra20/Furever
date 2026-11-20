"""Serve the prebuilt SPA and proxy /api to loopback, including SSE streams."""

from __future__ import annotations

import argparse
import http.client
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}


def handler_for(web: Path, backend_port: int, instance: str):
    class Gateway(SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(web), **kwargs)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/__furever_instance":
                data = json.dumps({"instance": instance, "kind": "frontend"}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if path == "/api" or path.startswith("/api/"):
                self.proxy()
                return
            # The resolved-path check retains SimpleHTTPRequestHandler traversal safety.
            candidate = Path(self.translate_path(path))
            try:
                candidate.resolve().relative_to(web.resolve())
            except ValueError:
                self.send_error(403)
                return
            if (
                not candidate.exists()
                and not path.startswith("/assets/")
                and not Path(path).suffix
            ):
                self.path = "/index.html"
            super().do_GET()

        def do_HEAD(self):
            if urlsplit(self.path).path.startswith("/api/"):
                self.proxy()
            else:
                super().do_HEAD()

        def do_POST(self):
            self.proxy()

        def do_PATCH(self):
            self.proxy()

        def do_PUT(self):
            self.proxy()

        def do_DELETE(self):
            self.proxy()

        def do_OPTIONS(self):
            self.proxy()

        def proxy(self):
            path = urlsplit(self.path).path
            if not (path == "/api" or path.startswith("/api/")):
                self.send_error(404)
                return
            connection = http.client.HTTPConnection(
                "127.0.0.1", backend_port, timeout=300
            )
            headers_sent = False
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > 20 * 1024 * 1024:
                    self.send_error(413)
                    return
                body = self.rfile.read(length) if length else None
                headers = {
                    k: v
                    for k, v in self.headers.items()
                    if k.lower() not in HOP
                    and k.lower() not in ("host", "accept-encoding")
                }
                headers["Host"] = "127.0.0.1:" + str(backend_port)
                connection.request(
                    self.command, self.path[4:] or "/", body=body, headers=headers
                )
                upstream = connection.getresponse()
                self.send_response(upstream.status, upstream.reason)
                for k, v in upstream.getheaders():
                    if k.lower() not in HOP and k.lower() != "server":
                        self.send_header(k, v)
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                headers_sent = True
                if self.command != "HEAD":
                    while True:
                        chunk = upstream.read1(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        self.wfile.flush()
            except (OSError, http.client.HTTPException, ValueError) as exc:
                # If headers already went out, closing the connection is the only safe response.
                if not headers_sent:
                    data = json.dumps(
                        {
                            "detail": {
                                "code": "backend_unavailable",
                                "message": "The Furever backend is not responding. Use Run Furever to start it.",
                            }
                        }
                    ).encode()
                    self.send_response(502)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(data)
                self.close_connection = True
                self.log_error("Proxy error: %s", exc)
            finally:
                connection.close()

    return Gateway


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--web", type=Path, required=True)
    p.add_argument("--instance", required=True)
    p.add_argument("--port", type=int, default=5173)
    p.add_argument("--backend-port", type=int, default=8000)
    a = p.parse_args()
    if not (a.web / "index.html").is_file():
        raise SystemExit("Prebuilt website is missing; extract the whole ZIP again.")
    server = ThreadingHTTPServer(
        ("127.0.0.1", a.port), handler_for(a.web, a.backend_port, a.instance)
    )
    server.daemon_threads = True
    print("Furever website ready on http://127.0.0.1:" + str(a.port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
