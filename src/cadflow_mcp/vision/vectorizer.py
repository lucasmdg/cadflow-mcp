"""OpenCV Video & Blueprint Raster-to-Vector CAD Tracer and Multimodal Visual Feedback."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.models import MediaAsset, RenderThemeName
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState


def _order_quad_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def _perspective_rectify(gray: np.ndarray) -> np.ndarray:
    """Detect the dominant quadrilateral board/sheet if present and warp it orthogonal."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 45, 140)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return gray
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    img_area = float(gray.shape[0] * gray.shape[1])
    for cnt in contours[:4]:
        if cv2.contourArea(cnt) < img_area * 0.18:
            break
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.025 * peri, True)
        if len(approx) == 4:
            rect = _order_quad_points(approx.reshape(4, 2))
            w_top = float(np.linalg.norm(rect[1] - rect[0]))
            w_bot = float(np.linalg.norm(rect[2] - rect[3]))
            h_left = float(np.linalg.norm(rect[3] - rect[0]))
            h_right = float(np.linalg.norm(rect[2] - rect[1]))
            max_w = max(64, int(max(w_top, w_bot)))
            max_h = max(64, int(max(h_left, h_right)))
            dst = np.array(
                [[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]],
                dtype="float32",
            )
            mat = cv2.getPerspectiveTransform(rect, dst)
            return cv2.warpPerspective(gray, mat, (max_w, max_h))
    return gray


def _extract_polylines_from_gray(
    gray: np.ndarray,
    edge_threshold: tuple[int, int] = (50, 150),
    simplify_epsilon: float = 2.0,
    scale_factor: float = 0.02,
    offset_x: float = 0.0,
) -> list[tuple[list[tuple[float, float]], bool]]:
    """Run Canny + approxPolyDP contour vectorization and flip Y into CAD Cartesian space."""
    h, _ = gray.shape[:2]
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(denoised, int(edge_threshold[0]), int(edge_threshold[1]))
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

    polylines: list[tuple[list[tuple[float, float]], bool]] = []
    for cnt in contours:
        arc_len = cv2.arcLength(cnt, False)
        if arc_len < 12.0:
            continue
        is_closed = bool(cv2.contourArea(cnt) > 36.0 and float(np.linalg.norm(cnt[0][0] - cnt[-1][0])) < 6.0)
        approx = cv2.approxPolyDP(cnt, max(0.5, float(simplify_epsilon)), is_closed)
        if len(approx) < 2:
            continue
        pts = [
            (
                round(offset_x + float(pt[0][0]) * scale_factor, 4),
                round(float(h - pt[0][1]) * scale_factor, 4),
            )
            for pt in approx
        ]
        polylines.append((pts, bool(is_closed and len(pts) >= 3)))
    return polylines


