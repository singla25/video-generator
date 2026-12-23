"""When prepared speech is used, and how many rows one pass prepares."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit.ai_local.conftest import make_settings
from vidgen.worker.voice_wiring import build_speech

AI = SimpleNamespace(voice=object(), lipsync=object())


@pytest.mark.parametrize(
    ("mode", "first", "ahead"),
    [("local", False, False), ("local", True, True), ("fake", True, False)],
)
def test_prepared_audio_is_used_but_made_ahead_only_when_asked(
    tmp_path: Path, mode: str, first: bool, ahead: bool
) -> None:
    settings = make_settings(tmp_path, ai_mode=mode, voices_first=first)
    speech = build_speech(settings, AI, object(), object())  # type: ignore[arg-type]
    assert speech is not None
    assert speech._ahead is ahead


def test_the_cloud_speaks_for_itself(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, ai_mode="modal")
    assert build_speech(settings, AI, object(), object()) is None  # type: ignore[arg-type]


def test_a_pass_takes_fewer_rows_when_names_are_spoken_several_times(tmp_path: Path) -> None:
    three = make_settings(tmp_path, ai_mode="local", voice_takes=3)
    one = make_settings(tmp_path, ai_mode="local", voice_takes=1)
    pages = [build_speech(s, AI, object(), object())._page for s in (three, one)]  # type: ignore
    assert pages == [8, 25]
