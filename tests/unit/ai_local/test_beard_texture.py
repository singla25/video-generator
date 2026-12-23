"""A beard the new mouth did not move keeps its hairs, even inside the mouth area. Needs cv2."""

from __future__ import annotations

import pytest

np = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")

from vidgen.infrastructure.local_ai.compositing import composite_mouth  # noqa: E402

BOX = (40, 30, 168, 190)  # 128 x 160 face box inside a 240 x 200 frame
CENTRE = (104, 144)  # middle of the mouth in frame coordinates
AXES = (30, 12)
CHIN = (slice(160, 166), slice(88, 120))  # just under the lower lip, inside the mouth area


def lip_points() -> list[tuple[int, int]]:
    ring = cv2.ellipse2Poly(CENTRE, AXES, 0, 0, 359, 18)
    return [(int(x), int(y)) for x, y in ring]


def bearded_frame() -> np.ndarray:
    frame = np.full((200, 240, 3), 120, np.uint8)
    cv2.ellipse(frame, CENTRE, AXES, 0, 0, 360, (60, 60, 60), -1)
    noise = np.random.default_rng(3).integers(-35, 36, (30, 80, 1))
    frame[158:188, 64:144] = (120 + noise).astype(np.uint8)
    return frame


def smooth_face(frame: np.ndarray) -> np.ndarray:
    """What the model gives back: the same face without the hairs."""
    return cv2.GaussianBlur(frame, (0, 0), 2.5)[30:190, 40:168]


def texture(image: np.ndarray) -> float:
    grey = image[CHIN].astype(np.float32).mean(axis=2)
    return float(np.abs(grey - cv2.GaussianBlur(grey, (0, 0), 2)).mean())


def test_an_unmoved_beard_under_the_lip_keeps_its_hairs() -> None:
    frame = bearded_frame()
    result = composite_mouth(frame, smooth_face(frame), BOX, lips=lip_points())
    assert texture(result) > 0.8 * texture(frame)


def test_where_the_mouth_opened_over_the_beard_the_new_picture_wins() -> None:
    frame = bearded_frame()
    face = smooth_face(frame)
    face[128:138, 48:80] = 20  # the jaw dropped: dark mouth where the chin was
    result = composite_mouth(frame, face, BOX, lips=lip_points())
    assert float(result[CHIN].mean()) < 60
    assert texture(result) < 0.5 * texture(frame)
