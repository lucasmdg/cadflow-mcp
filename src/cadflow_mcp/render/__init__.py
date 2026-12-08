"""Unified Render Package: High-DPI PNG, Vector SVG, Multi-Page ISO PDF, Before/After Diff, and Standalone 3D HTML Viewer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image as PILImage
from PIL import ImageDraw

from cadflow_mcp.backends.renderer import render_dxf_document, render_dxf_file
from cadflow_mcp.models import RENDER_PALETTES, RenderThemeName


def render_multipage_pdf(
    docs_and_titles: list[tuple[Any, str]],
    output_pdf: str | Path,
    theme: RenderThemeName = "swiss_paper",
) -> Path:
    """Export multiple DXF layouts/sheets into a single vector multi-page PDF booklet."""
    out = Path(output_pdf)
    out.parent.mkdir(parents=True, exist_ok=True)
    pal = RENDER_PALETTES[theme]

    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    with PdfPages(out) as pdf:
        for idx, (doc, sheet_title) in enumerate(docs_and_titles, start=1):
            fig = plt.figure(figsize=(11.69, 8.27), dpi=200)  # ISO A4 Landscape
            ax = fig.add_axes((0.04, 0.06, 0.92, 0.88))
            fig.patch.set_facecolor(pal.background_hex)
            ax.set_facecolor(pal.background_hex)

            ctx = RenderContext(doc)
            cfg = Configuration(
                background_policy=BackgroundPolicy.CUSTOM,
                custom_bg_color=pal.background_hex,
                color_policy=ColorPolicy.COLOR,
                lineweight_scaling=1.1,
                min_lineweight=0.20,
            )
            Frontend(ctx, MatplotlibBackend(ax, adjust_figure=False), config=cfg).draw_layout(
                doc.modelspace(), finalize=True
            )
            ax.set_aspect("equal", adjustable="datalim")
            ax.autoscale_view()
            ax.axis("off")
            fig.suptitle(
                f"SHEET {idx:02d}/{len(docs_and_titles):02d}  //  {sheet_title}",
                color=pal.primary_stroke_hex,
                fontsize=9,
                x=0.04,
                ha="left",
            )
            pdf.savefig(fig, facecolor=pal.background_hex)
            plt.close(fig)
    return out


def render_before_after_comparison(
    before_png: str | Path,
    after_png: str | Path,
    output_png: str | Path,
    before_label: str = "BEFORE // REV A",
    after_label: str = "AFTER // REV B",
) -> Path:
    """Compose a side-by-side Swiss minimalist Before/After engineering comparison sheet."""
    out = Path(output_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    with PILImage.open(before_png) as im_a, PILImage.open(after_png) as im_b:
        w, h = 1440, 760
        half_w = (w - 36) // 2
        card_h = h - 76
        canvas = PILImage.new("RGB", (w, h), (9, 9, 11))
        drw = ImageDraw.Draw(canvas)

        for idx, (src_im, lbl, accent) in enumerate(
            [(im_a.convert("RGB"), before_label, (239, 68, 68)), (im_b.convert("RGB"), after_label, (16, 185, 129))]
        ):
            x0 = 12 + idx * (half_w + 12)
            drw.rectangle([x0, 52, x0 + half_w, 52 + card_h], fill=(18, 18, 21), outline=(36, 36, 41))
            drw.line([(x0, 52), (x0 + 120, 52)], fill=accent, width=2)
            drw.text((x0 + 10, 24), lbl, fill=(250, 250, 250))

            copy_im = src_im.copy()
            copy_im.thumbnail((half_w - 16, card_h - 16), PILImage.Resampling.LANCZOS)
            px = x0 + (half_w - copy_im.width) // 2
            py = 52 + (card_h - copy_im.height) // 2
            canvas.paste(copy_im, (px, py))

        canvas.save(out, optimize=True)
    return out


def export_standalone_3d_html_viewer(
    meshes: list[dict[str, Any]],
    output_html: str | Path,
    title: str = "CADFlow 3D Shareable Model Viewer",
) -> Path:
    """Generate a zero-server, self-contained WebGL/Canvas 3D isometric interactive HTML viewer."""
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    meshes_json = json.dumps(meshes, ensure_ascii=False)
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<style>
  body {{ margin:0; background:#09090B; color:#FAFAFA; font-family:Inter,system-ui,sans-serif; overflow:hidden; }}
  header {{ height:44px; padding:0 16px; background:#121215; border-bottom:1px solid #242429; display:flex; align-items:center; justify-content:space-between; font-size:12px; }}
  canvas {{ width:100vw; height:calc(100vh - 44px); display:block; cursor:grab; }}
</style>
</head>
<body>
<header><strong>{title}</strong><span style="font-family:monospace;color:#3B82F6;">DRAG TO ORBIT · WHEEL TO ZOOM</span></header>
<canvas id="c"></canvas>
<script>
const MESHES = {meshes_json};
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
let yaw = 0.65, pitch = 0.45, zoom = 24, drag = false, lx = 0, ly = 0;
function resize() {{ canvas.width = window.innerWidth; canvas.height = window.innerHeight - 44; draw(); }}
window.addEventListener('resize', resize);
canvas.onmousedown = e => {{ drag = true; lx = e.clientX; ly = e.clientY; }};
window.onmouseup = () => drag = false;
window.onmousemove = e => {{ if(!drag) return; yaw += (e.clientX - lx)*0.01; pitch = Math.max(-1.4, Math.min(1.4, pitch + (e.clientY - ly)*0.01)); lx = e.clientX; ly = e.clientY; draw(); }};
canvas.onwheel = e => {{ e.preventDefault(); zoom = Math.max(4, Math.min(160, zoom * (e.deltaY < 0 ? 1.12 : 0.89))); draw(); }};
function proj(v) {{
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const x1 = v[0]*cy - v[1]*sy, y1 = v[0]*sy + v[1]*cy;
  const z2 = v[2]*cp - y1*sp;
  return [canvas.width/2 + x1*zoom, canvas.height/2 - z2*zoom];
}}
function draw() {{
  ctx.fillStyle = '#09090B'; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.strokeStyle = '#3B82F6'; ctx.lineWidth = 1.1;
  for (const m of MESHES) {{
    ctx.strokeStyle = m.color || '#3B82F6';
    for (const f of (m.faces || [])) {{
      ctx.beginPath();
      f.forEach((vi, idx) => {{ const p = proj(m.vertices[vi]); if(idx===0) ctx.moveTo(p[0],p[1]); else ctx.lineTo(p[0],p[1]); }});
      ctx.closePath(); ctx.stroke();
    }}
  }}
}}
resize();
</script>
</body>
</html>"""
    out.write_text(html, encoding="utf-8")
    return out


__all__ = [
    "export_standalone_3d_html_viewer",
    "render_before_after_comparison",
    "render_dxf_document",
    "render_dxf_file",
    "render_multipage_pdf",
]
