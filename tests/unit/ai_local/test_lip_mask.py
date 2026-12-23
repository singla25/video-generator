"""The paste follows the lips when their outline is known, so the moustache stays. Needs cv2."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

np = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")

from vidgen.infrastructure.local_ai.compositing import composite_mouth  # noqa: E402
from vidgen.infrastructure.local_ai.lips import LipCache, lips_for  # noqa: E402

BOX = (40, 30, 168, 190)  # 128 x 160 face box inside a 240 x 200 frame
CENTRE = (104, 144)  # middle of the mouth in frame coordinates
AXES = (30, 22)  # an open mouth


def lip_points() -> list[tuple[int, int]]:
    ring = cv2.ellipse2Poly(CENTRE, AXES, 0, 0, 359, 18)
    return [(int(x), int(y)) for x, y in ring]


def face_with_moustache() -> np.ndarray:
    frame = np.full((200, 240, 3), 120, np.uint8)
    cv2.ellipse(frame, CENTRE, AXES, 0, 0, 360, (20, 20, 20), -1)
    frame[108:116:2, 76:132] = 40  # hairs, above the upper lip at y = 122
    return frame


SKIN = np.full((160, 128, 3), 120, np.uint8)


def test_the_moustache_above_the_lips_is_left_alone() -> None:
    frame = face_with_moustache()
    result = composite_mouth(frame, SKIN, BOX, lips=lip_points())
    moustache = (slice(108, 114), slice(76, 132))
    assert float(np.abs(result[moustache].astype(int) - frame[moustache]).mean()) < 3


def test_the_old_open_mouth_does_not_show_through() -> None:
    result = composite_mouth(face_with_moustache(), SKIN, BOX, lips=lip_points())
    inside = np.zeros((200, 240), np.uint8)
    cv2.ellipse(inside, CENTRE, AXES, 0, 0, 360, 1, -1)
    assert float(np.abs(result.astype(int) - 120)[inside > 0].mean()) < 6


def test_without_lip_points_the_ellipse_is_used() -> None:
    frame = face_with_moustache()
    assert np.array_equal(
        composite_mouth(frame, SKIN, BOX), composite_mouth(frame, SKIN, BOX, lips=None)
    )


def finder(points: object, calls: list[str]) -> SimpleNamespace:
    def _kp(image: object) -> object:
        calls.append("x")
        return points

    return SimpleNamespace(_kp=_kp)


def test_lips_are_points_48_to_67_and_searched_once(tmp_path: Path) -> None:
    points = np.arange(136).reshape(68, 2)
    calls: list[str] = []
    frames = [np.zeros((4, 4, 3))] * 3
    found = lips_for(LipCache(tmp_path), finder(points, calls), "k", frames)
    again = lips_for(LipCache(tmp_path), finder(points, calls), "k", frames)
    assert found == again
    assert found[0] == [(int(x), int(y)) for x, y in points[48:68]]
    assert len(calls) == 3


def test_a_longer_request_searches_only_the_new_frames(tmp_path: Path) -> None:
    calls: list[str] = []
    cache = LipCache(tmp_path)
    lips_for(cache, finder(None, calls), "k", [1, 2])
    assert lips_for(cache, finder(None, calls), "k", [1, 2, 3]) == [None, None, None]
    assert len(calls) == 3


def test_a_model_without_a_point_finder_gives_no_lips(tmp_path: Path) -> None:
    assert lips_for(LipCache(tmp_path), SimpleNamespace(), "k", [1, 2]) == [None, None]
    assert not list(tmp_path.iterdir())


def test_a_broken_cache_file_is_searched_again(tmp_path: Path) -> None:
    (tmp_path / "k-lips.json").write_text("not json")
    calls: list[str] = []
    assert lips_for(LipCache(tmp_path), finder(None, calls), "k", [1]) == [None]
    assert calls
