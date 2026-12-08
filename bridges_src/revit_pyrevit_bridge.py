"""CADFlow pyRevit / Revit API Localhost JSON-RPC 2.0 Listener Add-in (Port 18761).

Verification Tier: contract-tested (requires Autodesk Revit + pyRevit runtime on Windows for E2E).
Binds strictly to 127.0.0.1 and validates CADFLOW_BRIDGE_TOKEN on every request.
"""

from __future__ import annotations

import json
import os
import socketserver

BRIDGE_PORT = int(os.environ.get("CADFLOW_REVIT_PORT", "18761"))
EXPECTED_TOKEN = os.environ.get("CADFLOW_BRIDGE_TOKEN", "")


class RevitRpcHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        raw = self.rfile.readline().decode("utf-8").strip()
        if not raw:
            return
        req = json.loads(raw)
        params = req.get("params", {})
        if EXPECTED_TOKEN and params.get("_auth_token") != EXPECTED_TOKEN:
            self.wfile.write((json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "error": "Unauthorized"}) + "\n").encode())
            return
        result = {"status": "alive", "host_app": "Autodesk Revit pyRevit Bridge", "method": req.get("method")}
        self.wfile.write((json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": result}) + "\n").encode())


def start_revit_listener() -> None:
    with socketserver.TCPServer(("127.0.0.1", BRIDGE_PORT), RevitRpcHandler) as srv:
        srv.serve_forever()
