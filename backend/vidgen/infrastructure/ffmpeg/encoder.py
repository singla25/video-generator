"""FFmpeg video engine: splices the new name audio, overlays the label, writes metadata.

The engine executes a ``TimingPlan`` computed by the domain; it never recomputes timing.
Speech is sped up with ``atempo`` (this ffmpeg build may lack ``rubberband``; atempo is
the portable choice). Output is written to a temporary file next to the target and
published with a hard link, so an existing file is never overwritten and a failure leaves
nothing behind.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import TYPE_CHECKING

from vidgen.domain.timing import TimingPlan, TimingRules
from vidgen.infrastructure.ffmpeg import graph, loudness
from vidgen.infrastructure.ffmpeg.facts import TemplateFacts, read_template_facts, sibling_ffprobe
from vidgen.infrastructure.ffmpeg.onset import find_name_onset
from vidgen.infrastructure.ffmpeg.room_tone import find_room_tone
from vidgen.infrastructure.ffmpeg.runner import run_tool

DEFAULT_TIMEOUT_S = 600.0
DEFAULT_MAX_STRETCH_RATIO = 0.15
OUTPUT_FORMAT = "mp4"
PART_SUFFIX = ".part"


class FfmpegVideoEncoder:
    """Renders one output video from a template and a new name recording."""

    def __init__(
        self,
        ffmpeg_path: str,
        timeout_seconds: float = DEFAULT_TIMEOUT_S,
        crossfade_ms: int = TimingRules().crossfade_ms,
        *,
        ffprobe_path: str | None = None,
        max_stretch_ratio: float = DEFAULT_MAX_STRETCH_RATIO,
    ) -> None:
        self._ffmpeg = ffmpeg_path
        self._ffprobe = ffprobe_path or sibling_ffprobe(ffmpeg_path)
        self._timeout = timeout_seconds
        self._crossfade_s = TimingRules(crossfade_ms=crossfade_ms).crossfade_s  # validates 20-50
        self._max_stretch = max_stretch_ratio

    def render(
        self,
        template: Path,
        new_slot_audio: Path,
        slot: tuple[float, float],
        plan: TimingPlan,
        label_png: Path,
        metadata: Mapping[str, str],
        out: Path,
    ) -> None:
        """Write the finished video to ``out`` (which must not exist)."""
        meta = dict(metadata)
        self._check_stretch(plan)
        graph.validate_metadata(meta)
        if out.exists():
            raise FileExistsError(out.name)
        facts = read_template_facts(self._ffprobe, template, self._timeout)
        gain = self._gain_db(template, new_slot_audio, slot, plan, facts)
        command = self._command(template, new_slot_audio, slot, plan, label_png, meta, facts, gain)
        with _temp_output(out) as temp:
            run_tool([*command, str(temp)], self._timeout)
            os.link(temp, out)  # raises FileExistsError instead of overwriting

    def name_onset(self, template: Path, start_s: float, floor_s: float) -> float:
        """Where the name of the slot at ``start_s`` begins, never before ``floor_s``."""
        return find_name_onset(self._ffmpeg, template, start_s, floor_s, self._timeout)

    def stretch_audio(self, audio: Path, factor: float, out: Path) -> None:
        """Write ``audio`` sped up to ``factor`` times its length, as ``render`` does."""
        command = [
            self._ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
            "-i", str(audio), "-filter:a", f"atempo={1.0 / factor:.6f}", str(out),
        ]  # fmt: skip
        run_tool(command, self._timeout)

    def slow_slot(
        self, template: Path, slot: tuple[float, float], extension_s: float, out: Path
    ) -> None:
        """Write ``template`` with ``slot`` slowed to last ``extension_s`` longer, sound moved."""
        facts = read_template_facts(self._ffprobe, template, self._timeout)
        command = [
            self._ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y", "-i", str(template),
            "-filter_complex", graph.slow_graph(facts, slot, extension_s),
            "-map", "[vout]", "-map", "[aout]",
            *graph.codec_args(facts, graph.STEP_CRF), "-pix_fmt", facts.pix_fmt,
            "-c:a", graph.AUDIO_CODEC, "-b:a", graph.STEP_AUDIO_BITRATE,
            "-f", OUTPUT_FORMAT, str(out),
        ]  # fmt: skip
        run_tool(command, self._timeout)

    def _check_stretch(self, plan: TimingPlan) -> None:
        """Refuse a plan that stretches speech by more than the allowed ratio (R3.5)."""
        if abs(plan.stretch_factor - 1.0) > self._max_stretch + graph.EPSILON_S:
            raise ValueError("plan stretch is beyond the allowed ratio")

    def _gain_db(
        self,
        template: Path,
        audio: Path,
        slot: tuple[float, float],
        plan: TimingPlan,
        facts: TemplateFacts,
    ) -> float:
        """Gain that matches the new name's loudness to the template's.

        Both are measured over the stretches the output check compares: the template from the
        slot's start to where its sound resumes (slot plus absorbed pause).
        """
        start, end = slot[0], graph.tail_start(slot, plan)
        template_lufs = loudness.measure_lufs(
            self._ffmpeg,
            ["-ss", graph.seconds(start), "-t", graph.seconds(end - start), "-i", str(template)],
            graph.BLOCK_PAD,
            self._timeout,
        )
        new_lufs = loudness.measure_lufs(
            self._ffmpeg,
            ["-i", str(audio)],
            graph.measure_chain(facts, slot, plan),
            self._timeout,
        )
        return loudness.gain_db(template_lufs, new_lufs)

    def _command(
        self,
        template: Path,
        audio: Path,
        slot: tuple[float, float],
        plan: TimingPlan,
        label: Path,
        metadata: dict[str, str],
        facts: TemplateFacts,
        gain_db: float,
    ) -> list[str]:
        """The render command without the output path."""
        room_tone = find_room_tone(self._ffmpeg, template, slot, self._timeout)
        filters = ";".join(
            [
                graph.video_graph(facts, slot, plan),
                graph.audio_graph(facts, slot, plan, self._crossfade_s, gain_db, room_tone),
            ]
        )
        return [
            self._ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
            "-i", str(template), "-i", str(audio), "-i", str(label),
            "-filter_complex", filters, "-map", "[vout]", "-map", "[aout]",
            *graph.codec_args(facts), "-pix_fmt", facts.pix_fmt,
            "-c:a", graph.AUDIO_CODEC, "-b:a", graph.AUDIO_BITRATE,
            "-map_metadata", "-1", "-map_chapters", "-1", *graph.metadata_args(metadata),
            "-movflags", "+faststart+use_metadata_tags", "-f", OUTPUT_FORMAT,
        ]  # fmt: skip


@contextlib.contextmanager
def _temp_output(out: Path) -> Iterator[Path]:
    """A temporary file beside ``out``; removed on exit whatever happens."""
    fd, name = tempfile.mkstemp(dir=out.parent, prefix=f".{out.name}.", suffix=PART_SUFFIX)
    os.close(fd)
    temp = Path(name)
    try:
        yield temp
    finally:
        temp.unlink(missing_ok=True)


if TYPE_CHECKING:  # pragma: no cover
    from vidgen.ports import VideoEncoder

    def _satisfies_port(adapter: FfmpegVideoEncoder) -> VideoEncoder:
        return adapter
