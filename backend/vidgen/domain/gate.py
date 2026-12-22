"""Where the log-only quality gate looks in the audio of a finished video (Q2, Q5). Pure.

See docs/research/quality-gate-design.md. All times are in seconds.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from vidgen.domain.quality import SlotRegion

GUARD_EXTRA_S = 0.05  # kept audio stays this much (plus the crossfade) away from a slot
MIN_SEGMENT_S = 0.2  # shorter pieces of kept audio are too small to compare


@dataclass(frozen=True)
class KeptSegment:
    """A stretch of audio that the render must not have changed."""

    template_start: float
    output_start: float
    length: float


def kept_segments(
    regions: Sequence[SlotRegion], crossfade_s: float, template_s: float
) -> list[KeptSegment]:
    """Template audio outside every slot, with where it now sits in the output."""
    guard = crossfade_s + GUARD_EXTRA_S
    found: list[KeptSegment] = []
    start, shift = 0.0, 0.0
    for region in regions:
        end = region.template[0] - guard
        if end - start >= MIN_SEGMENT_S:
            found.append(KeptSegment(start, start + shift, end - start))
        start = region.template[1] + guard
        shift = region.output[1] - region.template[1]
    if template_s - start >= MIN_SEGMENT_S:
        found.append(KeptSegment(start, start + shift, template_s - start))
    return found


def seam_times(regions: Sequence[SlotRegion], crossfade_s: float, output_s: float) -> list[float]:
    """Middle of every audio joint in the output; a slot touching the file edge has none there."""
    seams: list[float] = []
    for region in regions:
        start, end = region.output
        if start > crossfade_s:
            seams.append(start + crossfade_s / 2)
        if end < output_s - crossfade_s:
            seams.append(end - crossfade_s / 2)
    return seams
