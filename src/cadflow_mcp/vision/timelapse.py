"""Step-by-Step CAD Evolution Timelapse Recorder & Exporter (MP4 & Crisp Quantized GIF)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image as PILImage

from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.models import MediaAsset, RenderThemeName
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState


def timelapse_start(
    session_name: str = "cadflow_evolution",
    theme: RenderThemeName = "dark_blueprint",
    auto_capture_on_tools: bool = True,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Initialize a new CAD timelapse recording session."""
    st = state or GLOBAL_STATE
    st.timelapse_session_name = session_name
    st.timelapse_theme = theme
    st.timelapse_frames.clear()
    st.timelapse_active = auto_capture_on_tools
    return {
        "status": "recording_started",
        "session_name": session_name,
        "theme": theme,
        "auto_capture_on_tools": auto_capture_on_tools,
    }


def capture_timelapse_step(
    state: CADFlowSessionState | None = None,
    dpi: int = 160,
) -> Path | None:
    """Capture the current CAD drawing state as the next sequential timelapse frame."""
    st = state or GLOBAL_STATE
    stats = st.backend.get_drawing_stats()
    if stats.get("entity_count", 0) == 0:
        return None

    frames_dir = st.media_dir / f"frames_{st.timelapse_session_name}"
    frames_dir.mkdir(parents=True, exist_ok=True)
    idx = len(st.timelapse_frames) + 1
    frame_path = frames_dir / f"frame_{idx:04d}.png"
    render_dxf_document(
        st.backend.export_ezdxf_doc(),
        frame_path,
        theme=st.timelapse_theme,
        dpi=dpi,
        show_grid=True,
    )
    st.timelapse_frames.append(frame_path)
    return frame_path


def _normalize_frame_size(paths: list[Path], target_size: tuple[int, int] = (1280, 860)) -> list[PILImage.Image]:
    """Letterbox all rendered frames onto a uniform Obsidian/Paper canvas so GIF/MP4 never jitter."""
    tw, th = target_size
    normalized: list[PILImage.Image] = []
    for p in paths:
        if not p.exists():
            continue
        with PILImage.open(p) as im:
            rgb = im.convert("RGB")
            bg_pixel = rgb.getpixel((2, 2))
            canvas = PILImage.new("RGB", (tw, th), bg_pixel)
            scale = min(tw / rgb.width, th / rgb.height)
            nw, nh = max(1, int(rgb.width * scale)), max(1, int(rgb.height * scale))
            resized = rgb.resize((nw, nh), PILImage.Resampling.LANCZOS)
            canvas.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
            normalized.append(canvas)
    return normalized


def timelapse_export(
    fps: int = 12,
    export_format: str = "gif",
    output_path: str | Path | None = None,
    target_size: tuple[int, int] = (1200, 800),
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Compile recorded timelapse frames into an ultra-clean .gif or .mp4 file."""
    st = state or GLOBAL_STATE
    st.timelapse_active = False

    if not st.timelapse_frames:
        capture_timelapse_step(st)
    if not st.timelapse_frames:
        raise ValueError("No timelapse frames available to export. Draw entities first.")

    fmt = export_format.lower().strip().lstrip(".")
    if fmt not in ("gif", "mp4"):
        raise ValueError("export_format must be 'gif' or 'mp4'.")

    out = Path(output_path) if output_path else (st.media_dir / f"{st.timelapse_session_name}.{fmt}")
    out.parent.mkdir(parents=True, exist_ok=True)

    frames = _normalize_frame_size(st.timelapse_frames, target_size=target_size)
    if not frames:
        raise ValueError("Failed to load captured timelapse frames.")

    eff_fps = max(1, int(fps))

    if fmt == "gif":
        # Hold final architectural reveal frame longer for polished presentation
        durations = [max(40, int(1000 / eff_fps))] * len(frames)
        durations[-1] = max(1200, durations[-1] * 6)
        paletted = [f.quantize(colors=128, method=PILImage.Quantize.MEDIANCUT) for f in frames]
        paletted[0].save(
            out,
            save_all=True,
            append_images=paletted[1:],
            duration=durations,
            loop=0,
            optimize=True,
        )
        st.record_media(
            MediaAsset(
                kind="timelapse_gif",
                title=f"Timelapse GIF ({len(frames)} frames)",
                path=str(out),
                filename=out.name,
            )
        )
    else:
        tw, th = target_size
        # Ensure even dimensions for video encoders
        tw, th = (tw // 2) * 2, (th // 2) * 2
        fourcc = cv2.VideoWriter.fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out), fourcc, float(eff_fps), (tw, th))
        try:
            for pil_f in frames:
                arr_rgb = np.array(pil_f.resize((tw, th), PILImage.Resampling.LANCZOS))
                arr_bgr = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2BGR)
                writer.write(arr_bgr)
            # Hold final reveal frame for 1 second
            final_bgr = cv2.cvtColor(
                np.array(frames[-1].resize((tw, th), PILImage.Resampling.LANCZOS)),
                cv2.COLOR_RGB2BGR,
            )
            for _ in range(eff_fps):
                writer.write(final_bgr)
        finally:
            writer.release()

        st.record_media(
            MediaAsset(
                kind="timelapse_mp4",
                title=f"Timelapse MP4 ({len(frames)} frames)",
                path=str(out),
                filename=out.name,
            )
        )

    return {
        "format": fmt,
        "fps": eff_fps,
        "frames_compiled": len(frames),
        "output_path": str(out),
        "size_bytes": out.stat().st_size if out.exists() else 0,
    }
