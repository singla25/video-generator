"""Paste only the generated mouth back into a frame; keep every other pixel of the original.

MuseTalk generates the whole lower face (cheeks, jaw, beard) at 256 px, which comes out smooth
and slightly lighter than the real face. This module keeps the generated pixels only inside a
mouth ellipse, feathers its edge, restores the original's fine texture (beard) around the lips and
matches the generated colours to the original. Pure numpy/cv2; the model code decides when to call.
"""

from __future__ import annotations

from typing import Any

Box = tuple[int, int, int, int]

# Mouth ellipse as fractions of the face box (x1, y1, x2, y2 plus the model's bottom margin).
# The core must cover the original mouth at its widest open: any of it left outside gets the
# original's fine detail back, which shows as a second pair of lips.
MOUTH_CENTER_X = 0.50
MOUTH_CENTER_Y = 0.71
MOUTH_RADIUS_X = 0.34  # half width: lips plus the corners when the mouth opens wide
MOUTH_RADIUS_Y = 0.22
CORE_SHRINK = 0.85  # the inner ellipse (lips and teeth) keeps the generated texture entirely
FEATHER_FRACTION = 0.05  # Gaussian sigma of the mask edge, as a share of the box width
DETAIL_SIGMA_FRACTION = 0.015  # low-pass sigma for the texture split, share of the box width
MIN_SIGMA = 1.0
# With the lip outline known the mask follows it instead of the ellipse. Margins are shares of the
# box: little above (the moustache starts there), more below (the jaw drops to open the mouth).
LIP_MARGIN_UP = 0.02
LIP_MARGIN_SIDE = 0.04
LIP_MARGIN_DOWN = 0.09
LIP_RING = 0.03  # outer mask beyond the core
LIP_FEATHER_FRACTION = 0.012
# Where the new picture looks like the old one (grey levels, low-pass), nothing moved, so the
# original's texture (beard) stays even inside the mouth area.
UNMOVED_TOLERANCE = 30.0  # measured on a bearded face: median difference 30, no ghosting
MAX_COLOR_SHIFT = 40.0  # never shift colours by more than this per channel (guards bad frames)


def mouth_masks(width: int, height: int) -> tuple[Any, Any]:
    """Return ``(outer, core)`` float masks in 0..1 for a face box of ``width`` x ``height``."""
    import cv2  # type: ignore[import-not-found,unused-ignore]
    import numpy as np  # type: ignore[import-not-found,unused-ignore]

    centre = (round(width * MOUTH_CENTER_X), round(height * MOUTH_CENTER_Y))
    axes = (round(width * MOUTH_RADIUS_X), round(height * MOUTH_RADIUS_Y))
    sigma = max(MIN_SIGMA, width * FEATHER_FRACTION)
    masks = []
    for scale in (1.0, CORE_SHRINK):
        mask = np.zeros((height, width), dtype=np.float32)
        scaled = (max(1, round(axes[0] * scale)), max(1, round(axes[1] * scale)))
        cv2.ellipse(mask, centre, scaled, 0, 0, 360, 1.0, -1)
        masks.append(cv2.GaussianBlur(mask, (0, 0), sigma * scale))
    return masks[0], masks[1]


def lip_masks(width: int, height: int, lips: list[tuple[int, int]]) -> tuple[Any, Any]:
    """``(outer, core)`` masks around ``lips`` (points in box coordinates)."""
    import cv2  # type: ignore[import-not-found,unused-ignore]
    import numpy as np  # type: ignore[import-not-found,unused-ignore]

    side, up, down = width * LIP_MARGIN_SIDE, height * LIP_MARGIN_UP, height * LIP_MARGIN_DOWN
    shifts = [(0.0, -up), (-side, 0.0), (side, 0.0), (0.0, down)]
    points = np.array([(x + dx, y + dy) for x, y in lips for dx, dy in shifts], dtype=np.int32)
    solid = np.zeros((height, width), dtype=np.uint8)
    cv2.fillConvexPoly(solid, cv2.convexHull(points), 1)
    ring = 2 * max(1, round(width * LIP_RING)) + 1
    wide = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ring, ring)))
    sigma = max(MIN_SIGMA, width * LIP_FEATHER_FRACTION)
    outer = cv2.GaussianBlur(wide.astype(np.float32), (0, 0), sigma)
    core = cv2.GaussianBlur(solid.astype(np.float32), (0, 0), sigma)
    return outer, np.minimum(core, outer)


