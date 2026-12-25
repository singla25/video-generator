"""The per-slot passes of the row pipeline (DD-40).

A template can hold several name slots. Lip sync runs one pass per slot in ascending order: each
pass takes the previous output, and every pass after the first takes the template as the source
of its face boxes. Encode runs one pass per slot in descending order, so the earlier timestamps
still match the video they are applied to. Only the pass of the first slot gets the real label and
writes the final output; every other pass gets a transparent label.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.lipsync_quality import LipSyncQuality
from vidgen.domain.slot_match import Slot
from vidgen.domain.timing import TimingPlan, plan_timing
from vidgen.ports import AudioStretcher, LipSyncer, NameOnsetFinder, SlotSlower, VideoEncoder
from vidgen.services.render_support import SECONDS_DIGITS, TRANSPARENT_PNG, RenderConfig

NO_LABEL_NAME = "no-label.png"


def from_name_onsets(finder: object, template: Path, slots: Sequence[Slot]) -> Sequence[Slot]:
    """The slots, each starting where its old name is first heard.

    A slot that starts late would leave the first syllable of the old name before the new one.
    """
    if not isinstance(finder, NameOnsetFinder):
        return slots
    moved: list[Slot] = []
    floor_s = 0.0
    for start, end in slots:
        moved.append((finder.name_onset(template, start, floor_s), end))
        floor_s = end
    return moved


def slot_plan(slot: Slot, seconds: float, config: RenderConfig) -> TimingPlan:
    """The timing plan of one name slot: its own length, the shared voice length."""
    return plan_timing(
        round(slot[1] - slot[0], SECONDS_DIGITS),
        config.pause_s,
        seconds,
        config.timing,
        gap_s=config.name_gap_s,
    )


def timed_slots(
    finder: object, template: Path, slots: Sequence[Slot], seconds: float, config: RenderConfig
) -> tuple[tuple[Slot, ...], list[TimingPlan]]:
    """The slots to replace, moved to their name onsets, and the timing plan of each."""
    moved = tuple(from_name_onsets(finder, template, slots))
    return moved, [slot_plan(slot, seconds, config) for slot in moved]


def lipsync_for(quality: str, standard: LipSyncer, high: LipSyncer | None) -> LipSyncer:
    """The batch's lip sync; never silently a lower one than was asked for."""
    if quality != LipSyncQuality.HIGH:
        return standard
    if high is None:
        raise DomainError(FailureCode.LIPSYNC_UNAVAILABLE)
    return high


def _heard_speech(speech: Path, plan: TimingPlan | None, stretcher: object, out: Path) -> Path:
    """The speech as the viewer will hear it: sped up when the plan says so.

    A mouth made from the slower original would still be moving after the name has ended.
    """
    if plan is None or plan.stretch_factor >= 1.0 or not isinstance(stretcher, AudioStretcher):
        return speech
    stretcher.stretch_audio(speech, plan.stretch_factor, out)
    return out


@dataclass(frozen=True)
class SlowedTemplate:
    """A video whose slots may be slowed already: its slot times and what is left to do."""

    video: Path
    slots: Sequence[Slot]
    plans: Sequence[TimingPlan]


def slow_slots(
    slower: object,
    template: Path,
    slots: Sequence[Slot],
    plans: Sequence[TimingPlan],
    folder: Path,
) -> SlowedTemplate:
    """Slow the picture under every name that needs it, before the lips are made.

    Lips made first would be slowed with the picture and fall behind the voice. The returned
    plans have no extension left, because the returned slots already contain it. A template
    whose names all fit is returned as it is.
    """
    if not any(plan.extension_s for plan in plans) or not isinstance(slower, SlotSlower):
        return SlowedTemplate(template, slots, plans)
    current = template
    for index in reversed(range(len(slots))):  # last first, so the earlier times still match
        if plans[index].extension_s:
            out = folder / f"slowed{index}.mp4"
            slower.slow_slot(current, slots[index], plans[index].extension_s, out)
            current = out
    moved: list[Slot] = []
    shift_s = 0.0
    for (start, end), plan in zip(slots, plans, strict=True):
        moved.append((start + shift_s, end + shift_s + plan.extension_s))
        shift_s += plan.extension_s
    return SlowedTemplate(current, moved, [replace(plan, extension_s=0.0) for plan in plans])


def lip_sync_slots(
    lipsync: LipSyncer,
    template: Path,
    speech: Path,
    slots: Sequence[Slot],
    folder: Path,
    plans: Sequence[TimingPlan] | None = None,
    stretcher: object = None,
) -> Path:
    """Lip-sync the template once per slot, ascending; returns the output of the last pass.

    Pass ``i`` starts at the start of slot ``i``. The first pass reads the template and needs no
    key source; later passes read the previous output and take the template as their key source.
    With one slot the output is ``lipsync.mp4``.
    """
    current = template
    for index, slot in enumerate(slots):
        out = folder / _lip_sync_name(index, len(slots))
        key_from = None if index == 0 else template
        plan = plans[index] if plans else None
        heard = _heard_speech(speech, plan, stretcher, folder / f"lip-speech-{index}.wav")
        lipsync.sync(current, heard, out, start_s=slot[0], key_from=key_from)
        current = out
    return current


def lip_sync_names(
    lipsync: LipSyncer,
    template: Path,
    speech: Path,
    slots: Sequence[Slot],
    folder: Path,
    plans: Sequence[TimingPlan],
    encoder: object,
) -> SlowedTemplate:
    """Slow the picture where a name needs it, then make the lips; ready for ``encode_slots``."""
    slowed = slow_slots(encoder, template, slots, plans, folder)
    video = lip_sync_slots(
        lipsync, slowed.video, speech, slowed.slots, folder, slowed.plans, encoder
    )
    return replace(slowed, video=video)


def encode_slots(
    encoder: VideoEncoder,
    made: SlowedTemplate,
    speech: Path,
    label: Path,
    metadata: Mapping[str, str],
    folder: Path,
    output: Path,
) -> None:
    """Encode the video once per slot, last slot first; the first slot's pass writes ``output``.

    Pass ``i`` takes the result of the pass before it (the first one takes ``made.video``). Only
    the first slot's pass draws ``label``; the other passes draw a transparent label.
    """
    slots, plans = made.slots, made.plans
    blank = _write_blank_label(folder) if len(slots) > 1 else label
    current = made.video
    for index in reversed(range(len(slots))):
        pass_label, out = (label, output) if index == 0 else (blank, folder / f"encode{index}.mp4")
        encoder.render(current, speech, slots[index], plans[index], pass_label, metadata, out)
        current = out


def _lip_sync_name(index: int, count: int) -> str:
    """File name of a lip sync pass; a single pass keeps the plain name."""
    return "lipsync.mp4" if count == 1 else f"lipsync{index}.mp4"


def _write_blank_label(folder: Path) -> Path:
    """Write the transparent 1x1 label into ``folder`` and return its path."""
    path = folder / NO_LABEL_NAME
    path.write_bytes(TRANSPARENT_PNG)
    return path
