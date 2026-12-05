"""Generative & Parametric Improvisation Engine (Voronoi, Kinetic Wave Louvers, Diagrid Pavilion, Furniture + AutoLISP)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy.spatial import Voronoi

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.models import Point2D


def _clip_polygon_to_box(
    poly: list[tuple[float, float]],
    xmin: float,
    ymin: float,
    xmax: float,
    ymax: float,
) -> list[tuple[float, float]]:
    """Sutherland-Hodgman 2D polygon clipper against an axis-aligned rectangular frame."""

    def clip_edge(pts: list[tuple[float, float]], inside_fn: Any, intersect_fn: Any) -> list[tuple[float, float]]:
        if not pts:
            return []
        out: list[tuple[float, float]] = []
        s = pts[-1]
        for e in pts:
            if inside_fn(e):
                if not inside_fn(s):
                    out.append(intersect_fn(s, e))
                out.append(e)
            elif inside_fn(s):
                out.append(intersect_fn(s, e))
            s = e
        return out

    res = poly
    res = clip_edge(
        res,
        lambda p: p[0] >= xmin,
        lambda p1, p2: (xmin, p1[1] + (p2[1] - p1[1]) * (xmin - p1[0]) / ((p2[0] - p1[0]) or 1e-9)),
    )
    res = clip_edge(
        res,
        lambda p: p[0] <= xmax,
        lambda p1, p2: (xmax, p1[1] + (p2[1] - p1[1]) * (xmax - p1[0]) / ((p2[0] - p1[0]) or 1e-9)),
    )
    res = clip_edge(
        res,
        lambda p: p[1] >= ymin,
        lambda p1, p2: (p1[0] + (p2[0] - p1[0]) * (ymin - p1[1]) / ((p2[1] - p1[1]) or 1e-9), ymin),
    )
    res = clip_edge(
        res,
        lambda p: p[1] <= ymax,
        lambda p1, p2: (p1[0] + (p2[0] - p1[0]) * (ymax - p1[1]) / ((p2[1] - p1[1]) or 1e-9), ymax),
    )
    return res


def improvise_parametric_design(
    backend: BackendInterface,
    pattern: str = "voronoi_facade",
    width: float = 18.0,
    height: float = 10.0,
    density: int = 42,
    seed: int = 42,
    attractor: Point2D | None = None,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a bespoke parametric architectural/structural artwork with attractor modulation and companion AutoLISP code."""
    ox, oy = float(origin[0]), float(origin[1])
    w = max(3.0, float(width))
    h = max(2.0, float(height))
    n = max(12, min(220, int(density)))
    rng = np.random.default_rng(seed)

    att_x, att_y = attractor if attractor is not None else (ox + w * 0.62, oy + h * 0.58)
    max_diag = math.hypot(w, h)
    mode = pattern.lower().strip()

    # Outer structural frame
    backend.draw_rectangle((ox, oy), (ox + w, oy + h), layer="A-WALL")
    backend.draw_rectangle((ox - 0.18, oy - 0.18), (ox + w + 0.18, oy + h + 0.18), layer="S-COLS")

    elements_created = 0

    if mode == "voronoi_facade":
        # Phyllotaxis + jittered seed distribution + mirrored ghost seeds for clean boundary cells
        pts_inner = np.column_stack(
            [
                ox + rng.uniform(0.06 * w, 0.94 * w, size=n),
                oy + rng.uniform(0.06 * h, 0.94 * h, size=n),
            ]
        )
        ghost_left = np.column_stack([2 * ox - pts_inner[:, 0], pts_inner[:, 1]])
        ghost_right = np.column_stack([2 * (ox + w) - pts_inner[:, 0], pts_inner[:, 1]])
        ghost_bot = np.column_stack([pts_inner[:, 0], 2 * oy - pts_inner[:, 1]])
        ghost_top = np.column_stack([pts_inner[:, 0], 2 * (oy + h) - pts_inner[:, 1]])
        all_pts = np.vstack([pts_inner, ghost_left, ghost_right, ghost_bot, ghost_top])

        vor = Voronoi(all_pts)
        for idx in range(n):
            region_idx = vor.point_region[idx]
            region = vor.regions[region_idx]
            if not region or -1 in region:
                continue
            raw_poly = [(float(vor.vertices[v, 0]), float(vor.vertices[v, 1])) for v in region]
            clipped = _clip_polygon_to_box(raw_poly, ox + 0.12, oy + 0.12, ox + w - 0.12, oy + h - 0.12)
            if len(clipped) < 3:
                continue

            cx = sum(p[0] for p in clipped) / len(clipped)
            cy = sum(p[1] for p in clipped) / len(clipped)
            dist_ratio = min(1.0, math.hypot(cx - att_x, cy - att_y) / (max_diag * 0.65))

            # Outer structural cell rib
            backend.draw_lwpolyline(clipped, closed=True, layer="P-IMPROV")
            # Attractor-driven inner perforated aperture
            aperture_scale = 0.32 + 0.48 * (1.0 - dist_ratio)
            inner_cell = [(cx + (px - cx) * aperture_scale, cy + (py - cy) * aperture_scale) for px, py in clipped]
            backend.draw_lwpolyline(inner_cell, closed=True, layer="A-WIND")
            elements_created += 2

        # Attractor focal ring marker
        backend.draw_circle((att_x, att_y), 0.22, layer="E-POWR")
        backend.draw_circle((att_x, att_y), 0.44, layer="S-GRID")

    elif mode == "kinetic_wave_louvers":
        cols = max(16, n)
        rows = max(10, int(n * 0.55))
        dx = w / cols
        dy = h / rows
        for r in range(rows):
            wave_pts: list[tuple[float, float]] = []
            y_base = oy + (r + 0.5) * dy
            for c in range(cols + 1):
                x_cur = ox + c * dx
                d_att = math.hypot(x_cur - att_x, y_base - att_y)
                amp = dy * 0.42 * math.exp(-d_att / (max_diag * 0.38))
                phase = (x_cur - ox) / w * 4.0 * math.pi + r * 0.35
                y_mod = y_base + amp * math.sin(phase)
                wave_pts.append((x_cur, max(oy + 0.1, min(oy + h - 0.1, y_mod))))
            backend.draw_spline(wave_pts, layer="P-IMPROV")
            elements_created += 1

        # Vertical structural mullions
        for m_idx in range(1, 8):
            mx = ox + w * (m_idx / 8.0)
            backend.draw_line((mx, oy), (mx, oy + h), layer="S-GRID", linetype="CENTER")

    elif mode == "diagrid_pavilion":
        nx = max(6, int(math.sqrt(n) * 1.6))
        ny = max(4, int(math.sqrt(n)))
        dx = w / nx
        dy = h / ny

        def _warped_node(ix: int, iy: int) -> tuple[float, float]:
            bx = ox + ix * dx
            by = oy + iy * dy
            # Subtle catenary dome distortion away from perimeter
            edge_factor = math.sin(math.pi * ix / nx) * math.sin(math.pi * iy / ny)
            ang = math.atan2(by - att_y, bx - att_x)
            shift = 0.28 * min(dx, dy) * edge_factor
            return (bx + shift * math.cos(ang), by + shift * math.sin(ang))

        for ix in range(nx):
            for iy in range(ny):
                p00 = _warped_node(ix, iy)
                p10 = _warped_node(ix + 1, iy)
                p11 = _warped_node(ix + 1, iy + 1)
                p01 = _warped_node(ix, iy + 1)
                backend.draw_line(p00, p11, layer="P-IMPROV")
                backend.draw_line(p10, p01, layer="P-IMPROV")
                cx = (p00[0] + p10[0] + p11[0] + p01[0]) * 0.25
                cy = (p00[1] + p10[1] + p11[1] + p01[1]) * 0.25
                backend.draw_circle((cx, cy), min(dx, dy) * 0.08, layer="A-DOOR")
                elements_created += 3

    else:  # parametric_furniture (Sculptural slatted ergonomic bench / pavilion rib)
        ribs = max(18, n)
        dx = w / (ribs - 1)
        for i in range(ribs):
            t = i / (ribs - 1)
            rx = ox + i * dx
            seat_h = h * (0.28 + 0.08 * math.sin(t * math.pi * 2.0))
            back_h = h * (0.62 + 0.26 * math.sin(t * math.pi))
            seat_depth = h * (0.35 + 0.12 * math.cos(t * math.pi))
            rib_poly = [
                (rx, oy),
                (rx + dx * 0.42, oy),
                (rx + dx * 0.42, oy + seat_h),
                (rx + dx * 0.18, oy + back_h),
                (rx, oy + seat_depth),
            ]
            backend.draw_lwpolyline(rib_poly, closed=True, layer="P-IMPROV")
            elements_created += 1

    # Technical annotation & overall dimensions
    backend.add_linear_dimension((ox, oy), (ox + w, oy), base_offset=-0.75, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox, oy + h), base_offset=0.75, angle=90.0, layer="A-DIMS")
    backend.add_text(
        f"CADFLOW GENERATIVE STUDIO // {mode.upper()} // DENSITY={n} SEED={seed}",
        (ox, oy + h + 0.42),
        height=max(0.18, w * 0.015),
        layer="T-NOTE",
    )

    lisp_snippet = (
        f";; CADFlow Generative Companion Script ({mode})\n"
        f"(defun c:cadflow_improv (/ i x y)\n"
        f'  (command "_.-LAYER" "_M" "P-IMPROV" "_C" "4" "" "")\n'
        f"  (setq i 0)\n"
        f"  (repeat {min(24, n)}\n"
        f"    (setq x (+ {ox:.2f} (* i {(w / min(24, n)):.3f})))\n"
        f"    (setq y (+ {oy:.2f} (* {h * 0.5:.2f} (+ 1.0 (sin (* i 0.45))))))\n"
        f'    (command "_CIRCLE" (list x y 0.0) {(min(w, h) * 0.025):.3f})\n'
        f"    (setq i (1+ i))\n"
        f"  )\n"
        f"  (princ)\n"
        f")"
    )

    return {
        "pattern": mode,
        "dimensions_m": [w, h],
        "density": n,
        "attractor": [round(att_x, 3), round(att_y, 3)],
        "elements_created": elements_created,
        "generated_autolisp": lisp_snippet,
    }
