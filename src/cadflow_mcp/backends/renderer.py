"""Swiss-Minimalist High-Resolution CAD Renderer (300 DPI PNG, Vector SVG, PDF)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import ezdxf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf import colors as dxf_colors
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

from cadflow_mcp.models import RENDER_PALETTES, RenderThemeName


def _hex_to_rgb_tuple(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _apply_theme_to_cloned_doc(doc: Any, theme: RenderThemeName) -> Any:
    """Clone layer colors onto an isolated copy so renders strictly obey Swiss Minimal palettes."""
    palette = RENDER_PALETTES[theme]
    primary_rgb = _hex_to_rgb_tuple(palette.primary_stroke_hex)
    accent_rgb = _hex_to_rgb_tuple(palette.accent_hex)
    secondary_rgb = _hex_to_rgb_tuple(palette.secondary_hex)
    annot_rgb = _hex_to_rgb_tuple(palette.annotation_hex)
    muted_rgb = _hex_to_rgb_tuple(palette.muted_hex)
    alert_rgb = _hex_to_rgb_tuple(palette.alert_hex)

    layer_role_map: dict[str, tuple[int, int, int]] = {
        "0": primary_rgb,
        "A-WALL": primary_rgb,
        "S-COLS": primary_rgb,
        "A-STAIR": primary_rgb,
        "T-TITLE": primary_rgb,
        "T-NOTE": primary_rgb,
        "A-DOOR": accent_rgb,
        "A-WIND": accent_rgb,
        "M-MECH": accent_rgb,
        "P-IMPROV": accent_rgb,
        "V-TRACE": accent_rgb,
        "E-LITE": accent_rgb,
        "X-CALC": accent_rgb,
        "A-DIMS": annot_rgb,
        "M-HVAC": annot_rgb,
        "P-PLUM": secondary_rgb,
        "A-FURN": secondary_rgb,
        "I-TRACE": secondary_rgb,
        "A-WALL-PATT": muted_rgb,
        "S-GRID": muted_rgb,
        "E-POWR": alert_rgb,
        "X-DIAG": alert_rgb,
    }

    for layer in doc.layers:
        lname = layer.dxf.name.upper()
        if lname in layer_role_map:
            layer.rgb = layer_role_map[lname]
        elif theme == "monochrome_ink":
            layer.rgb = primary_rgb
        elif theme == "swiss_paper" and layer.rgb == (250, 250, 250):
            layer.rgb = primary_rgb
        elif theme == "dark_blueprint" and layer.rgb in ((0, 0, 0), (9, 9, 11)):
            layer.rgb = primary_rgb

    # Remap explicit entity true_color if needed for monochrome/light themes
    if theme == "monochrome_ink":
        ink_int = dxf_colors.rgb2int(primary_rgb)
        for ent in doc.modelspace():
            if ent.dxf.hasattr("true_color"):
                ent.dxf.true_color = ink_int
    return doc


def render_dxf_document(
    doc: Any,
    output_path: str | Path,
    theme: RenderThemeName = "dark_blueprint",
    dpi: int = 300,
    show_grid: bool = True,
    margin_ratio: float = 0.06,
) -> Path:
    """Render an ezdxf Document to PNG (300 DPI), SVG, or PDF with Swiss Technical Precision styling."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ext = out.suffix.lower()
    if ext not in (".png", ".svg", ".pdf"):
        raise ValueError(f"Unsupported export format '{ext}'. Expected .png, .svg, or .pdf.")

    palette = RENDER_PALETTES.get(theme, RENDER_PALETTES["dark_blueprint"])

    # Backup and restore layer RGBs cleanly without mutating live drawing semantics
    saved_rgbs: dict[str, Any] = {}
    for layer in doc.layers:
        saved_rgbs[layer.dxf.name] = copy.deepcopy(layer.rgb)

    try:
        _apply_theme_to_cloned_doc(doc, theme)
        msp = doc.modelspace()

        fig = plt.figure(figsize=(14, 9.5), dpi=dpi)
        ax = fig.add_axes((0.02, 0.02, 0.96, 0.96))
        fig.patch.set_facecolor(palette.background_hex)
        ax.set_facecolor(palette.background_hex)

        ctx = RenderContext(doc)
        cfg = Configuration(
            background_policy=BackgroundPolicy.CUSTOM,
            custom_bg_color=palette.background_hex,
            color_policy=ColorPolicy.COLOR,
            lineweight_scaling=1.15,
            min_lineweight=0.22,
        )
        backend = MatplotlibBackend(ax, adjust_figure=False)
        Frontend(ctx, backend, config=cfg).draw_layout(msp, finalize=True)

        ax.set_aspect("equal", adjustable="datalim")
        ax.autoscale_view()

        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        span_x = max(1.0, x1 - x0)
        span_y = max(1.0, y1 - y0)
        pad_x = span_x * margin_ratio
        pad_y = span_y * margin_ratio
        ax.set_xlim(x0 - pad_x, x1 + pad_x)
        ax.set_ylim(y0 - pad_y, y1 + pad_y)

        if show_grid and theme in ("dark_blueprint", "swiss_paper"):
            # Subtle architectural background coordinate grid behind all CAD entities
            gx0, gx1 = ax.get_xlim()
            gy0, gy1 = ax.get_ylim()
            raw_step = max(span_x, span_y) / 22.0
            mag = 10.0 ** int(f"{raw_step:e}".split("e")[1])
            step = mag
            for factor in (1.0, 2.0, 5.0, 10.0):
                if mag * factor >= raw_step:
                    step = mag * factor
                    break

            gx = (int(gx0 // step)) * step
            while gx <= gx1:
                ax.axvline(gx, color=palette.grid_hex, linewidth=0.35, zorder=-10, alpha=0.65)
                gx += step
            gy = (int(gy0 // step)) * step
            while gy <= gy1:
                ax.axhline(gy, color=palette.grid_hex, linewidth=0.35, zorder=-10, alpha=0.65)
                gy += step

        ax.axis("off")
        fig.savefig(
            out,
            format=ext.lstrip("."),
            dpi=dpi,
            facecolor=palette.background_hex,
            edgecolor="none",
            bbox_inches="tight",
            pad_inches=0.22,
        )
        plt.close(fig)
    finally:
        for layer in doc.layers:
            orig_rgb = saved_rgbs.get(layer.dxf.name)
            if orig_rgb is not None:
                layer.rgb = orig_rgb

    return out


def render_dxf_file(
    dxf_path: str | Path,
    output_path: str | Path,
    theme: RenderThemeName = "dark_blueprint",
    dpi: int = 300,
    show_grid: bool = True,
) -> Path:
    """Load a DXF file from disk and render it to PNG, SVG, or PDF."""
    doc = ezdxf.readfile(Path(dxf_path))
    return render_dxf_document(doc, output_path, theme=theme, dpi=dpi, show_grid=show_grid)
