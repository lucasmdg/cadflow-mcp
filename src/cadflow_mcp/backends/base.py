"""Abstract BackendInterface, AutoLISP syntax validator, and dynamic backend factory."""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from cadflow_mcp.models import (
    ColorThemeName,
    LayerSpec,
    Point2D,
    Point3D,
    UnitsName,
    ViewportMode,
)


def validate_autolisp_syntax(code: str) -> tuple[bool, str]:
    """Validate AutoLISP string literals, comments, and balanced parentheses before execution."""
    if not code or not code.strip():
        return False, "AutoLISP expression is empty."

    depth = 0
    in_string = False
    escape = False
    in_line_comment = False
    in_block_comment = False
    n = len(code)
    i = 0
    has_expr = False

    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue

        if in_block_comment:
            if ch == "|" and nxt == ";":
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue

        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == ";" and nxt == "|":
            in_block_comment = True
            i += 2
            continue
        if ch == ";":
            in_line_comment = True
            i += 1
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        if ch == "(":
            depth += 1
            has_expr = True
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False, f"Unexpected closing parenthesis ')' at character {i}."
        i += 1

    if in_string:
        return False, "Unterminated string literal in AutoLISP code."
    if in_block_comment:
        return False, "Unterminated block comment ';| ... |;' in AutoLISP code."
    if depth != 0:
        return False, f"Unbalanced parentheses: {depth} unclosed '(' remaining."
    if not has_expr:
        return False, "AutoLISP code must contain at least one parenthesized s-expression."

    return True, "Valid AutoLISP syntax."


