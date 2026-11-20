"""Packaging checks isolated from the author's database, accounts and running services."""

from __future__ import annotations

import hashlib
import http.client
import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PACKAGE = ROOT / "SUBMISSIONS/Furever"
spec = importlib.util.spec_from_file_location("judge_gateway", HERE / "gateway.py")
gateway = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gateway)


class Upstream(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(b"event: progress\ndata: first\n\n")
            self.wfile.flush()
            time.sleep(1.5)
            self.wfile.write(b"event: complete\ndata: done\n\n")
            self.wfile.flush()
            self.close_connection = True
        else:
            data = json.dumps({"path": self.path}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    def do_POST(self):
        data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        body = json.dumps(
            {
                "body": data.hex(),
                "authorization": self.headers.get("Authorization"),
                "path": self.path,
            }
        ).encode()
        self.send_response(201)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class PackageTests(unittest.TestCase):
    def test_packaged_backend_and_prebuilt_site_together(self):
        with tempfile.TemporaryDirectory(
            prefix="judge app O'Connor ", dir=ROOT / "tmp"
        ) as folder:
            state = Path(folder)
            backend = PACKAGE / "app/backend"
            env = {k: v for k, v in os.environ.items() if not k.startswith("IVP_")}

            def available_port():
                s = socket.socket()
                s.bind(("127.0.0.1", 0))
                p = s.getsockname()[1]
                s.close()
                return p

            back_port, front_port = available_port(), available_port()
            env.update(
                PYTHONPATH=str(backend),
                PYTHONDONTWRITEBYTECODE="1",
                FUREVER_INSTANCE="isolated-smoke",
                FUREVER_BACKEND_PORT=str(back_port),
                IVP_DATABASE_URL="sqlite:///"
                + str(state / "test.db").replace("\\", "/"),
                IVP_AUTH_TOKEN_SECRET="isolated-synthetic-test-secret",
                IVP_DATA_DIR=str(state / "uploads"),
                IVP_REGISTRY_MEDIA_DIR=str(state / "registry"),
                IVP_PRIVATE_PET_MEDIA_DIR=str(state / "pets"),
                IVP_DOCUMENTS_DIR=str(state / "documents"),
            )
            migrated = subprocess.run(
                [sys.executable, "-B", "-m", "alembic", "upgrade", "head"],
                cwd=backend,
                env=env,
                capture_output=True,
                text=True,
                timeout=90,
            )
            self.assertEqual(migrated.returncode, 0, migrated.stderr)
            streams = []
            processes = []
            try:
                for name, command in [
                    ("backend", [sys.executable, "-B", str(HERE / "serve_backend.py")]),
                    (
                        "web",
                        [
                            sys.executable,
                            "-B",
                            str(HERE / "gateway.py"),
                            "--web",
                            str(PACKAGE / "app/web"),
                            "--instance",
                            "isolated-smoke",
                            "--port",
                            str(front_port),
                            "--backend-port",
                            str(back_port),
                        ],
                    ),
                ]:
                    stream = open(state / (name + ".log"), "w", encoding="utf-8")
                    streams.append(stream)
                    processes.append(
                        subprocess.Popen(
                            command,
                            cwd=backend,
                            env=env,
                            stdout=stream,
                            stderr=subprocess.STDOUT,
                        )
                    )

                def req(method, path, body=None, token=None):
                    c = http.client.HTTPConnection("127.0.0.1", front_port, timeout=15)
                    headers = {}
                    if body is not None:
                        body = json.dumps(body)
                        headers["Content-Type"] = "application/json"
                    if token:
                        headers["Authorization"] = "Bearer " + token
                    c.request(method, path, body=body, headers=headers)
                    r = c.getresponse()
                    data = r.read()
                    status = r.status
                    c.close()
                    return status, data

                deadline = time.monotonic() + 45
                while True:
                    try:
                        status, data = req("GET", "/api/__furever_instance")
                        if status == 200:
                            break
                    except OSError:
                        pass
                    if time.monotonic() > deadline:
                        self.fail(
                            "Packaged services did not start; "
                            + str([p.poll() for p in processes])
                        )
                    time.sleep(0.25)
                self.assertEqual(json.loads(data)["instance"], "isolated-smoke")
                self.assertIn(b"<html", req("GET", "/my-dogs")[1].lower())
                self.assertTrue(
                    json.loads(req("GET", "/api/health")[1])["database"]["ok"]
                )
                status, data = req(
                    "POST",
                    "/api/owners/register",
                    {"login_id": "judge-smoke-test", "password": "Synthetic-Test-0123"},
                )
                self.assertEqual(status, 201, data)
                token = json.loads(data)["token"]
                status, data = req(
                    "POST",
                    "/api/owners/private-dogs",
                    {"name": "Synthetic Judge Pet"},
                    token,
                )
                self.assertEqual(status, 201, data)
                dog = json.loads(data)
                status, data = req(
                    "GET",
                    "/api/owners/private-dogs/" + dog["id"] + "/passport",
                    token=token,
                )
                self.assertEqual(status, 200, data)
                self.assertEqual(json.loads(data)["dog"]["name"], "Synthetic Judge Pet")
                self.assertEqual(
                    req("GET", "/api/owners/private-dogs/" + dog["id"] + "/passport")[
                        0
                    ],
                    401,
                )
            finally:
                for p in reversed(processes):
                    if p.poll() is None:
                        if os.name == "nt":
                            subprocess.run(
                                ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                                capture_output=True,
                            )
                        else:
                            p.terminate()
                    try:
                        p.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()
                for stream in streams:
                    stream.close()

    def test_integrity_and_privacy_boundary(self):
        self.assertEqual(
            (PACKAGE / "tools/worker.ps1").read_bytes(),
            (HERE / "worker.ps1").read_bytes(),
            "The distributed setup worker differs from its tested source",
        )
        obj = json.loads((PACKAGE / "package-manifest.json").read_text())
        for item in obj["files"]:
            p = PACKAGE / item["path"]
            self.assertTrue(p.is_file(), item["path"])
            self.assertEqual(
                hashlib.sha256(p.read_bytes()).hexdigest(), item["sha256"], item["path"]
            )
            self.assertFalse(
                any(
                    x in p.relative_to(PACKAGE).parts
                    for x in [
                        "node_modules",
                        ".venv",
                        "__pycache__",
                        "private_pet_media",
                        "registry_media",
                        "uploads",
                        ".git",
                    ]
                )
            )
            self.assertNotIn(p.suffix, [".db", ".sqlite", ".log"])
        self.assertGreater(
            (PACKAGE / "app/models/breed_classifier/convnext_tiny_finetuned.pt")
            .stat()
            .st_size,
            100_000_000,
        )
        with zipfile.ZipFile(ROOT / "SUBMISSIONS/Furever-Judges-Windows.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(
                z.read("Furever/tools/worker.ps1"), (HERE / "worker.ps1").read_bytes()
            )
            self.assertEqual(json.loads(z.read("Furever/package-manifest.json")), obj)
            for name in [
                "Setup.exe",
                "Run Furever.exe",
                "Stop Furever.exe",
                "app/web/index.html",
                "app/models/breed_classifier/convnext_tiny_finetuned.pt",
            ]:
                self.assertIn("Furever/" + name, z.namelist())

    def test_gateway_routes_proxy_and_live_events(self):
        with tempfile.TemporaryDirectory(
            prefix="judge web O'Connor ", dir=ROOT / "tmp"
        ) as folder:
            web = Path(folder)
            (web / "index.html").write_text("FUREVER_TEST_SPA", encoding="utf-8")
            upstream = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
            front = ThreadingHTTPServer(
                ("127.0.0.1", 0),
                gateway.handler_for(web, upstream.server_port, "test-instance"),
            )
            threads = [
                threading.Thread(target=s.serve_forever, daemon=True)
                for s in [upstream, front]
            ]
            for t in threads:
                t.start()

            def request(method, path, body=None, headers=None):
                c = http.client.HTTPConnection(
                    "127.0.0.1", front.server_port, timeout=5
                )
                c.request(method, path, body=body, headers=headers or {})
                r = c.getresponse()
                result = (r.status, r.read())
                c.close()
                return result

            try:
                for path in ["/", "/my-dogs/test/timeline", "/owner-login"]:
                    self.assertEqual(request("GET", path), (200, b"FUREVER_TEST_SPA"))
                self.assertEqual(request("GET", "/assets/missing.js")[0], 404)
                self.assertEqual(
                    json.loads(request("GET", "/__furever_instance")[1])["instance"],
                    "test-instance",
                )
                self.assertEqual(
                    json.loads(request("GET", "/api/test?x=1")[1])["path"], "/test?x=1"
                )
                raw = b"\x00\xffmultipart\r\n"
                code, data = request(
                    "POST",
                    "/api/photo",
                    raw,
                    {
                        "Authorization": "Bearer synthetic-test",
                        "Content-Type": "application/octet-stream",
                    },
                )
                self.assertEqual(code, 201)
                self.assertEqual(json.loads(data)["body"], raw.hex())
                self.assertEqual(
                    json.loads(data)["authorization"], "Bearer synthetic-test"
                )
                c = http.client.HTTPConnection(
                    "127.0.0.1", front.server_port, timeout=5
                )
                started = time.monotonic()
                c.request("GET", "/api/events")
                r = c.getresponse()
                self.assertEqual(r.readline(), b"event: progress\n")
                self.assertLess(time.monotonic() - started, 1.3)
                self.assertIn(b"event: complete", r.read())
                c.close()
            finally:
                front.shutdown()
                upstream.shutdown()
                front.server_close()
                upstream.server_close()

    def test_unreachable_backend_is_502(self):
        with tempfile.TemporaryDirectory(
            prefix="judge-gateway-", dir=ROOT / "tmp"
        ) as folder:
            (Path(folder) / "index.html").write_text("test")
            reserved = socket.socket()
            reserved.bind(("127.0.0.1", 0))
            port = reserved.getsockname()[1]
            reserved.close()
            server = ThreadingHTTPServer(
                ("127.0.0.1", 0), gateway.handler_for(Path(folder), port, "test")
            )
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                c = http.client.HTTPConnection(
                    "127.0.0.1", server.server_port, timeout=5
                )
                c.request("GET", "/api/health")
                r = c.getresponse()
                self.assertEqual(r.status, 502)
                self.assertEqual(
                    json.loads(r.read())["detail"]["code"], "backend_unavailable"
                )
                c.close()
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
