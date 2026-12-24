"""Higher quality lip sync: keep the real frame and take only the mouth from the model.

LatentSync redraws the whole lower face at 256 px and pastes it back, which softens beard and
skin. Each made frame is rebuilt from the original one with the same paste the standard quality
uses, so everything away from the mouth is the template's own picture.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from vidgen.infrastructure.local_ai.compositing import composite_mouth
from vidgen.infrastructure.local_ai.face_points import box_from_points
from vidgen.infrastructure.local_ai.lips import LIP_POINTS

# Below the chin, so that a jaw that drops to open the mouth is still inside the box.
CHIN_MARGIN_PX = 10


def paste_mouths(originals: Path, made: Path, finder: Any) -> None:
    """Rewrite each frame in ``made`` as its original with only the made mouth on it.

    ``finder`` gives the 68 face points of a picture as ``_kp``. A frame without an original of
    the same name, or without a face in it, is left as the model made it.
    """
    import cv2  # type: ignore[import-not-found,unused-ignore]

    for frame in sorted(made.glob("*.png")):
        original = cv2.imread(str(originals / frame.name))
        if original is None:
            continue
        points = finder._kp(original)
        if points is None:
            continue
        height, width = original.shape[0], original.shape[1]
        box = box_from_points(points, width, height)
        if box is None:
            continue
        x1, y1, x2, y2 = box
        y2 = min(y2 + CHIN_MARGIN_PX, height)
        generated = cv2.imread(str(frame))
        if generated is None:
            continue
        face = generated[y1:y2, x1:x2]
        lips = [(int(x), int(y)) for x, y in points[LIP_POINTS]]
        cv2.imwrite(str(frame), composite_mouth(original, face, (x1, y1, x2, y2), lips))