def image_to_cad_vector(
    backend: BackendInterface,
    image_path: str | Path,
    scale_factor: float = 0.02,
    edge_threshold: tuple[int, int] = (50, 150),
    simplify_epsilon: float = 2.0,
    target_layer: str = "I-TRACE",
) -> dict[str, Any]:
    """Convert a raster photograph/scan of a paper blueprint or sketch into clean editable CAD polylines."""
    src = Path(image_path)
    if not src.exists():
        raise FileNotFoundError(f"Image file not found: {src}")

    raw_bytes = np.fromfile(str(src), dtype=np.uint8)
    img = cv2.imdecode(raw_bytes, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Unable to decode raster image: {src}")

    polys = _extract_polylines_from_gray(
        img,
        edge_threshold=edge_threshold,
        simplify_epsilon=simplify_epsilon,
        scale_factor=scale_factor,
    )
    created = 0
    total_vertices = 0
    for pts, closed in polys:
        backend.draw_lwpolyline(pts, closed=closed, layer=target_layer)
        created += 1
        total_vertices += len(pts)

    return {
        "source_image": str(src),
        "image_resolution": [int(img.shape[1]), int(img.shape[0])],
        "target_layer": target_layer,
        "polylines_vectorized": created,
        "total_vertices": total_vertices,
        "scale_factor": scale_factor,
    }


def video_to_cad_sketch(
    backend: BackendInterface,
    video_path: str | Path,
    sample_fps: float = 1.0,
    edge_threshold: tuple[int, int] = (50, 150),
    simplify_epsilon: float = 2.0,
    perspective_correct: bool = False,
    target_layer: str = "V-TRACE",
    max_keyframes: int = 8,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Extract keyframes from a walkthrough/whiteboard/model video and vectorize crisp CAD polylines onto V-TRACE."""
    st = state or GLOBAL_STATE
    src = Path(video_path)
    if not src.exists():
        raise FileNotFoundError(f"Video file not found: {src}")

    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise ValueError(f"OpenCV could not open video stream: {src}")

    native_fps = cap.get(cv2.CAP_PROP_FPS)
    if not native_fps or native_fps <= 0:
        native_fps = 24.0
    frame_interval = max(1, int(round(native_fps / max(0.1, float(sample_fps)))))

    frame_idx = 0
    keyframes_processed = 0
    total_polylines = 0
    saved_preview: Path | None = None
    scale_u = 0.02

    try:
        while keyframes_processed < max_keyframes:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            if frame_idx % frame_interval == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if perspective_correct:
                    gray = _perspective_rectify(gray)

                frame_w = gray.shape[1] * scale_u
                x_offset = keyframes_processed * (frame_w * 1.12)
                polys = _extract_polylines_from_gray(
                    gray,
                    edge_threshold=edge_threshold,
                    simplify_epsilon=simplify_epsilon,
                    scale_factor=scale_u,
                    offset_x=x_offset,
                )
                for pts, closed in polys:
                    backend.draw_lwpolyline(pts, closed=closed, layer=target_layer)
                    total_polylines += 1

                # Subtle keyframe border & timestamp label
                fh = gray.shape[0] * scale_u
                backend.draw_rectangle((x_offset, 0.0), (x_offset + frame_w, fh), layer="S-GRID")
                t_sec = frame_idx / native_fps
                backend.add_text(
                    f"KF-{keyframes_processed+1:02d} @ {t_sec:.1f}s",
                    (x_offset, -0.35),
                    height=0.20,
                    layer="T-NOTE",
                )

                if saved_preview is None:
                    preview_file = st.media_dir / f"video_keyframe_{src.stem}.png"
                    cv2.imwrite(str(preview_file), frame)
                    saved_preview = preview_file
                    st.record_media(
                        MediaAsset(
                            kind="video_trace",
                            title=f"Video Keyframe ({src.name})",
                            path=str(preview_file),
                            filename=preview_file.name,
                        )
                    )
                keyframes_processed += 1
            frame_idx += 1
    finally:
        cap.release()

    return {
        "video_path": str(src),
        "native_fps": round(native_fps, 2),
        "sample_fps": sample_fps,
        "keyframes_extracted": keyframes_processed,
        "perspective_corrected": perspective_correct,
        "target_layer": target_layer,
        "polylines_created": total_polylines,
        "preview_frame": str(saved_preview) if saved_preview else None,
    }


def capture_visual_feedback(
    backend: BackendInterface,
    theme: RenderThemeName = "dark_blueprint",
    dpi: int = 200,
    state: CADFlowSessionState | None = None,
) -> Path:
    """Render the live CAD state to PNG so multimodal AI agents can visually inspect and self-correct drawings."""
    st = state or GLOBAL_STATE
    out_file = st.media_dir / f"visual_feedback_{theme}.png"
    doc = backend.export_ezdxf_doc()
    render_dxf_document(doc, out_file, theme=theme, dpi=dpi, show_grid=True)
    st.record_media(
        MediaAsset(
            kind="render_png",
            title=f"Visual Feedback ({theme})",
            path=str(out_file),
            filename=out_file.name,
        )
    )
    return out_file
