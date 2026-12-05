"""Tests for OpenCV Image/Video Vectorization, Visual Feedback, and MP4/GIF Timelapse Export."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.state import CADFlowSessionState
from cadflow_mcp.vision.timelapse import (
    capture_timelapse_step,
    timelapse_export,
    timelapse_start,
)
from cadflow_mcp.vision.vectorizer import (
    capture_visual_feedback,
    image_to_cad_vector,
    video_to_cad_sketch,
)


def test_image_and_video_to_cad_vectorization(
    dxf_backend: DxfBackend,
    session_state: CADFlowSessionState,
    tmp_path: Path,
) -> None:
    # 1. Create synthetic high-contrast architectural sketch PNG
    canvas = np.full((320, 480, 3), 255, dtype=np.uint8)
    cv2.rectangle(canvas, (40, 40), (440, 280), (0, 0, 0), 3)
    cv2.line(canvas, (220, 40), (220, 200), (0, 0, 0), 2)
    cv2.circle(canvas, (330, 160), 45, (0, 0, 0), 2)
    sketch_img = tmp_path / "sketch_plan.png"
    cv2.imwrite(str(sketch_img), canvas)

    img_res = image_to_cad_vector(dxf_backend, sketch_img, scale_factor=0.02, target_layer="I-TRACE")
    assert img_res["polylines_vectorized"] >= 2

    # 2. Create synthetic 12-frame MP4 video
    vid_path = tmp_path / "walkthrough.mp4"
    writer = cv2.VideoWriter(str(vid_path), cv2.VideoWriter_fourcc(*"mp4v"), 6.0, (480, 320))
    for k in range(12):
        frame = canvas.copy()
        cv2.rectangle(frame, (60 + k * 5, 70), (160 + k * 5, 190), (0, 0, 0), 2)
        writer.write(frame)
    writer.release()

    vid_res = video_to_cad_sketch(
        dxf_backend,
        vid_path,
        sample_fps=2.0,
        perspective_correct=True,
        target_layer="V-TRACE",
        state=session_state,
    )
    assert vid_res["keyframes_extracted"] >= 2
    assert vid_res["polylines_created"] >= 4

    fb_png = capture_visual_feedback(dxf_backend, theme="dark_blueprint", state=session_state)
    assert fb_png.exists() and fb_png.stat().st_size > 1500


def test_timelapse_gif_and_mp4_pipeline(
    dxf_backend: DxfBackend,
    session_state: CADFlowSessionState,
    tmp_path: Path,
) -> None:
    timelapse_start(session_name="unit_tl", theme="dark_blueprint", state=session_state)
    dxf_backend.draw_rectangle((0, 0), (10, 6), layer="A-WALL")
    capture_timelapse_step(session_state, dpi=90)
    dxf_backend.draw_circle((5, 3), 1.8, layer="A-DOOR")
    capture_timelapse_step(session_state, dpi=90)

    gif_res = timelapse_export(
        fps=6,
        export_format="gif",
        output_path=tmp_path / "demo.gif",
        target_size=(640, 420),
        state=session_state,
    )
    assert Path(gif_res["output_path"]).exists()
    assert gif_res["frames_compiled"] == 2

    mp4_res = timelapse_export(
        fps=6,
        export_format="mp4",
        output_path=tmp_path / "demo.mp4",
        target_size=(640, 420),
        state=session_state,
    )
    assert Path(mp4_res["output_path"]).exists()
    assert mp4_res["size_bytes"] > 1000
