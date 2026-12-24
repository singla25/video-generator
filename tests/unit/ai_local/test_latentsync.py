"""The LatentSync adapter: what it hands the child process and what it does with the frames."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import pytest

from vidgen.domain.codes import DomainError
from vidgen.infrastructure.local_ai.errors import LocalAiError
from vidgen.infrastructure.local_ai.latentsync import LatentSyncLipSyncer
from vidgen.infrastructure.local_ai.musetalk_support import video_duration
from vidgen.services.slot_passes import lipsync_for


def home_folder(tmp_path: Path) -> Path:
    home = tmp_path / "home"
    (home / "repo").mkdir(parents=True)
    (home / "venv" / "bin").mkdir(parents=True)
    (home / "venv" / "bin" / "python").write_text("")
    return home


def speech(tmp_path: Path, seconds: float) -> Path:
    path = tmp_path / "speech.wav"
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(b"\x01\x02" * round(16000 * seconds))
    return path


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)  # noqa: S603, S607


def template(tmp_path: Path) -> Path:
    path = tmp_path / "template.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=64x64:rate=25:duration=2", str(path))
    return path


class Child:
    """Stands in for the model process: writes ``frames`` red pictures."""

    def __init__(self, frames: int) -> None:
        self.frames = frames
        self.command: list[str] = []
        self.env: dict[str, str] = {}
        self.order: list[str] = []

    def __call__(self, command: list[str], env: dict[str, str]) -> str:
        self.command, self.env = command, env
        self.order.append("run")
        made = Path(command[-1]) / "frames_out"
        made.mkdir()
        ffmpeg("-f", "lavfi", "-i", "color=red:size=64x64:rate=25", "-frames:v", str(self.frames),
               "-start_number", "0", str(made / "%08d.png"))  # fmt: skip
        return ""


def test_syncs_only_as_many_frames_as_the_speech_lasts(tmp_path: Path) -> None:
    child = Child(frames=16)
    syncer = LatentSyncLipSyncer(
        home_folder(tmp_path), free_memory=lambda: child.order.append("free"), runner=child
    )
    out = tmp_path / "out.mp4"

    syncer.sync(template(tmp_path), speech(tmp_path, 0.55), out, start_s=0.5)

    assert child.command[-3:-1] == ["0.500000", "13"]
    assert child.order == ["free", "run"]
    assert video_duration(out) == pytest.approx(2.0, abs=0.05)


def test_the_child_gets_no_app_secrets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VIDGEN_DATABASE_URL", "secret")
    child = Child(frames=13)
    LatentSyncLipSyncer(home_folder(tmp_path), runner=child).sync(
        template(tmp_path), speech(tmp_path, 0.55), tmp_path / "out.mp4"
    )
    assert not [key for key in child.env if key.startswith("VIDGEN_")]


def test_too_few_frames_is_an_error_and_leaves_no_output(tmp_path: Path) -> None:
    syncer = LatentSyncLipSyncer(home_folder(tmp_path), runner=Child(frames=2))
    out = tmp_path / "out.mp4"
    with pytest.raises(LocalAiError):
        syncer.sync(template(tmp_path), speech(tmp_path, 0.55), out)
    assert not out.exists()


def test_a_missing_setup_is_reported(tmp_path: Path) -> None:
    syncer = LatentSyncLipSyncer(tmp_path / "nowhere", runner=Child(frames=1))
    with pytest.raises(LocalAiError, match="not set up"):
        syncer.sync(template(tmp_path), speech(tmp_path, 0.1), tmp_path / "out.mp4")


@pytest.mark.parametrize("start", [-1.0, float("nan")])
def test_a_bad_start_is_refused(tmp_path: Path, start: float) -> None:
    syncer = LatentSyncLipSyncer(home_folder(tmp_path), runner=Child(frames=1))
    with pytest.raises(ValueError, match="start_s"):
        syncer.sync(tmp_path / "v", tmp_path / "a", tmp_path / "o", start_s=start)


def test_high_quality_is_never_silently_replaced_by_standard() -> None:
    standard, high = object(), object()
    assert lipsync_for("standard", standard, high) is standard  # type: ignore[arg-type]
    assert lipsync_for("high", standard, high) is high  # type: ignore[arg-type]
    with pytest.raises(DomainError):
        lipsync_for("high", standard, None)  # type: ignore[arg-type]


def test_the_mouth_paste_gets_the_real_and_the_made_frames(tmp_path: Path) -> None:
    seen: list[tuple[int, int]] = []

    class WithOriginals(Child):
        def __call__(self, command: list[str], env: dict[str, str]) -> str:
            real = Path(command[-1]) / "frames_in"
            real.mkdir()
            (real / "00000000.png").write_bytes(b"x")
            return super().__call__(command, env)

    def paste(real: Path, made: Path) -> None:
        seen.append((len(list(real.glob("*.png"))), len(list(made.glob("*.png")))))

    LatentSyncLipSyncer(home_folder(tmp_path), runner=WithOriginals(frames=13), paste=paste).sync(
        template(tmp_path), speech(tmp_path, 0.55), tmp_path / "out.mp4"
    )
    assert seen == [(1, 13)]