def _old_lips(width: int, height: int, lips: list[tuple[int, int]]) -> Any:
    """Soft mask of the original lips and teeth, whose detail must never come back."""
    import cv2  # type: ignore[import-not-found,unused-ignore]
    import numpy as np  # type: ignore[import-not-found,unused-ignore]

    solid = np.zeros((height, width), dtype=np.uint8)
    cv2.fillConvexPoly(solid, cv2.convexHull(np.array(lips, dtype=np.int32)), 1)
    ring = 2 * max(1, round(width * LIP_RING)) + 1
    wide = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ring, ring)))
    sigma = max(MIN_SIGMA, width * LIP_FEATHER_FRACTION)
    return cv2.GaussianBlur(wide.astype(np.float32), (0, 0), sigma)


def _unmoved(original_low: Any, generated_low: Any) -> Any:
    """1 where both pictures agree, falling to 0 where the face changed."""
    import numpy as np  # type: ignore[import-not-found,unused-ignore]

    difference = np.abs(original_low - generated_low).mean(axis=2)
    return np.clip(2.0 - difference / UNMOVED_TOLERANCE, 0.0, 1.0)


def _low_pass(image: Any, sigma: float) -> Any:
    import cv2  # type: ignore[import-not-found,unused-ignore]

    return cv2.GaussianBlur(image, (0, 0), sigma)


def _color_shift(original: Any, generated: Any, ring: Any) -> Any:
    """Per-channel mean offset original - generated, measured on the ring around the mouth."""
    import numpy as np  # type: ignore[import-not-found,unused-ignore]

    weights = ring[..., None]
    total = max(float(weights.sum()), 1e-6)
    shift = ((original - generated) * weights).sum(axis=(0, 1)) / total
    return np.clip(shift, -MAX_COLOR_SHIFT, MAX_COLOR_SHIFT)


def composite_mouth(
    original: Any, face: Any, box: Box, lips: list[tuple[int, int]] | None = None
) -> Any:
    """Return ``original`` with the generated ``face`` blended in around the mouth only.

    ``face`` has the size of ``box`` (the crop MuseTalk generated). Outside the outer mouth
    ellipse the result equals ``original`` exactly. Inside it, the low frequencies come from the
    colour-matched generated face and the high frequencies (beard texture) from the original,
    except in the core where the generated lips and teeth are kept as they are. ``lips`` (the
    original's lip points in frame coordinates) makes the mask follow them instead, and then the
    original's texture also stays in the core wherever the face did not move.
    """
    import numpy as np  # type: ignore[import-not-found,unused-ignore]

    x1, y1, x2, y2 = box
    height, width = y2 - y1, x2 - x1
    base = original[y1:y2, x1:x2].astype(np.float32)
    generated = face.astype(np.float32)
    local = [(x - x1, y - y1) for x, y in lips] if lips else []
    if local:
        outer, core = lip_masks(width, height, local)
    else:
        outer, core = mouth_masks(width, height)
    sigma = max(MIN_SIGMA, width * DETAIL_SIGMA_FRACTION)
    ring = np.clip(outer - core, 0.0, 1.0)
    generated = generated + _color_shift(base, generated, ring)
    core3, outer3 = core[..., None], outer[..., None]
    base_low, generated_low = _low_pass(base, sigma), _low_pass(generated, sigma)
    if local:
        keep = _unmoved(base_low, generated_low) * (1.0 - _old_lips(width, height, local))
        core3 = core3 * (1.0 - keep[..., None])
    detail = (base - base_low) * (1.0 - core3)
    patch = generated_low + detail + (generated - generated_low) * core3
    blended = base * (1.0 - outer3) + patch * outer3
    result = original.copy()
    result[y1:y2, x1:x2] = np.clip(blended, 0, 255).astype(np.uint8)
    return result
