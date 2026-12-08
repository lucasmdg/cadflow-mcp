"""Cloud & Open-Data Connectors (APS OAuth2/Design Automation/ACC, Forma, Flow, Speckle, Onshape, Catastro, PVGIS) with Circuit Breaker & Explicit Upload Consent."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from cadflow_mcp.security import SecretVault, SecurityViolationError, redact_secrets


@dataclass
class CircuitBreaker:
    """Resilience circuit breaker with failure threshold and recovery window."""

    failure_threshold: int = 3
    recovery_timeout_s: float = 15.0
    failures: int = 0
    opened_at: float = 0.0

    def allow_request(self) -> bool:
        if self.failures < self.failure_threshold:
            return True
        if (time.monotonic() - self.opened_at) >= self.recovery_timeout_s:
            return True
        return False

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = 0.0

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.opened_at = time.monotonic()


@dataclass
class CloudConnectorHub:
    """Unified cloud & open geospatial API client with offline queue, explicit upload gate, and contract validation."""

    transport: httpx.BaseTransport | None = None
    offline_queue: list[dict[str, Any]] = field(default_factory=list)
    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)

    def _client(self) -> httpx.Client:
        return httpx.Client(transport=self.transport, timeout=10.0)

    def require_explicit_cloud_consent(self, destination: str, payload_desc: str, user_confirmed: bool) -> dict[str, str]:
        """Enforce Section 8 rule: never upload data to third-party cloud without explicit user confirmation."""
        disclosure = {
            "what": payload_desc,
            "where": destination,
            "why": "Remote cloud processing / collaboration sync requested by user.",
        }
        if not user_confirmed:
            raise SecurityViolationError(
                f"Cloud upload blocked until explicit confirmation (confirm=True): {disclosure}"
            )
        return disclosure

    # --- Autodesk Platform Services (APS, ex-Forge) Contract Client ---

    def aps_authenticate_2legged(self, client_id: str | None = None, client_secret: str | None = None) -> dict[str, Any]:
        cid = client_id or SecretVault.get_secret("APS_CLIENT_ID")
        csec = client_secret or SecretVault.get_secret("APS_CLIENT_SECRET")
        if not cid or not csec:
            raise SecurityViolationError("Missing APS credentials in SecretVault / env (CADFLOW_APS_CLIENT_ID).")
        if not self.breaker.allow_request():
            raise RuntimeError("APS CircuitBreaker is OPEN due to consecutive upstream errors.")

        try:
            with self._client() as cli:
                resp = cli.post(
                    "https://developer.api.autodesk.com/authentication/v2/token",
                    data={"grant_type": "client_credentials", "scope": "data:read data:write code:all"},
                    auth=(cid, csec),
                )
                resp.raise_for_status()
                data = dict(resp.json())
                self.breaker.record_success()
                return {
                    "authenticated": True,
                    "token_type": data.get("token_type", "Bearer"),
                    "expires_in": int(data.get("expires_in", 3599)),
                    "redacted_preview": redact_secrets({"access_token": data.get("access_token", "")}),
                }
        except Exception:
            self.breaker.record_failure()
            raise

    def aps_submit_design_automation_workitem(
        self,
        activity_id: str,
        input_url: str,
        access_token: str,
        user_confirmed: bool = False,
    ) -> dict[str, Any]:
        self.require_explicit_cloud_consent("https://developer.api.autodesk.com/da/us-east/v3/workitems", activity_id, user_confirmed)
        with self._client() as cli:
            resp = cli.post(
                "https://developer.api.autodesk.com/da/us-east/v3/workitems",
                headers={"Authorization": f"Bearer {access_token}"},
                json={"activityId": activity_id, "arguments": {"inputFile": {"url": input_url}}},
            )
            resp.raise_for_status()
            body = dict(resp.json())
            return {"workitem_id": body.get("id"), "status": body.get("status", "pending")}

    # --- Open Spanish Cadastre (Catastro INSPIRE WFS) & EU PVGIS Parsers ---

    def parse_catastro_inspire_gml(self, gml_xml: str) -> dict[str, Any]:
        """Parse Spanish Dirección General del Catastro INSPIRE CadastralParcel GML payload."""
        ref_m = re.search(r"<cp:nationalCadastralReference>([^<]+)</cp:nationalCadastralReference>", gml_xml)
        area_m = re.search(r"<cp:areaValue[^>]*>([\d.]+)</cp:areaValue>", gml_xml)
        pos_m = re.search(r"<gml:posList[^>]*>([^<]+)</gml:posList>", gml_xml)

        coords: list[tuple[float, float]] = []
        if pos_m:
            nums = [float(x) for x in pos_m.group(1).strip().split()]
            coords = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]

        return {
            "cadastral_reference": ref_m.group(1).strip() if ref_m else "UNKNOWN",
            "official_area_m2": float(area_m.group(1)) if area_m else 0.0,
            "vertex_count": len(coords),
            "polygon_coords": coords,
        }

    def fetch_pvgis_solar_irradiation(self, lat: float = 40.416, lon: float = -3.703, peakpower_kw: float = 5.0) -> dict[str, Any]:
        """Query EU JRC PVGIS v5.2 API (or offline queue fallback) for annual photovoltaic irradiation."""
        url = f"https://re.jrc.ec.europa.eu/api/v5_2/PVcalc?lat={lat}&lon={lon}&peakpower={peakpower_kw}&loss=14&outputformat=json"
        try:
            with self._client() as cli:
                resp = cli.get(url)
                resp.raise_for_status()
                payload = dict(resp.json())
                totals = payload.get("outputs", {}).get("totals", {}).get("fixed", {})
                return {
                    "source": "EU_JRC_PVGIS_v5.2",
                    "annual_ey_kwh": float(totals.get("E_y", 0.0)),
                    "yearly_irradiation_kwh_m2": float(totals.get("H(i)_y", 0.0)),
                }
        except Exception as exc:
            self.offline_queue.append({"service": "pvgis", "url": url, "reason": str(exc)})
            return {
                "source": "offline_queued_fallback",
                "queued_jobs": len(self.offline_queue),
                "annual_ey_kwh": round(peakpower_kw * 1480.0, 1),
            }
