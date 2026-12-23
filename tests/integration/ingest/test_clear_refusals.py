"""V1 polish: a refused sheet or video says what is wrong with it, not "type not supported"."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.fixtures.media import make_audio_only_mp4, make_video
from vidgen.domain.codes import DomainError, FailureCode
from vidgen.infrastructure.ffmpeg.probe import FfprobeVideoProbe
from vidgen.infrastructure.sheets.reader import FileSheetReader
from vidgen.ports.models import VideoLimits
from vidgen.services.sheet_inspect import inspect_sheet

LIMITS = VideoLimits(max_bytes=50_000_000, min_seconds=1.0, max_seconds=3.0)


def sheet_message(tmp_path: Path, content: bytes) -> str:
    """The refusal text for a CSV with this content."""
    path = tmp_path / "sheet.csv"
    path.write_bytes(content)
    with pytest.raises(DomainError) as info:
        inspect_sheet(FileSheetReader(), path)
    assert info.value.code is FailureCode.UNSUPPORTED_SHEET
    return info.value.message


def video_message(path: Path, limits: VideoLimits = LIMITS) -> str:
    """The refusal text for this video."""
    with pytest.raises(DomainError) as info:
        FfprobeVideoProbe(limits).probe(path)
    assert info.value.code is FailureCode.UNSUPPORTED_VIDEO
    return info.value.message


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b"Name,ID\n", "no rows below"),
        (b"Name\nAsha\n", "at least two columns"),
        (b"\nName,ID\nAsha,1\n", "first row is empty"),
        ("Name,ID\nAsha,1\n".encode("utf-16"), "CSV UTF-8"),
        ("Name,ID\nJos\u00e9,1\n".encode("cp1252"), "CSV UTF-8"),
    ],
)
def test_a_refused_sheet_says_what_to_change(tmp_path: Path, content: bytes, expected: str) -> None:
    """Each common mistake has its own sentence; the code stays the same."""
    assert expected in sheet_message(tmp_path, content)


def test_a_video_without_sound_says_so(tmp_path: Path) -> None:
    """Without sound there is no name to replace."""
    assert "no sound" in video_message(make_video(tmp_path / "v.mp4", seconds=2, acodec=None))


def test_a_sound_file_says_there_is_no_picture(tmp_path: Path) -> None:
    """An audio-only MP4."""
    assert "no picture" in video_message(make_audio_only_mp4(tmp_path / "a.mp4"))


def test_a_video_of_the_wrong_length_names_the_limits(tmp_path: Path) -> None:
    """The limits come from the settings, not from the text."""
    path = make_video(tmp_path / "v.mp4", seconds=2)
    limits = VideoLimits(max_bytes=50_000_000, min_seconds=3.0, max_seconds=300.0)
    assert "3 to 300 seconds" in video_message(path, limits)


def test_a_video_over_the_size_limit_says_so(tmp_path: Path) -> None:
    """Size is checked before anything is read."""
    path = make_video(tmp_path / "v.mp4", seconds=2)
    limits = VideoLimits(max_bytes=10, min_seconds=1.0, max_seconds=3.0)
    assert "too large" in video_message(path, limits)
