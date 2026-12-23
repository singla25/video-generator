"""C-31 (log-only): the audio part of the quality gate, on real ffmpeg decodes."""

from __future__ import annotations

import math
import random
import struct
import wave
from collections.abc import Callable
from pathlib import Path

import pytest

from vidgen.domain.gate import KeptSegment, kept_segments, seam_times
from vidgen.domain.quality import OutputExpectation, SlotRegion
from vidgen.infrastructure.ffmpeg.gate_audio import audio_issues

RATE = 16000
SECONDS = 4.0
CF = 0.03
SAME_LENGTH = OutputExpectation(0.0, (SlotRegion((1.5, 2.0), (1.5, 2.0)),))


def speech_like(t: float) -> float:
    """A wobbling two-tone signal: never silent, never periodic within a window."""
    return 0.2 * math.sin(2 * math.pi * (200 + 40 * t) * t) + 0.1 * math.sin(2 * math.pi * 731 * t)


def write(path: Path, signal: Callable[[float], float], seconds: float = SECONDS) -> Path:
    frames = (max(-1.0, min(1.0, signal(i / RATE))) for i in range(int(seconds * RATE)))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in frames))
    return path


def issues(
    ffmpeg: str,
    tmp_path: Path,
    output: Callable[[float], float],
    expected: OutputExpectation = SAME_LENGTH,
    seconds: float = SECONDS,
) -> list[str]:
    template = write(tmp_path / "template.wav", speech_like)
    made = write(tmp_path / "output.wav", output, seconds)
    return audio_issues(ffmpeg, template, made, expected, CF, 60.0)


def test_an_unchanged_track_raises_nothing(ffmpeg_path: str, tmp_path: Path) -> None:
    assert issues(ffmpeg_path, tmp_path, speech_like) == []


def test_a_longer_slot_shifts_the_tail_and_still_passes(ffmpeg_path: str, tmp_path: Path) -> None:
    longer = OutputExpectation(0.5, (SlotRegion((1.5, 2.0), (1.5, 2.5)),))

    def out(t: float) -> float:
        return speech_like(t) if t < 2.0 else speech_like(t - 0.5) if t >= 2.5 else 0.0

    found = issues(ffmpeg_path, tmp_path, out, longer, SECONDS + 0.5)
    assert "SPEECH_CHANGED_OUTSIDE_SLOT" not in found


def test_replaced_speech_after_the_slot_is_noticed(ffmpeg_path: str, tmp_path: Path) -> None:
    def out(t: float) -> float:
        return speech_like(t) if t < 2.5 else 0.2 * math.sin(2 * math.pi * 523 * t)

    assert "SPEECH_CHANGED_OUTSIDE_SLOT" in issues(ffmpeg_path, tmp_path, out)


def test_a_quieter_tail_is_noticed(ffmpeg_path: str, tmp_path: Path) -> None:
    def out(t: float) -> float:
        return speech_like(t) * (0.5 if t > 2.5 else 1.0)

    assert "SPEECH_CHANGED_OUTSIDE_SLOT" in issues(ffmpeg_path, tmp_path, out)


def test_a_click_at_a_joint_is_noticed(ffmpeg_path: str, tmp_path: Path) -> None:
    def out(t: float) -> float:
        return 0.9 if abs(t - 1.485) < 0.0005 else speech_like(t)

    assert "AUDIO_CLICK" in issues(ffmpeg_path, tmp_path, out)


def test_a_loud_slot_is_a_level_jump(ffmpeg_path: str, tmp_path: Path) -> None:
    def out(t: float) -> float:
        return speech_like(t) * (0.05 if 1.515 <= t < 1.985 else 1.0)

    assert "AUDIO_LEVEL_JUMP" in issues(ffmpeg_path, tmp_path, out)


def test_a_clean_name_inside_room_noise_is_a_noise_floor_jump(
    ffmpeg_path: str, tmp_path: Path
) -> None:
    noise = random.Random(1)  # noqa: S311 - test signal only

    def out(t: float) -> float:
        hiss = 0.0 if 1.515 <= t < 1.985 else noise.uniform(-0.05, 0.05)
        burst = speech_like(t) if int(t * 20) % 2 else 0.0
        return burst + hiss

    assert "AUDIO_NOISE_FLOOR_JUMP" in issues(ffmpeg_path, tmp_path, out)


def in_a_room(ffmpeg: str, tmp_path: Path, own: float, pause: float, bed: float) -> list[str]:
    """A template with pauses and room noise; the slot is speech, then a pause of ``pause`` s.

    ``bed`` is the noise under the new part and ``own`` is noise the new voice brings along.
    """
    noise = random.Random(1)  # noqa: S311 - test signal only

    def template(t: float) -> float:
        return noise.uniform(-0.004, 0.004) + (speech_like(t) if t % 1.0 < 0.7 else 0.0)

    def out(t: float) -> float:
        if not 1.485 <= t < 1.985:
            return template(t)
        level = own if own else bed
        return noise.uniform(-level, level) + (speech_like(t) if t < 2.0 - pause else 0.0)

    before = write(tmp_path / "template.wav", template)
    after = write(tmp_path / "output.wav", out)
    return audio_issues(ffmpeg, before, after, SAME_LENGTH, CF, 60.0)


def test_speech_up_to_the_joint_is_not_taken_for_noise(ffmpeg_path: str, tmp_path: Path) -> None:
    """The last 0.4 s before a joint may hold only speech and a very short pause."""
    found = in_a_room(ffmpeg_path, tmp_path, own=0.0, pause=0.08, bed=0.004)
    assert "AUDIO_NOISE_FLOOR_JUMP" not in found


def test_a_silent_pause_in_a_room_is_still_noticed(ffmpeg_path: str, tmp_path: Path) -> None:
    found = in_a_room(ffmpeg_path, tmp_path, own=0.0, pause=0.2, bed=0.0)
    assert "AUDIO_NOISE_FLOOR_JUMP" in found


def test_a_noisy_new_voice_is_still_noticed(ffmpeg_path: str, tmp_path: Path) -> None:
    found = in_a_room(ffmpeg_path, tmp_path, own=0.04, pause=0.2, bed=0.0)
    assert "AUDIO_NOISE_FLOOR_JUMP" in found


def test_kept_segments_leave_out_the_slot_and_follow_the_shift() -> None:
    regions = [SlotRegion((1.0, 2.0), (1.0, 2.5))]
    assert kept_segments(regions, 0.05, 4.0) == [
        KeptSegment(0.0, 0.0, pytest.approx(0.9)),  # type: ignore[arg-type]
        KeptSegment(pytest.approx(2.1), pytest.approx(2.6), pytest.approx(1.9)),  # type: ignore[arg-type]
    ]


def test_a_slot_at_the_file_edges_has_no_seam_there() -> None:
    assert seam_times([SlotRegion((0.0, 2.0), (0.0, 2.0))], CF, 2.0) == []


def test_the_first_seam_lies_before_the_slot_and_the_last_one_inside() -> None:
    assert seam_times([SlotRegion((1.0, 2.0), (1.0, 2.5))], 0.03, 4.0) == [
        pytest.approx(0.985),
        pytest.approx(2.485),
    ]
