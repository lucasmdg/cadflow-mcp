"""Pydantic v2 domain models, CAD standards, themes, and telemetry records."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

Point2D = tuple[float, float]
Point3D = tuple[float, float, float]
Coordinate = Point2D | Point3D

StandardName = Literal["ISO_13567", "AIA", "SWISS_MINIMAL", "DARK_BLUEPRINT"]
UnitsName = Literal["mm", "cm", "m"]
ColorThemeName = Literal[
    "architectural_minimal",
    "engineering_contrast",
    "blueprint_cyan",
    "monochrome_print",
]
RenderThemeName = Literal["dark_blueprint", "swiss_paper", "monochrome_ink"]
ViewportMode = Literal["extents", "window", "3d_sw_iso", "3d_ne_iso", "top", "front"]


class LayerSpec(BaseModel):
    """Normalized CAD layer specification across COM and DXF backends."""

    name: str
    color_index: int = Field(default=7, ge=1, le=255)
    true_color_rgb: tuple[int, int, int] | None = None
    linetype: str = "CONTINUOUS"
    lineweight: int = 25  # hundredths of mm (e.g., 25 = 0.25 mm, 50 = 0.50 mm)
    locked: bool = False
    visible: bool = True
    plottable: bool = True
    description: str = ""


class RenderPalette(BaseModel):
    """Visual palette for high-resolution PNG/SVG/PDF output."""

    name: RenderThemeName
    background_hex: str
    surface_hex: str
    grid_hex: str
    primary_stroke_hex: str
    accent_hex: str
    secondary_hex: str
    annotation_hex: str
    muted_hex: str
    alert_hex: str


RENDER_PALETTES: dict[RenderThemeName, RenderPalette] = {
    "dark_blueprint": RenderPalette(
        name="dark_blueprint",
        background_hex="#09090B",
        surface_hex="#111114",
        grid_hex="#18181B",
        primary_stroke_hex="#FAFAFA",
        accent_hex="#22D3EE",
        secondary_hex="#94A3B8",
        annotation_hex="#38BDF8",
        muted_hex="#52525B",
        alert_hex="#F59E0B",
    ),
    "swiss_paper": RenderPalette(
        name="swiss_paper",
        background_hex="#FAFAFA",
        surface_hex="#F4F4F5",
        grid_hex="#E4E4E7",
        primary_stroke_hex="#09090B",
        accent_hex="#0284C7",
        secondary_hex="#3F3F46",
        annotation_hex="#0369A1",
        muted_hex="#71717A",
        alert_hex="#D97706",
    ),
    "monochrome_ink": RenderPalette(
        name="monochrome_ink",
        background_hex="#FFFFFF",
        surface_hex="#FFFFFF",
        grid_hex="#F4F4F5",
        primary_stroke_hex="#000000",
        accent_hex="#18181B",
        secondary_hex="#3F3F46",
        annotation_hex="#27272A",
        muted_hex="#71717A",
        alert_hex="#000000",
    ),
}


def build_standard_layers(standard: StandardName = "SWISS_MINIMAL") -> list[LayerSpec]:
    """Return curated professional CAD layer hierarchy tailored to the chosen standard."""
    is_dark = standard in ("DARK_BLUEPRINT", "SWISS_MINIMAL")
    wall_rgb = (250, 250, 250) if is_dark else (15, 23, 42)
    cyan_rgb = (34, 211, 238) if is_dark else (2, 132, 199)
    amber_rgb = (245, 158, 11)
    slate_rgb = (148, 163, 184) if is_dark else (100, 116, 139)
    dim_rgb = (56, 189, 248) if is_dark else (3, 105, 161)

    return [
        LayerSpec(
            name="A-WALL",
            color_index=7,
            true_color_rgb=wall_rgb,
            linetype="CONTINUOUS",
            lineweight=50,
            description="Primary structural and architectural partition walls",
        ),
        LayerSpec(
            name="A-WALL-PATT",
            color_index=8,
            true_color_rgb=slate_rgb,
            linetype="CONTINUOUS",
            lineweight=13,
            description="Wall hatch and cavity fill patterns",
        ),
        LayerSpec(
            name="A-DOOR",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=25,
            description="Architectural doors, frames, and 90-degree swing arcs",
        ),
        LayerSpec(
            name="A-WIND",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=20,
            description="Glazed windows, mullions, and curtain walls",
        ),
        LayerSpec(
            name="A-FURN",
            color_index=8,
            true_color_rgb=slate_rgb,
            linetype="CONTINUOUS",
            lineweight=18,
            description="Fixed and movable architectural furniture and millwork",
        ),
        LayerSpec(
            name="A-STAIR",
            color_index=7,
            true_color_rgb=wall_rgb,
            linetype="CONTINUOUS",
            lineweight=25,
            description="Staircases, treads, handrails, and Blondel climb arrows",
        ),
        LayerSpec(
            name="A-DIMS",
            color_index=4,
            true_color_rgb=dim_rgb,
            linetype="CONTINUOUS",
            lineweight=15,
            description="Chained exterior and interior architectural dimensions",
        ),
        LayerSpec(
            name="S-GRID",
            color_index=8,
            true_color_rgb=(82, 82, 91) if is_dark else (161, 161, 170),
            linetype="CENTER",
            lineweight=13,
            description="Structural axes and alphanumeric reference bubbles",
        ),
        LayerSpec(
            name="S-COLS",
            color_index=7,
            true_color_rgb=wall_rgb,
            linetype="CONTINUOUS",
            lineweight=50,
            description="Structural columns, trusses, and load-bearing members",
        ),
        LayerSpec(
            name="M-MECH",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=35,
            description="Precision mechanical components, gears, and shafts",
        ),
        LayerSpec(
            name="E-POWR",
            color_index=2,
            true_color_rgb=amber_rgb,
            linetype="DASHED",
            lineweight=25,
            description="Electrical power circuits, trays, and distribution",
        ),
        LayerSpec(
            name="E-LITE",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=20,
            description="Lighting fixtures and photometric grid",
        ),
        LayerSpec(
            name="M-HVAC",
            color_index=4,
            true_color_rgb=(56, 189, 248),
            linetype="CONTINUOUS",
            lineweight=30,
            description="HVAC supply/return ductwork and diffusers",
        ),
        LayerSpec(
            name="P-PLUM",
            color_index=5,
            true_color_rgb=(96, 165, 250),
            linetype="HIDDEN",
            lineweight=25,
            description="Hydraulic water supply and drainage piping",
        ),
        LayerSpec(
            name="T-NOTE",
            color_index=7,
            true_color_rgb=wall_rgb,
            linetype="CONTINUOUS",
            lineweight=18,
            description="Technical notes, room labels, and specifications",
        ),
        LayerSpec(
            name="T-TITLE",
            color_index=7,
            true_color_rgb=wall_rgb,
            linetype="CONTINUOUS",
            lineweight=35,
            description="Swiss minimalist title block, sheet border, and fold marks",
        ),
        LayerSpec(
            name="P-IMPROV",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=20,
            description="Generative parametric structures, Voronoi, and kinetic facades",
        ),
        LayerSpec(
            name="V-TRACE",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=20,
            description="Vectorized polylines extracted from video keyframes",
        ),
        LayerSpec(
            name="I-TRACE",
            color_index=8,
            true_color_rgb=slate_rgb,
            linetype="CONTINUOUS",
            lineweight=20,
            description="Vectorized geometry traced from raster blueprint scans",
        ),
        LayerSpec(
            name="X-CALC",
            color_index=4,
            true_color_rgb=cyan_rgb,
            linetype="CONTINUOUS",
            lineweight=18,
            description="Automated engineering schedules, BOM, and calculation tables",
        ),
        LayerSpec(
            name="X-DIAG",
            color_index=2,
            true_color_rgb=amber_rgb,
            linetype="CONTINUOUS",
            lineweight=25,
            plottable=False,
            description="Non-plotting intelligent CAD diagnostic callouts",
        ),
        LayerSpec(
            name="X-SOLU",
            color_index=3,
            true_color_rgb=(16, 185, 129),
            linetype="CONTINUOUS",
            lineweight=30,
            locked=True,
            visible=False,
            plottable=False,
            description="Locked hidden solution layer for technical grading",
        ),
    ]


COLOR_THEME_OVERRIDES: dict[ColorThemeName, dict[str, tuple[int, tuple[int, int, int]]]] = {
    "architectural_minimal": {
        "A-WALL": (7, (250, 250, 250)),
        "A-DOOR": (4, (34, 211, 238)),
        "A-WIND": (4, (56, 189, 248)),
        "A-FURN": (8, (148, 163, 184)),
        "A-DIMS": (8, (161, 161, 170)),
        "S-GRID": (8, (82, 82, 91)),
    },
    "engineering_contrast": {
        "A-WALL": (7, (255, 255, 255)),
        "S-COLS": (1, (239, 68, 68)),
        "E-POWR": (2, (245, 158, 11)),
        "M-HVAC": (4, (34, 211, 238)),
        "P-PLUM": (5, (59, 130, 246)),
        "A-DIMS": (3, (16, 185, 129)),
    },
    "blueprint_cyan": {
        "A-WALL": (4, (224, 242, 254)),
        "A-DOOR": (4, (34, 211, 238)),
        "A-WIND": (4, (56, 189, 248)),
        "A-FURN": (4, (125, 211, 252)),
        "A-DIMS": (4, (14, 165, 233)),
        "S-GRID": (4, (2, 132, 199)),
    },
    "monochrome_print": {
        "A-WALL": (7, (9, 9, 11)),
        "A-DOOR": (7, (39, 39, 42)),
        "A-WIND": (7, (63, 63, 70)),
        "A-FURN": (8, (113, 113, 122)),
        "A-DIMS": (7, (39, 39, 42)),
        "S-GRID": (8, (161, 161, 170)),
    },
}


class ActivityEvent(BaseModel):
    """Single MCP tool invocation telemetry event for CADFlow Studio UI."""

    id: str = Field(default_factory=lambda: uuid4().hex[:10])
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    tool_name: str
    params_summary: str
    status: Literal["ok", "error"] = "ok"
    duration_ms: float
    backend: str


class CalculationRecord(BaseModel):
    """Engineering calculation result stored in session state and KPI dashboard."""

    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    category: Literal[
        "areas",
        "bom",
        "electrical",
        "lighting",
        "structural",
        "hvac",
        "hydraulic",
        "acoustics",
        "solar",
        "grading",
        "diagnostics",
    ]
    title: str
    kpi_label: str
    kpi_value: str
    compliant: bool = True
    alerts: list[str] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)


class MediaAsset(BaseModel):
    """Generated media item (timelapse MP4/GIF, render snapshot, extracted frame)."""

    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    kind: Literal["timelapse_gif", "timelapse_mp4", "render_png", "render_svg", "video_trace"]
    title: str
    path: str
    filename: str
