"""The higher quality paste uses the face model where MuseTalk's setup puts it."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from vidgen.infrastructure.local_ai import face_points, factory, loaders


def test_the_paste_looks_for_the_face_model_in_musetalks_clone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[Path] = []
    monkeypatch.setattr(face_points, "FaceFinder", seen.append)
    monkeypatch.setattr(factory.mouth_paste, "paste_mouths", lambda *_: None)
    monkeypatch.setattr(factory.os, "environ", {})
    settings: Any = SimpleNamespace(
        ai_mode="local",
        local_ai_weights_dir=tmp_path,
        whisper_size="small",
        voice_takes=1,
        latentsync_dir=tmp_path / "latentsync",
    )
    high: Any = factory.build_ai_adapters(settings).lipsync_high

    high._paste(tmp_path / "in", tmp_path / "made")

    clone = tmp_path / factory.MUSETALK_DIR / loaders.MUSETALK_REPO_DIR
    assert seen == [clone / "models" / face_points.MODEL_FILE]