class BackendInterface(ABC):
    """Unified contract for Live AutoCAD COM and Headless Pro DXF backends."""

    backend_name: str = "abstract"

    @abstractmethod
    def reset_drawing(self, units: UnitsName = "m") -> dict[str, Any]:
        """Reset or initialize a clean CAD drawing."""

    @abstractmethod
    def begin_undo_group(self, label: str = "CADFlow") -> None:
        """Open an atomic Undo transaction (single Ctrl+Z in AutoCAD)."""

    @abstractmethod
    def end_undo_group(self) -> None:
        """Close the active atomic Undo transaction."""

    @abstractmethod
    def undo_last(self) -> bool:
        """Revert the latest atomic Undo group."""

    @abstractmethod
    def set_units(self, units: UnitsName) -> None:
        """Configure drawing INSUNITS (mm, cm, m)."""

    @abstractmethod
    def ensure_layer(self, spec: LayerSpec) -> dict[str, Any]:
        """Create or update a layer with standardized properties."""

    @abstractmethod
    def manage_layer(
        self,
        action: str,
        name: str,
        color_index: int = 7,
        true_color_rgb: tuple[int, int, int] | None = None,
        linetype: str = "CONTINUOUS",
        lineweight: int = 25,
        locked: bool = False,
        visible: bool = True,
        plottable: bool = True,
    ) -> dict[str, Any]:
        """Create, update, delete, lock/unlock, or toggle visibility of a layer."""

    @abstractmethod
    def list_layers(self) -> list[dict[str, Any]]:
        """List all layers with colors, linetypes, and entity counts."""

    @abstractmethod
    def apply_color_theme(self, theme: ColorThemeName) -> dict[str, Any]:
        """Apply curated color palette overrides across standard layers."""

    @abstractmethod
    def set_viewport(
        self,
        mode: ViewportMode = "extents",
        bounds: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]:
        """Adjust active CAD viewport camera or zoom extents."""

    # --- 2D / 3D Geometry Primitives & Modifiers ---

    @abstractmethod
    def draw_line(
        self,
        start: Point2D | Point3D,
        end: Point2D | Point3D,
        layer: str = "0",
        linetype: str | None = None,
        color_rgb: tuple[int, int, int] | None = None,
    ) -> str:
        """Draw a 2D or 3D line segment and return entity handle/id."""

    @abstractmethod
    def draw_lwpolyline(
        self,
        points: list[Point2D] | list[tuple[float, ...]],
        closed: bool = False,
        layer: str = "0",
        elevation: float = 0.0,
        constant_width: float = 0.0,
    ) -> str:
        """Draw a lightweight polyline with optional closure and width."""

    @abstractmethod
    def draw_circle(
        self,
        center: Point2D | Point3D,
        radius: float,
        layer: str = "0",
    ) -> str:
        """Draw a circle given center and radius."""

    @abstractmethod
    def draw_arc(
        self,
        center: Point2D | Point3D,
        radius: float,
        start_angle: float,
        end_angle: float,
        layer: str = "0",
    ) -> str:
        """Draw a counter-clockwise circular arc with angles in degrees."""

    @abstractmethod
    def draw_rectangle(
        self,
        corner1: Point2D,
        corner2: Point2D,
        layer: str = "0",
        fillet_radius: float = 0.0,
    ) -> str:
        """Draw an axis-aligned closed polyline rectangle with optional corner fillets."""

    @abstractmethod
    def draw_spline(
        self,
        fit_points: list[Point2D | Point3D],
        layer: str = "0",
        closed: bool = False,
    ) -> str:
        """Draw a smooth cubic B-spline through fit points."""

    @abstractmethod
    def draw_hatch(
        self,
        boundary_points: list[Point2D],
        pattern: str = "ANSI31",
        scale: float = 1.0,
        angle: float = 0.0,
        layer: str = "A-WALL-PATT",
    ) -> str:
        """Fill a closed polygonal boundary with SOLID or pattern hatch."""

    @abstractmethod
    def add_text(
        self,
        text: str,
        position: Point2D | Point3D,
        height: float = 0.25,
        rotation: float = 0.0,
        layer: str = "T-NOTE",
        align: str = "LEFT",
    ) -> str:
        """Place single-line technical text."""

    @abstractmethod
    def add_mtext(
        self,
        text: str,
        position: Point2D | Point3D,
        width: float = 10.0,
        char_height: float = 0.22,
        layer: str = "T-NOTE",
    ) -> str:
        """Place formatted multi-line technical text."""

    @abstractmethod
    def add_aligned_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        distance: float = 0.6,
        layer: str = "A-DIMS",
        text_override: str | None = None,
    ) -> str:
        """Create an aligned architectural/engineering dimension."""

    @abstractmethod
    def add_linear_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        base_offset: float = 0.8,
        angle: float = 0.0,
        layer: str = "A-DIMS",
    ) -> str:
        """Create a horizontal or vertical linear dimension."""

    @abstractmethod
    def offset_entity(
        self,
        entity_id: str,
        distance: float,
        side: str = "outward",
        layer: str | None = None,
    ) -> str:
        """Create a parallel offset copy of a line, circle, or polyline."""

    @abstractmethod
    def fillet_entities(
        self,
        entity_id_1: str,
        entity_id_2: str,
        radius: float,
        layer: str | None = None,
    ) -> dict[str, Any]:
        """Connect two intersecting segments with a tangent fillet arc."""

    @abstractmethod
    def array_rectangular(
        self,
        entity_id: str,
        rows: int,
        cols: int,
        row_spacing: float,
        col_spacing: float,
    ) -> list[str]:
        """Replicate an entity in a 2D rectangular grid."""

    @abstractmethod
    def array_polar(
        self,
        entity_id: str,
        center: Point2D,
        count: int,
        fill_angle: float = 360.0,
        rotate_items: bool = True,
    ) -> list[str]:
        """Replicate an entity radially around a center point."""

    @abstractmethod
    def extrude_3d(
        self,
        profile_points: list[Point2D],
        height: float,
        elevation: float = 0.0,
        layer: str = "A-WALL",
    ) -> str:
        """Extrude a closed 2D profile into a 3D prism/solid entity."""

    @abstractmethod
    def boolean_3d(
        self,
        operation: str,
        entity_id_a: str,
        entity_id_b: str,
        layer: str = "A-WALL",
    ) -> dict[str, Any]:
        """Perform 3D boolean operation (union, subtract, intersect) on two 3D solids/prisms."""

    @abstractmethod
    def insert_block(
        self,
        block_name: str,
        position: Point2D | Point3D,
        scale: float = 1.0,
        rotation: float = 0.0,
        layer: str = "A-FURN",
    ) -> str:
        """Insert a reusable CAD block (auto-synthesizing built-in architectural symbols if needed)."""

    @abstractmethod
    def execute_autolisp(self, code: str) -> dict[str, Any]:
        """Validate and execute an AutoLISP expression."""

    @abstractmethod
    def save_dxf(self, path: str | Path) -> Path:
        """Save current drawing to a DXF file on disk."""

    @abstractmethod
    def load_dxf(self, path: str | Path) -> dict[str, Any]:
        """Load an existing DXF file into the active session."""

    @abstractmethod
    def export_ezdxf_doc(self) -> Any:
        """Return an ezdxf Drawing snapshot for rendering and analytical inspection."""

    @abstractmethod
    def get_drawing_stats(self) -> dict[str, Any]:
        """Return entity counts, bounding box, layer breakdown, and area summary."""


def create_backend(mode: str = "auto", launch_autocad: bool = False) -> BackendInterface:
    """Instantiate COM Live AutoCAD backend or Headless Pro DXF backend."""
    normalized = mode.lower().strip()
    if normalized == "com":
        from cadflow_mcp.backends.com_backend import ComAutoCADBackend

        return ComAutoCADBackend(launch_if_closed=launch_autocad)

    if normalized == "auto" and sys.platform == "win32":
        from cadflow_mcp.backends.com_backend import ComAutoCADBackend, is_autocad_running

        if is_autocad_running():
            try:
                return ComAutoCADBackend(launch_if_closed=False)
            except Exception:
                pass

    from cadflow_mcp.backends.dxf_backend import DxfBackend

    return DxfBackend()
