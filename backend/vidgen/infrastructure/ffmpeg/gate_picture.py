"""Picture check of the log-only quality gate (Q4a): frames away from the name are unchanged.

Only the top of the frame is compared, so the label (bubble or band, at the bottom) never
counts. Thresholds are starting points and have not been measured on real videos yet.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Sequence
from pathlib import Path

from vidgen.domain.gate import KeptSegment, kept_segments
from vidgen.domain.quality import GateIssue, OutputExpectation
from vidgen.infrastructure.ffmpeg.facts import probe_json, sibling_ffprobe
from vidgen.infrastructure.ffmpeg.runner import run_tool

COMPARE_WIDTH = 640
TOP_SHARE = 0.7  # the part of the frame above any label
MIN_FRAME_SSIM = 0.95
MIN_MEAN_SSIM = 0.98
_FRAME = re.compile(r"\bY:([0-9.]+)")
_PREPARE = f"scale={COMPARE_WIDTH}:-2,crop=iw:ih*{TOP_SHARE}:0:0,setpts=PTS-STARTPTS"


def _scores(
    ffmpeg_path: str, template: Path, output: Path, segment: KeptSegment, timeout_seconds: float
) -> list[float]:
    """The luma similarity of every frame pair in one kept stretch."""
    with tempfile.TemporaryDirectory(prefix="vidgen-gate-") as folder:
        stats = Path(folder) / "ssim.log"
        length = f"{segment.length:.6f}"
        graph = f"[0:v]{_PREPARE}[a];[1:v]{_PREPARE}[b];[a][b]ssim=stats_file={stats}:shortest=1"
        run_tool(
            [ffmpeg_path, "-v", "error",
             "-ss", f"{segment.template_start:.6f}", "-t", length, "-i", str(template),
             "-ss", f"{segment.output_start:.6f}", "-t", length, "-i", str(output),
             "-lavfi", graph, "-an", "-f", "null", "-"],
            timeout_seconds,
        )  # fmt: skip
        return [float(value) for value in _FRAME.findall(stats.read_text())]


def picture_changed(
    ffmpeg_path: str,
    template: Path,
    output: Path,
    segments: Sequence[KeptSegment],
    timeout_seconds: float,
) -> bool:
    """True if the picture away from the name no longer matches the template."""
    for segment in segments:
        scores = _scores(ffmpeg_path, template, output, segment, timeout_seconds)
        if not scores:
            continue
        if min(scores) < MIN_FRAME_SSIM or sum(scores) / len(scores) < MIN_MEAN_SSIM:
            return True
    return False


def picture_issues(
    ffmpeg_path: str,
    template: Path,
    output: Path,
    expected: OutputExpectation,
    crossfade_s: float,
    timeout_seconds: float,
) -> list[str]:
    """The picture issue codes for one finished video."""
    length = float(probe_json(sibling_ffprobe(ffmpeg_path), template, timeout_seconds)
                   ["format"]["duration"])  # fmt: skip
    segments = kept_segments(expected.regions, crossfade_s, length)
    changed = picture_changed(ffmpeg_path, template, output, segments, timeout_seconds)
    return [str(GateIssue.PICTURE_CHANGED_OUTSIDE_SLOT)] if changed else []
