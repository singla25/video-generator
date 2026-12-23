"""The mouth is made from the speech as it will be heard, sped up when the plan says so."""

from __future__ import annotations

from pathlib import Path

from vidgen.domain.timing import TimingPlan
from vidgen.services.slot_passes import lip_sync_slots


class Syncer:
    def __init__(self) -> None:
        self.heard: list[str] = []

    def sync(
        self,
        video: Path,
        audio: Path,
        out: Path,
        start_s: float = 0.0,
        key_from: Path | None = None,
    ) -> None:
        self.heard.append(audio.name)


class Stretcher:
    def __init__(self) -> None:
        self.factors: list[float] = []

    def stretch_audio(self, audio: Path, factor: float, out: Path) -> None:
        self.factors.append(factor)


PLAIN = TimingPlan(1.0, 0.0, 0.0, 0.0, 1.0)
FASTER = TimingPlan(0.85, 0.0, 0.0, 0.0, 1.0)


def run(tmp_path: Path, plan: TimingPlan, stretcher: object) -> list[str]:
    syncer = Syncer()
    speech = tmp_path / "speech.wav"
    lip_sync_slots(syncer, tmp_path / "t.mp4", speech, [(1.0, 2.0)], tmp_path, [plan], stretcher)
    return syncer.heard


def test_a_sped_up_name_is_lip_synced_from_the_sped_up_speech(tmp_path: Path) -> None:
    stretcher = Stretcher()
    assert run(tmp_path, FASTER, stretcher) == ["lip-speech-0.wav"]
    assert stretcher.factors == [0.85]


def test_speech_that_fits_is_used_as_it_is(tmp_path: Path) -> None:
    stretcher = Stretcher()
    assert run(tmp_path, PLAIN, stretcher) == ["speech.wav"]
    assert stretcher.factors == []


def test_an_encoder_that_cannot_stretch_is_left_alone(tmp_path: Path) -> None:
    assert run(tmp_path, FASTER, object()) == ["speech.wav"]
