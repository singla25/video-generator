"""Audio checks of the log-only quality gate: kept speech (Q2) and splice joints (Q5).

Thresholds are starting points and have not been measured on real videos yet. Only issue codes
and numbers leave this module (C5).
"""

from __future__ import annotations

import itertools
import math
import operator
import tempfile
from array import array
from collections.abc import Sequence
from pathlib import Path

from vidgen.domain.gate import KeptSegment, kept_segments, seam_times
from vidgen.domain.quality import OutputExpectation, QualityIssue
from vidgen.infrastructure.ffmpeg.runner import run_tool

RATE = 16000
FULL_SCALE_DB = 20.0
SILENT_DB = -50.0  # a template window below this must stay quiet in the output
QUIET_OUTPUT_DB = -45.0
WINDOW_S = 1.0
LAG_SEARCH_S = 0.02
LAG_PROBE_S = 0.5
MIN_CORRELATION = 0.95
MIN_SNR_DB = 12.0
ZONE_S = 0.005
CONTEXT_S = 0.2
CLICK_RATIO = 6.0
CLICK_FLOOR = 0.05
LEVEL_FRAME_S = 0.02
LEVEL_JUMP_DB = 15.0
NOISE_SIDE_S = 0.4
NOISE_JUMP_DB = 10.0


def _dot(first: Sequence[float], second: Sequence[float]) -> float:
    return float(sum(map(operator.mul, first, second)))


def _count(seconds: float) -> int:
    return round(seconds * RATE)


def decode(ffmpeg_path: str, media: Path, timeout_seconds: float) -> array[float]:
    """The first audio track as mono float samples at ``RATE``."""
    with tempfile.TemporaryDirectory(prefix="vidgen-gate-") as folder:
        raw = Path(folder) / "audio.f32"
        run_tool(
            [ffmpeg_path, "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(RATE),
             "-f", "f32le", str(raw)],
            timeout_seconds,
        )  # fmt: skip
        samples = array("f")
        samples.frombytes(raw.read_bytes())
    return samples


def _level_db(samples: Sequence[float]) -> float:
    if not samples:
        return -math.inf
    power = sum(value * value for value in samples) / len(samples)
    return -math.inf if power <= 0 else FULL_SCALE_DB / 2 * math.log10(power)


def _best_lag(reference: Sequence[float], output: array[float], at: int) -> int:
    """Offset (samples) that lines the output up with the start of ``reference``."""
    probe = reference[: _count(LAG_PROBE_S)]
    search = _count(LAG_SEARCH_S)

    def score(lag: int) -> float:
        other = output[max(at + lag, 0) : at + lag + len(probe)]
        energy = _dot(other, other) if len(other) == len(probe) else 0.0
        return _dot(probe, other) / math.sqrt(energy) if energy > 0 else -math.inf

    return max(range(-search, search + 1), key=score)


def _window_differs(reference: Sequence[float], output: Sequence[float]) -> bool:
    if _level_db(reference) < SILENT_DB:
        return _level_db(output) >= QUIET_OUTPUT_DB
    if len(output) < len(reference):
        return True
    ref_energy = _dot(reference, reference)
    out_energy = _dot(output, output)
    cross = _dot(reference, output)
    if out_energy <= 0:
        return True
    residual = max(ref_energy + out_energy - 2 * cross, 0.0)
    snr = math.inf if residual == 0 else 10 * math.log10(ref_energy / residual)
    return cross / math.sqrt(ref_energy * out_energy) < MIN_CORRELATION or snr < MIN_SNR_DB


def speech_changed(
    template: array[float], output: array[float], segments: Sequence[KeptSegment]
) -> bool:
    """True if any second of audio outside the slots no longer matches the template."""
    window = _count(WINDOW_S)
    for segment in segments:
        first = _count(segment.template_start)
        reference = template[first : first + _count(segment.length)]
        at = _count(segment.output_start)
        at += _best_lag(reference, output, at)
        for offset in range(0, len(reference), window):
            part = reference[offset : offset + window]
            if len(part) < window // 5:
                continue  # a sliver at the end says nothing
            other = output[max(at + offset, 0) : at + offset + len(part)]
            if _window_differs(part, other):
                return True
    return False


def _clicks(samples: array[float], seam: float) -> bool:
    """A sample-to-sample jump at the joint far above anything around it."""
    centre, zone, context = _count(seam), _count(ZONE_S), _count(CONTEXT_S)
    first = max(centre - context, 0)
    part = samples[first : centre + context]
    steps = [abs(b - a) for a, b in itertools.pairwise(part)]
    near = range(max(centre - zone - first, 0), min(centre + zone - first, len(steps)))
    at_joint = [steps[i] for i in near]
    around = sorted(value for i, value in enumerate(steps) if i not in near)
    if not at_joint or not around:
        return False
    usual = around[int(0.995 * (len(around) - 1))]
    return max(at_joint) > CLICK_FLOOR and max(at_joint) > CLICK_RATIO * usual


def _level_jumps(samples: array[float], seam: float) -> bool:
    centre, zone, frame = _count(seam), _count(ZONE_S), _count(LEVEL_FRAME_S)
    before = _level_db(samples[max(centre - zone - frame, 0) : max(centre - zone, 0)])
    after = _level_db(samples[centre + zone : centre + zone + frame])
    audible = before > QUIET_OUTPUT_DB and after > QUIET_OUTPUT_DB  # a pause is not a jump
    return audible and abs(after - before) > LEVEL_JUMP_DB


def _noise_floor_db(samples: Sequence[float]) -> float:
    frame = _count(LEVEL_FRAME_S)
    levels = sorted(
        _level_db(samples[i : i + frame]) for i in range(0, len(samples) - frame + 1, frame)
    )
    return levels[len(levels) // 10] if levels else -math.inf


def _noise_jumps(samples: array[float], seam: float) -> bool:
    centre, side = _count(seam), _count(NOISE_SIDE_S)
    before = _noise_floor_db(samples[max(centre - side, 0) : centre])
    after = _noise_floor_db(samples[centre : centre + side])
    low = max(min(before, after), -90.0)  # digital silence counts as -90, not minus infinity
    return max(before, after) - low > NOISE_JUMP_DB


def audio_issues(
    ffmpeg_path: str,
    template: Path,
    output: Path,
    expected: OutputExpectation,
    crossfade_s: float,
    timeout_seconds: float,
) -> list[str]:
    """The audio issue codes for one finished video; an empty list means nothing was noticed."""
    before = decode(ffmpeg_path, template, timeout_seconds)
    after = decode(ffmpeg_path, output, timeout_seconds)
    issues: list[str] = []
    segments = kept_segments(expected.regions, crossfade_s, len(before) / RATE)
    if speech_changed(before, after, segments):
        issues.append(QualityIssue.SPEECH_CHANGED_OUTSIDE_SLOT)
    seams = seam_times(expected.regions, crossfade_s, len(after) / RATE)
    for code, found in (
        (QualityIssue.AUDIO_CLICK, _clicks),
        (QualityIssue.AUDIO_LEVEL_JUMP, _level_jumps),
        (QualityIssue.AUDIO_NOISE_FLOOR_JUMP, _noise_jumps),
    ):
        if any(found(after, seam) for seam in seams):
            issues.append(code)
    return [str(code) for code in issues]
