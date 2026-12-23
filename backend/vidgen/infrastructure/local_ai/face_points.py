"""Face box and 68 face points for lip sync, from MediaPipe's face landmarker (G8).

Stands in for MuseTalk's own ``preprocessing`` module, which loads the S3FD and FAN weights
that have no stated licence. The box formula is the one MuseTalk applies to its 68 points:
full face width, the chin at the bottom, and as much above the middle of the nose as below.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from vidgen.infrastructure.local_ai.errors import LocalAiError

MODEL_FILE = Path("mediapipe") / "face_landmarker.task"  # inside MuseTalk's models folder
PLACEHOLDER = (0.0, 0.0, 0.0, 0.0)  # MuseTalk's marker for "no face in this frame"
NOSE_MIDDLE = 29

# Which of MediaPipe's 478 mesh points stands for each point of the 68-point face layout.
MESH_68 = (
    162, 234, 93, 58, 172, 136, 149, 148, 152, 377, 378, 365, 397, 288, 323, 454, 389,  # jaw
    71, 63, 105, 66, 107, 336, 296, 334, 293, 301,  # brows
    168, 197, 5, 4, 75, 97, 2, 326, 305,  # nose
    33, 160, 158, 133, 153, 144, 362, 385, 387, 263, 373, 380,  # eyes
    61, 39, 37, 0, 267, 269, 291, 405, 314, 17, 84, 181,  # outer lips
    78, 82, 13, 312, 308, 317, 14, 87,  # inner lips
)  # fmt: skip

Point = tuple[int, int]
# A BGR image in, the mesh as (x, y) shares of the frame out, or None without a face.
Detector = Callable[[Any], Sequence[tuple[float, float]] | None]


def box_from_points(
    points: Sequence[Point], width: int | None = None, height: int | None = None
) -> tuple[int, int, int, int] | None:
    """MuseTalk's face box for 68 points, kept inside the frame; None if it is empty."""
    xs, ys = [x for x, _ in points], [y for _, y in points]
    bottom = max(ys)
    top = points[NOSE_MIDDLE][1] - (bottom - points[NOSE_MIDDLE][1])
    right = max(xs) if width is None else min(max(xs), width)
    low = bottom if height is None else min(bottom, height)
    # The mesh can reach past the frame; the paste needs a box that lies wholly inside it.
    box = (max(min(xs), 0), max(top, 0), right, low)
    return box if box[2] > box[0] and box[3] > box[1] else None


class FaceFinder:
    """The parts of MuseTalk's ``preprocessing`` module that the app uses."""

    coord_placeholder = PLACEHOLDER

    def __init__(self, model: Path, detector: Detector | None = None) -> None:
        self._detect = detector or _mediapipe_detector(model)

    def _kp(self, frame: Any) -> list[Point] | None:
        """The 68 points of the face in ``frame``, in pixels; also used for the lip outline."""
        mesh = self._detect(frame)
        if mesh is None:
            return None
        height, width = frame.shape[0], frame.shape[1]
        return [(int(mesh[i][0] * width), int(mesh[i][1] * height)) for i in MESH_68]

    def read_imgs(self, names: Sequence[str]) -> list[Any]:
        """The frames of the given image files."""
        import cv2  # type: ignore[import-not-found,unused-ignore]

        return [cv2.imread(name) for name in names]

    def get_landmark_and_bbox(
        self, names: Sequence[str], upperbondrange: int = 0
    ) -> tuple[list[Any], list[Any]]:
        """One face box per frame (or the placeholder) and the frames themselves.

        ``upperbondrange`` is part of MuseTalk's signature; the app always passes 0.
        """
        frames = self.read_imgs(names)
        boxes: list[Any] = []
        for frame in frames:
            points = self._kp(frame)
            box = (
                None if points is None else box_from_points(points, frame.shape[1], frame.shape[0])
            )
            boxes.append(PLACEHOLDER if box is None else box)
        return boxes, frames


def _mediapipe_detector(model: Path) -> Detector:
    """The real face landmarker, run on the CPU. ``model`` is read once, here."""
    if not model.is_file():
        raise LocalAiError("the face model is missing; run backend/scripts/setup_musetalk.py again")
    import cv2  # type: ignore[import-not-found,unused-ignore]
    import mediapipe  # type: ignore[import-not-found,unused-ignore]
    from mediapipe.tasks.python import BaseOptions, vision  # type: ignore[import-not-found,unused-ignore]

    options = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=model.read_bytes()), num_faces=1
    )
    landmarker = vision.FaceLandmarker.create_from_options(options)

    def detect(frame: Any) -> Sequence[tuple[float, float]] | None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mediapipe.Image(image_format=mediapipe.ImageFormat.SRGB, data=rgb)
        found = landmarker.detect(image).face_landmarks
        return [(point.x, point.y) for point in found[0]] if found else None

    return detect
