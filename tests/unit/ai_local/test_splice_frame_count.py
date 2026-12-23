"""Splicing 25 fps lip-sync frames into another frame rate must keep every frame's place."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from vidgen.infrastructure.local_ai.musetalk_support import assemble_video


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)  # noqa: S603, S607


def frame_count(video: Path) -> int:
    command = ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
               "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(video)]  # fmt: skip
    return int(subprocess.run(command, check=True, capture_output=True, text=True).stdout)  # noqa: S603


@pytest.mark.parametrize("rate", [24, 25, 30, 60])
@pytest.mark.parametrize(("start_s", "count"), [(1.62, 13), (0.0, 13), (0.5, 15), (3.7, 13)])
def test_the_output_has_as_many_frames_as_the_template(
    tmp_path: Path, rate: int, start_s: float, count: int
) -> None:
    template = tmp_path / "template.mp4"
    ffmpeg("-f", "lavfi", "-i", f"testsrc2=size=64x64:rate={rate}:duration=4", str(template))
    blended = tmp_path / "blended"
    blended.mkdir()
    ffmpeg("-f", "lavfi", "-i", "color=red:size=64x64:rate=25", "-frames:v", str(count),
           "-start_number", "0", str(blended / "%08d.png"))  # fmt: skip
    out = tmp_path / "out.mp4"

    assemble_video(blended, count, template, out, start_s=start_s)

    assert frame_count(out) == frame_count(template)
