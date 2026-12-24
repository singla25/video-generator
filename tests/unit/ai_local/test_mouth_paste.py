"""Higher quality keeps the real frame and takes only the mouth from the model. Needs cv2."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

np = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")

from vidgen.infrastructure.local_ai.mouth_paste import paste_mouths  # noqa: E402

MOUTH = (104, 144)


def face_points() -> list[tuple[int, int]]:
    """68 points: a face from (40, 30) to (168, 190) with the lips around MOUTH."""
    points = [(104, 110)] * 68  # index 29 is the middle of the nose
    points[0], points[8], points[16] = (40, 110), (104, 190), (168, 110)
    ring = cv2.ellipse2Poly(MOUTH, (30, 18), 0, 0, 359, 18)
    for i in range(48, 68):
        x, y = ring[(i - 48) % len(ring)]
        points[i] = (int(x), int(y))
    return points


def finder(points: object) -> SimpleNamespace:
    return SimpleNamespace(_kp=lambda _frame: points)


def made_frame() -> np.ndarray:
    """A smooth face with a dark open mouth, as the model draws it."""
    frame = np.full((200, 240, 3), 140, np.uint8)
    cv2.ellipse(frame, MOUTH, (30, 18), 0, 0, 360, (20, 20, 20), -1)
    return frame


def folders(tmp_path: Path, originals: int = 1, made: int = 1) -> tuple[Path, Path]:
    real, model = tmp_path / "in", tmp_path / "made"
    real.mkdir()
    model.mkdir()
    stripes = np.full((200, 240, 3), 120, np.uint8)
    stripes[::2] = 160  # fine detail the model would smooth away
    for i in range(originals):
        cv2.imwrite(str(real / f"{i:08d}.png"), stripes)
    for i in range(made):
        cv2.imwrite(str(model / f"{i:08d}.png"), made_frame())
    return real, model


def read(folder: Path, i: int = 0) -> np.ndarray:
    return cv2.imread(str(folder / f"{i:08d}.png")).astype(int)


def test_away_from_the_mouth_the_frame_is_the_real_one(tmp_path: Path) -> None:
    real, model = folders(tmp_path)
    paste_mouths(real, model, finder(face_points()))
    result, original = read(model), read(real)
    assert np.array_equal(result[:100], original[:100])
    assert np.array_equal(result[:, :40], original[:, :40])


def test_the_mouth_comes_from_the_model(tmp_path: Path) -> None:
    real, model = folders(tmp_path)
    paste_mouths(real, model, finder(face_points()))
    x, y = MOUTH
    assert np.abs(read(model)[y - 4 : y + 4, x - 8 : x + 8] - 20).mean() < 45


def test_a_frame_without_a_face_stays_as_the_model_made_it(tmp_path: Path) -> None:
    real, model = folders(tmp_path)
    paste_mouths(real, model, finder(None))
    assert np.array_equal(read(model), made_frame())


def test_a_frame_without_an_original_stays_as_the_model_made_it(tmp_path: Path) -> None:
    real, model = folders(tmp_path, originals=1, made=2)
    paste_mouths(real, model, finder(face_points()))
    assert np.array_equal(read(model, 1), made_frame())
