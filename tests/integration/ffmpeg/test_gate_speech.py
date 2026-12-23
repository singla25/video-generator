"""C-31 (log-only): the new name is listened for in its slot."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

import pytest

from vidgen.domain.quality import OutputExpectation, SlotRegion
from vidgen.domain.values import Word
from vidgen.infrastructure.local_ai.gate_speech import NameHeardCheck, best_score

EXPECTED = OutputExpectation(0.0, (SlotRegion((1.0, 2.0), (1.0, 2.0)),))


@pytest.mark.parametrize(
    ("heard", "enough"),
    [
        (["सुरेश", "जी"], True),
        (["सुरेशजी"], True),
        (["नमस्ते", "सु", "रेश"], True),
        (["महेंद्र", "जी"], False),
        ([], False),
    ],
)
def test_the_name_is_found_however_whisper_splits_it(heard: list[str], enough: bool) -> None:
    assert (best_score("Suresh", heard, "जी") >= 0.75) is enough


class Stt:
    def __init__(self, text: str | None) -> None:
        self.text = text
        self.hints: list[str | None] = []

    def transcribe(self, audio: Path, hint: str | None = None) -> list[Word]:
        assert audio.stat().st_size > 0
        self.hints.append(hint)
        if self.text is None:
            raise RuntimeError("model missing")
        return [Word(self.text, 0.0, 1.0, 0.9)]


@pytest.mark.parametrize(
    ("said", "level", "code"),
    [
        ("Suresh", logging.INFO, ""),
        ("Mahendra", logging.WARNING, "NAME_NOT_HEARD"),
        (None, logging.WARNING, None),
    ],
)
def test_it_logs_and_never_raises_or_names_anyone(
    ffmpeg_path: str,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    said: str | None,
    level: int,
    code: str | None,
) -> None:
    video = tmp_path / "o.wav"
    subprocess.run(  # noqa: S603 - fixed arguments, test fixture
        [ffmpeg_path, "-v", "error", "-f", "lavfi", "-i", "sine=d=3", str(video)], check=True
    )
    stt = Stt(said)
    with caplog.at_level(logging.INFO):
        NameHeardCheck(stt, ffmpeg_path, "जी", 60.0)(video, EXPECTED, "Suresh")
    assert stt.hints == [None]
    assert [(r.levelno, getattr(r, "issues", None)) for r in caplog.records][-1] == (level, code)
    assert "Suresh" not in caplog.text
