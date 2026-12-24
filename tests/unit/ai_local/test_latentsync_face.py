"""LatentSync finds the face with MediaPipe instead of InsightFace (non-commercial weights)."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parents[3] / "backend" / "scripts"
STUB = "latentsync.utils.face_detector"
# The points LatentSync averages to line the face up (image left brow, right brow, nose).
LEFT, RIGHT, NOSE = [43, 48, 49, 51, 50], [101, 102, 103, 104, 105], [74, 77, 83, 86]


def load() -> Any:
    spec = importlib.util.spec_from_file_location("latentsync_face", SCRIPTS / "latentsync_face.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


face = load()


@pytest.fixture(autouse=True)
def fake_numpy(monkeypatch: pytest.MonkeyPatch) -> None:
    """NumPy belongs to the local AI libraries, which the test machine does not install."""
    fake: Any = types.ModuleType("numpy")
    fake.int64 = int
    fake.array = lambda values, dtype: list(values)
    monkeypatch.setitem(sys.modules, "numpy", fake)


class Frame:
    shape = (400, 600, 3)


def mesh(left: float, top: float, size: float) -> list[tuple[float, float]]:
    """478 points (shares of the frame) with brows and nose at known places in a face square."""
    points = [(left, top)] * 478
    points[1] = (left + size, top + size)  # opposite corner
    for index in face.LEFT_BROW:
        points[index] = (left + size * 0.25, top + size * 0.3)
    for index in face.RIGHT_BROW:
        points[index] = (left + size * 0.75, top + size * 0.3)
    for index in face.NOSE:
        points[index] = (left + size * 0.5, top + size * 0.6)
    return points


def finder(*faces: list[tuple[float, float]]) -> Any:
    return face.MediaPipeFaceDetector(detect=lambda _frame: list(faces))


def centre(points: Any, indices: list[int]) -> tuple[float, float]:
    return (
        sum(points[i][0] for i in indices) / len(indices),
        sum(points[i][1] for i in indices) / len(indices),
    )


def test_the_brow_and_nose_centres_land_where_latentsync_reads_them() -> None:
    box, points = finder(mesh(0.25, 0.25, 0.5))(Frame())

    assert box == (150, 100, 450, 300)
    assert len(points) == 106
    assert centre(points, LEFT) == (225, 160)
    assert centre(points, RIGHT) == (375, 160)
    assert centre(points, NOSE) == (300, 220)


def test_no_face_gives_nothing() -> None:
    assert finder()(Frame()) == (None, None)


def test_a_face_too_small_to_use_is_ignored() -> None:
    """Edge: LatentSync's own limit of 50 x 80 pixels."""
    assert finder(mesh(0.1, 0.1, 0.05))(Frame()) == (None, None)


def test_the_largest_face_wins() -> None:
    box, _ = finder(mesh(0.05, 0.05, 0.3), mesh(0.4, 0.3, 0.55))(Frame())

    assert box[0] == 240


def test_a_missing_model_says_what_to_do(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match=r"backend/scripts/latentsync/README\.md"):
        face.MediaPipeFaceDetector(model=tmp_path / "face_landmarker.task")


def test_latentsync_gets_this_detector_and_never_imports_insightface(tmp_path: Path) -> None:
    modules: dict[str, types.ModuleType] = {}

    face.install(tmp_path / "model.task", modules)

    stub: Any = modules[STUB]
    assert stub.FaceDetector.func is face.MediaPipeFaceDetector
    assert stub.FaceDetector.keywords == {"model": tmp_path / "model.task"}


@pytest.mark.parametrize("name", ["latentsync_mps.py", "latentsync_face.py"])
def test_the_scripts_do_not_import_insightface(name: str) -> None:
    source = (SCRIPTS / name).read_text()

    assert "import insightface" not in source
    assert "from insightface" not in source
    assert "insightface" not in (SCRIPTS / "latentsync" / "requirements.txt").read_text()
