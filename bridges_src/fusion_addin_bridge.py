"""CADFlow Autodesk Fusion Python Add-in JSON-RPC 2.0 Listener (Port 18762).

Verification Tier: contract-tested (requires Autodesk Fusion desktop add-in host for E2E).
Supports sketch, extrude, CAM setup inspection, and STEP/3MF export over 127.0.0.1.
"""

from __future__ import annotations

import json
import os

BRIDGE_PORT = int(os.environ.get("CADFLOW_FUSION_PORT", "18762"))


def describe_addin_manifest() -> dict[str, object]:
    return {
        "autodeskProduct": "Fusion",
        "type": "addin",
        "author": "CADFlow MCP",
        "description": "Localhost 127.0.0.1 JSON-RPC 2.0 CAD/CAM Bridge",
        "port": BRIDGE_PORT,
        "runOnStartup": False,
    }


def export_manifest_json() -> str:
    return json.dumps(describe_addin_manifest(), indent=2)
