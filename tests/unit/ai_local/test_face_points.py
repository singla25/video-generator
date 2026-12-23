"""G8: face boxes and points come from the MediaPipe mesh, not from S3FD/FAN."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any

import pytest

from vidgen.infrastructure.local_ai.errors import LocalAiError
from vidgen.infrastructure.local_ai.face_points import (
    MESH_68,
    PLACEHOLDER,
    FaceFinder,
    box_from_points,
)
from vidgen.infrastructure.local_ai.lips import LIP_POINTS


class Frame:
    shape = (200, 100, 3)


def mesh(chin: float = 0.8, nose: float = 0.6) -> list[tuple[float, float]]:
    """478 points: everything mid-face, then the chin, both sides and the nose middle."""
    points = [(0.5, 0.5)] * 478
    points[152] = (0.5, chin)
    points[234], points[454] = (0.2, 0.5), (0.8, 0.5)
    points[MESH_68[29]] = (0.5, nose)
    return points


def finder(result: list[tuple[float, float]] | None) -> FaceFinder:
    return FaceFinder(Path("unused"), detector=lambda _: result)


def test_the_68_points_are_distinct_mesh_points_and_the_lips_are_the_last_20() -> None:
    assert len(MESH_68) == len(set(MESH_68)) == 68
    assert all(0 <= index < 468 for index in MESH_68)
    assert len(MESH_68[LIP_POINTS]) == 20
    assert {61, 291, 0, 17, 13, 14} <= set(MESH_68[LIP_POINTS])  # corners, top and bottom


def test_points_are_in_pixels() -> None:
    points = finder(mesh())._kp(Frame())
    assert points is not None
    assert points[8] == (50, 160)  # the chin


def test_the_box_spans_the_face_and_mirrors_the_lower_half_above_the_nose() -> None:
    points = finder(mesh())._kp(Frame())
    assert points is not None
    assert box_from_points(points) == (20, 80, 80, 160)  # nose at 120, chin at 160


def test_a_face_at_the_edge_is_clipped_and_an_empty_box_is_refused() -> None:
    assert box_from_points([(-5, 10)] * 29 + [(30, 20)] * 38 + [(30, 90)]) == (0, 0, 30, 90)
    assert box_from_points([(10, 10)] * 68) is None


@pytest.mark.parametrize(("found", "expected"), [(mesh(), (20, 80, 80, 160)), (None, PLACEHOLDER)])
def test_every_frame_gets_a_box_or_the_placeholder(
    monkeypatch: pytest.MonkeyPatch, found: Any, expected: tuple[float, ...]
) -> None:
    faces = finder(found)
    monkeypatch.setattr(faces, "read_imgs", lambda names: [Frame() for _ in names])
    boxes, frames = faces.get_landmark_and_bbox(["a", "b"], 0)
    assert boxes == [expected, expected]
    assert len(frames) == 2


def test_a_missing_model_says_how_to_get_it(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("cv2", "mediapipe", "mediapipe.tasks", "mediapipe.tasks.python"):
        module = types.ModuleType(name)
        module.__dict__.update(BaseOptions=object, vision=object)
        monkeypatch.setitem(sys.modules, name, module)
    with pytest.raises(LocalAiError, match="setup_musetalk"):
        FaceFinder(Path("/nonexistent/face.task"))


def test_a_face_past_the_right_or_bottom_edge_stays_inside_the_frame() -> None:
    points = [(10, 10)] * 29 + [(120, 150)] * 38 + [(120, 260)]
    assert box_from_points(points, width=100, height=200) == (10, 40, 100, 200)


def test_the_finder_clips_to_the_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    faces = finder(mesh(chin=1.2))
    monkeypatch.setattr(faces, "read_imgs", lambda names: [Frame() for _ in names])
    boxes, _ = faces.get_landmark_and_bbox(["a"], 0)
    assert boxes[0][3] == Frame.shape[0]
