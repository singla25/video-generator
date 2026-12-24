"""LatentSync's face finder, on MediaPipe instead of InsightFace.

InsightFace's models are for non-commercial research only. LatentSync uses them for one thing:
three points (both brow centres and the nose centre) that line the face up before the model sees
it. This file supplies those points from MediaPipe's face mesh, in the 106-point layout
LatentSync reads. It runs in LatentSync's virtualenv, so it imports nothing from the app.
"""

# mypy: the libraries imported inside functions exist only in LatentSync's virtualenv.
from __future__ import annotations

import sys
import types
from collections.abc import Callable, MutableMapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any

MODEL_FILE = Path("mediapipe") / "face_landmarker.task"  # inside LatentSync's weights folder
STUB_NAME = "latentsync.utils.face_detector"
MAX_FACES = 4
MIN_WIDTH, MIN_HEIGHT = 50, 80  # LatentSync's own limits for a usable face

# MediaPipe mesh points; "left" and "right" are as seen in the picture.
LEFT_BROW = (70, 63, 105, 66, 107, 46, 53, 52, 65, 55)
RIGHT_BROW = (300, 293, 334, 296, 336, 276, 283, 282, 295, 285)
NOSE = (4, 5, 48, 278)
# Where LatentSync looks for each centre in InsightFace's 106 points.
SLOTS = (
    (LEFT_BROW, (43, 48, 49, 51, 50)),
    (RIGHT_BROW, (101, 102, 103, 104, 105)),
    (NOSE, (74, 77, 83, 86)),
)

Mesh = Sequence[tuple[float, float]]
Box = tuple[int, int, int, int]
# An RGB frame in; one mesh per face out, as (x, y) shares of the frame.
Detect = Callable[[Any], Sequence[Mesh]]


class MediaPipeFaceDetector:
    """Stands in for LatentSync's ``FaceDetector``: a frame in, (box, 106 points) out."""

    def __init__(
        self, device: str = "cpu", *, model: Path | None = None, detect: Detect | None = None
    ) -> None:
        """``device`` is part of LatentSync's signature; MediaPipe always runs on the CPU."""
        if detect is None:
            if model is None or not model.is_file():
                raise FileNotFoundError(
                    "the face model is missing; see backend/scripts/latentsync/README.md"
                )
            detect = _landmarker(model)
        self._detect = detect

    def __call__(self, frame: Any, threshold: float = 0.5) -> tuple[Any, Any]:
        """The largest usable face, or (None, None). ``threshold`` is unused."""
        import numpy as np  # type: ignore[import-not-found,unused-ignore]

        height, width = frame.shape[0], frame.shape[1]
        best: tuple[int, Box, Mesh] | None = None
        for mesh in self._detect(frame):
            pixels = [(x * width, y * height) for x, y in mesh]
            xs, ys = [x for x, _ in pixels], [y for _, y in pixels]
            box = (
                max(int(min(xs)), 0),
                max(int(min(ys)), 0),
                min(int(max(xs)), width),
                min(int(max(ys)), height),
            )
            w, h = box[2] - box[0], box[3] - box[1]
            if w >= MIN_WIDTH and h >= MIN_HEIGHT and (best is None or w * h > best[0]):
                best = (w * h, box, pixels)
        if best is None:
            return None, None
        return best[1], np.array(_points_106(best[2]), dtype=np.int64)


def install(model: Path, modules: MutableMapping[str, types.ModuleType] = sys.modules) -> None:
    """Make LatentSync's ``from .face_detector import FaceDetector`` give the MediaPipe one.

    Call before importing anything from LatentSync, so InsightFace is never imported.
    """
    stub: Any = types.ModuleType(STUB_NAME)
    stub.FaceDetector = partial(MediaPipeFaceDetector, model=model)
    modules[STUB_NAME] = stub


def _points_106(pixels: Mesh) -> list[tuple[int, int]]:
    """The 106 points, filled only where LatentSync reads the three centres."""
    points = [(0, 0)] * 106
    for mesh_points, slots in SLOTS:
        centre = (
            round(sum(pixels[i][0] for i in mesh_points) / len(mesh_points)),
            round(sum(pixels[i][1] for i in mesh_points) / len(mesh_points)),
        )
        for slot in slots:
            points[slot] = centre
    return points


def _landmarker(model: Path) -> Detect:
    """The real MediaPipe face landmarker. ``model`` is read once, here."""
    import mediapipe  # type: ignore[import-not-found,unused-ignore]
    import numpy as np  # type: ignore[import-not-found,unused-ignore]
    from mediapipe.tasks.python import BaseOptions, vision  # type: ignore[import-not-found,unused-ignore]

    options = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=model.read_bytes()), num_faces=MAX_FACES
    )
    landmarker = vision.FaceLandmarker.create_from_options(options)

    def detect(frame: Any) -> Sequence[Mesh]:
        image = mediapipe.Image(
            image_format=mediapipe.ImageFormat.SRGB, data=np.ascontiguousarray(frame)
        )
        found = landmarker.detect(image).face_landmarks
        return [[(point.x, point.y) for point in face] for face in found]

    return detect
