"""``label_style = none`` (DD-60): nothing is drawn on the picture."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from vidgen.infrastructure.ffmpeg.label import build_label_renderer


def test_the_none_style_writes_a_fully_transparent_label(tmp_path: Path) -> None:
    out = tmp_path / "label.png"
    build_label_renderer("none", Path("unused"), Path("unused")).render_label(1080, 1300, out)
    with Image.open(out) as image:
        assert image.mode == "RGBA"
        assert image.getchannel("A").getextrema() == (0, 0)
