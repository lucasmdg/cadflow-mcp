"""Reactive session state, backend registry, and WebSocket event broadcaster."""

from __future__ import annotations

import asyncio
import json
import time
from collections import deque
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cadflow_mcp.models import (
    ActivityEvent,
    CalculationRecord,
    ColorThemeName,
    MediaAsset,
    RenderThemeName,
    StandardName,
    UnitsName,
)

if TYPE_CHECKING:
    from cadflow_mcp.backends.base import BackendInterface


class CADFlowSessionState:
    """Centralized state shared by MCP Tools, Resources, CLI, and CADFlow Studio UI."""

    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = output_dir or (Path.cwd() / "workspace_out")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.media_dir = self.output_dir / "media"
        self.media_dir.mkdir(parents=True, exist_ok=True)

        self._backend: BackendInterface | None = None
        self.standard: StandardName = "SWISS_MINIMAL"
        self.units: UnitsName = "m"
        self.color_theme: ColorThemeName = "architectural_minimal"
        self.render_theme: RenderThemeName = "dark_blueprint"

        self.activity: deque[ActivityEvent] = deque(maxlen=250)
        self.calculations: deque[CalculationRecord] = deque(maxlen=100)
        self.media: deque[MediaAsset] = deque(maxlen=60)
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()

        # Timelapse recorder state
        self.timelapse_active: bool = False
        self.timelapse_session_name: str = "default"
        self.timelapse_theme: RenderThemeName = "dark_blueprint"
        self.timelapse_frames: list[Path] = []

    @property
    def backend(self) -> BackendInterface:
        if self._backend is None:
            from cadflow_mcp.backends.base import create_backend

            self._backend = create_backend("auto")
        return self._backend

    def set_backend(self, backend: BackendInterface) -> None:
        self._backend = backend
        self.broadcast({"type": "backend_switched", "backend": backend.backend_name})

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.discard(queue)

    def broadcast(self, payload: dict[str, Any]) -> None:
        """Non-blocking broadcast to connected WebSocket Studio UI clients."""
        for queue in list(self._subscribers):
            try:
                if queue.full():
                    _ = queue.get_nowait()
                queue.put_nowait(payload)
            except Exception:
                self._subscribers.discard(queue)

    def record_activity(
        self,
        tool_name: str,
        params: dict[str, Any],
        duration_ms: float,
        status: str = "ok",
    ) -> ActivityEvent:
        compact_params = {}
        for k, v in params.items():
            if k in ("ctx", "code") and isinstance(v, str) and len(v) > 48:
                compact_params[k] = v[:45] + "..."
            elif isinstance(v, (list, tuple)) and len(v) > 4:
                compact_params[k] = f"[{len(v)} items]"
            else:
                compact_params[k] = v
        summary_str = json.dumps(compact_params, ensure_ascii=False, default=str)
        if len(summary_str) > 140:
            summary_str = summary_str[:137] + "..."

        evt = ActivityEvent(
            tool_name=tool_name,
            params_summary=summary_str,
            status="error" if status == "error" else "ok",
            duration_ms=round(duration_ms, 2),
            backend=self.backend.backend_name,
        )
        self.activity.appendleft(evt)
        self.broadcast({"type": "activity", "event": evt.model_dump()})
        return evt

    def record_calculation(self, record: CalculationRecord) -> CalculationRecord:
        self.calculations.appendleft(record)
        self.broadcast({"type": "calculation", "record": record.model_dump()})
        return record

    def record_media(self, asset: MediaAsset) -> MediaAsset:
        self.media.appendleft(asset)
        self.broadcast({"type": "media", "asset": asset.model_dump()})
        return asset

    def summary_dict(self) -> dict[str, Any]:
        stats = self.backend.get_drawing_stats()
        kpis = self.compute_live_kpis(stats)
        return {
            "backend": self.backend.backend_name,
            "standard": self.standard,
            "units": self.units,
            "color_theme": self.color_theme,
            "render_theme": self.render_theme,
            "stats": stats,
            "kpis": kpis,
            "recent_activity": [e.model_dump() for e in list(self.activity)[:30]],
            "calculations": [c.model_dump() for c in list(self.calculations)[:20]],
            "media": [m.model_dump() for m in list(self.media)[:20]],
        }

    def compute_live_kpis(self, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        stats = stats or self.backend.get_drawing_stats()
        total_area = 0.0
        bom_cost = 0.0
        alerts: list[str] = []
        latest_by_cat: dict[str, Any] = {}

        for calc in self.calculations:
            if calc.category not in latest_by_cat:
                latest_by_cat[calc.category] = calc.model_dump()
            if calc.alerts:
                for alert in calc.alerts:
                    if alert not in alerts:
                        alerts.append(alert)

        if "areas" in latest_by_cat:
            total_area = float(latest_by_cat["areas"]["data"].get("total_net_area_m2", 0.0))
        else:
            total_area = float(stats.get("closed_polylines_area", 0.0))

        if "bom" in latest_by_cat:
            bom_cost = float(latest_by_cat["bom"]["data"].get("estimated_total_eur", 0.0))

        return {
            "entity_count": stats.get("entity_count", 0),
            "layer_count": stats.get("layer_count", 0),
            "total_area_m2": round(total_area, 2),
            "estimated_bom_eur": round(bom_cost, 2),
            "latest_by_category": latest_by_cat,
            "normative_alerts": alerts[:8],
        }


GLOBAL_STATE = CADFlowSessionState()


class TrackedOperation:
    """Context manager to time MCP tool execution, group atomic Undo marks, and notify UI."""

    def __init__(
        self,
        tool_name: str,
        params: dict[str, Any] | None = None,
        mutate_cad: bool = True,
        state: CADFlowSessionState | None = None,
    ) -> None:
        self.tool_name = tool_name
        self.params = params or {}
        self.mutate_cad = mutate_cad
        self.state = state or GLOBAL_STATE
        self._t0 = 0.0

    def __enter__(self) -> TrackedOperation:
        self._t0 = time.perf_counter()
        if self.mutate_cad:
            self.state.backend.begin_undo_group(self.tool_name)
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self.mutate_cad:
            self.state.backend.end_undo_group()
        elapsed_ms = (time.perf_counter() - self._t0) * 1000.0
        status = "error" if exc_type is not None else "ok"
        self.state.record_activity(self.tool_name, self.params, elapsed_ms, status=status)
        if self.mutate_cad and exc_type is None:
            if self.state.timelapse_active:
                from cadflow_mcp.vision.timelapse import capture_timelapse_step

                capture_timelapse_step(self.state)
            self.state.broadcast({"type": "drawing_updated", "tool": self.tool_name})
