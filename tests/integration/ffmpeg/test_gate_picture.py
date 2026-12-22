"""C-31 (log-only): frames away from the name must match the template."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from vidgen.domain.gate import KeptSegment
from vidgen.infrastructure.ffmpeg.gate_picture import picture_changed

SEGMENTS = [KeptSegment(0.0, 0.0, 1.0), KeptSegment(2.0, 2.0, 1.0)]


def clip(ffmpeg: str, path: Path, extra: str = "null") -> Path:
    subprocess.run(  # noqa: S603 - fixed arguments, test fixture
        [ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=25:d=3",
         "-vf", extra, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip
    return path


@pytest.mark.parametrize(
    ("change", "noticed"),
    [
        ("null", False),
        ("drawbox=x=400:y=300:w=200:h=50:color=white:t=fill", False),  # where a label goes
        ("drawbox=x=0:y=0:w=200:h=100:color=white:t=fill:enable='between(t,1.2,1.8)'", False),
        ("drawbox=x=0:y=0:w=200:h=100:color=white:t=fill", True),
        ("eq=brightness=0.1:enable='gt(t,2.2)'", True),
    ],
)
def test_only_changes_above_the_label_and_outside_the_name_count(
    ffmpeg_path: str, tmp_path: Path, change: str, noticed: bool
) -> None:
    template = clip(ffmpeg_path, tmp_path / "t.mp4")
    made = clip(ffmpeg_path, tmp_path / "o.mp4", change)
    assert picture_changed(ffmpeg_path, template, made, SEGMENTS, 60.0) is noticed
