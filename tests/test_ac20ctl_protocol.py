"""Protocol tests for the native ac20ctl backend.

These tests start a fake AC20 Bridge on an ephemeral localhost port and drive
the real `tools/ac20ctl.py` as a subprocess. They do not need Archicad.

Run with:
    py -m unittest tests.test_ac20ctl_protocol -v
or:
    py tests\\test_ac20ctl_protocol.py -v
"""

from __future__ import annotations

import json
import socket
import socketserver
import subprocess
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools" / "ac20ctl.py"

WALL_GUID = "11111111-2222-3333-4444-555555555555"
WINDOW_GUID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def _reply(request: dict) -> dict:
    command = request.get("cmd")
    request_id = request.get("id")

    if command == "status":
        return {
            "id": request_id,
            "ok": True,
            "result": {
                "alive": True,
                "addon": "AC20 Bridge",
                "addonVersion": "1.0.0",
                "archicadVersion": 20,
                "release": 0,
                "build": 3012,
                "title": "Test Project - GRAPHISOFT Archicad 20",
                "project": "Test Project",
                "endpoint": "127.0.0.1:19720",
                "mainThread": True,
            },
        }

    if command == "wall":
        return {
            "id": request_id,
            "ok": True,
            "result": {
                "guid": WALL_GUID,
                "x1": request["x1"],
                "y1": request["y1"],
                "x2": request["x2"],
                "y2": request["y2"],
                "length": 4000.0,
                "height": request.get("height", 3000),
                "thickness": request.get("thickness", 200),
            },
        }

    if command == "list":
        return {
            "id": request_id,
            "ok": True,
            "result": {
                "type": request.get("type", "all"),
                "count": 1,
                "items": [
                    {
                        "guid": WINDOW_GUID,
                        "type": "window",
                        "owner": WALL_GUID,
                        "offset": 2000.0,
                        "width": 1200.0,
                        "height": 1000.0,
                        "libraryPart": "AU Multi Window",
                        "floor": 0,
                        "layer": 1,
                    }
                ],
            },
        }

    if command == "place-window":
        return {
            "id": request_id,
            "ok": True,
            "result": {
                "guid": WINDOW_GUID,
                "wall": request["wall"],
                "offset": request["offset"],
                "libraryPart": request.get("name", "AU Multi Window"),
                "width": 1200.0,
                "height": 1000.0,
            },
        }

    if command == "set-param":
        return {
            "id": request_id,
            "ok": True,
            "result": {
                "guid": request["guid"],
                "name": request["name"],
                "value": request["value"],
                "paramType": 3,
                "element": "window",
            },
        }

    return {"id": request_id, "ok": False, "error": f"unknown command: {command}"}


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        while True:
            line = self.rfile.readline()
            if not line:
                return
            try:
                request = json.loads(line.decode("utf-8"))
            except ValueError:
                self.wfile.write(b'{"ok":false,"error":"bad json"}\n')
                self.wfile.flush()
                continue
            self.server.requests.append(request)
            response = _reply(request)
            self.wfile.write((json.dumps(response) + "\n").encode("utf-8"))
            self.wfile.flush()


class FakeBridge(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.requests = []
        self.port = self.server_address[1]
        self._thread = threading.Thread(target=self.serve_forever, daemon=True)
        self._thread.start()

    def stop(self):
        self.shutdown()
        self.server_close()
        self._thread.join(timeout=5)


class Ac20ctlProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bridge = FakeBridge()

    @classmethod
    def tearDownClass(cls):
        cls.bridge.stop()

    def setUp(self):
        self.bridge.requests.clear()

    def run_cli(self, *args, timeout=15):
        return subprocess.run(
            [sys.executable, str(CLI), *map(str, args)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def last_request(self):
        self.assertTrue(self.bridge.requests, "the fake bridge received no request")
        return self.bridge.requests[-1]

    # -- add-on default backend ------------------------------------------------

    def test_status(self):
        proc = self.run_cli("status", "--port", self.bridge.port, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertTrue(result["alive"])
        self.assertEqual(result["project"], "Test Project")
        request = self.last_request()
        self.assertEqual(request["cmd"], "status")
        self.assertIn("id", request)

    def test_wall_sends_millimetres(self):
        proc = self.run_cli("wall", "0", "0", "4000", "0", "--port", self.bridge.port, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["guid"], WALL_GUID)
        request = self.last_request()
        self.assertEqual(
            (request["x1"], request["y1"], request["x2"], request["y2"]),
            (0, 0, 4000, 0),
        )
        self.assertEqual(request["cmd"], "wall")

    def test_list_type(self):
        proc = self.run_cli("list", "window", "--port", self.bridge.port, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["type"], "window")
        self.assertEqual(result["items"][0]["type"], "window")
        self.assertEqual(self.last_request()["type"], "window")

    def test_place_window(self):
        proc = self.run_cli(
            "place-window", WALL_GUID, "2000",
            "--name", "AU Multi Window",
            "--port", self.bridge.port, "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["guid"], WINDOW_GUID)
        request = self.last_request()
        self.assertEqual(request["cmd"], "place-window")
        self.assertEqual(request["wall"], WALL_GUID)
        self.assertEqual(request["offset"], 2000)
        self.assertEqual(request["name"], "AU Multi Window")

    def test_set_param(self):
        proc = self.run_cli(
            "set-param", WINDOW_GUID, "b", "1200",
            "--port", self.bridge.port, "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["name"], "b")
        request = self.last_request()
        self.assertEqual(request["cmd"], "set-param")
        self.assertEqual(request["guid"], WINDOW_GUID)
        self.assertEqual(request["name"], "b")
        self.assertEqual(request["value"], "1200")

    def test_global_port_before_subcommand(self):
        proc = self.run_cli("--port", self.bridge.port, "status", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertTrue(result["alive"])

    # -- failures --------------------------------------------------------------

    def test_unreachable_bridge_is_a_clean_error(self):
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.bind(("127.0.0.1", 0))
        free_port = probe.getsockname()[1]
        probe.close()

        proc = self.run_cli("status", "--port", free_port, "--timeout", "0.5")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("AC20 Bridge", proc.stderr)
        self.assertIn("--gui", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
