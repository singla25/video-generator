"""Pure builders for the FFmpeg filter graph and output options.

Everything here maps a ``TimingPlan`` and the template facts to strings. Nothing runs ffmpeg,
so it can be tested exhaustively. The engine only executes the plan; it never recomputes it.

Audio layout (template time ``t``; slot = [start, end]):
  head   = template[0, start]                 kept as is, fades out before the old name begins
  region = new name, stretched, padded         replaces [start, end + absorbed + extension + gap]
  tail   = template[end + absorbed - cf, T]    keeps its place, shifted by extension + gap
Video: the slot is slowed by the extension; the frame after the name is held for the gap (DD-34).
Head/region and region/tail are joined with a crossfade of ``cf`` seconds. The region waits
``cf`` seconds, so the new name still starts at ``start``. If there is less template than ``cf``
before the slot, that joint lies inside the slot instead.
A new recording has no room behind it, so the template's room noise plays under the region.
"""

from __future__ import annotations

import math
from fractions import Fraction

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.timing import TimingPlan
from vidgen.infrastructure.ffmpeg.facts import TemplateFacts

EPSILON_S = 1e-6
# ebur128 reads nothing from less than one 400 ms block. Both sides of a loudness comparison are
# padded to it, so a very short name is still matched and the added silence cancels out.
LOUDNESS_BLOCK_S = 0.4
BLOCK_PAD = f"apad=whole_dur={LOUDNESS_BLOCK_S}"
H264 = "h264"
HEVC = "hevc"
VIDEO_PRESET = "veryfast"
VIDEO_CRF = "18"
STEP_CRF = "12"  # a file between two steps is encoded again, so it keeps more detail
STEP_AUDIO_BITRATE = "320k"
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "128k"
CROSSFADE_CURVE = "qsin"  # equal-power fade: no dip in level at the joint
ONSET_FADE = "afade=t=in:d=0.005"  # no click if the new recording starts at full level
LABEL_INPUT = "2:v"
PLAIN_PIX_FMTS = ("yuv420p", "yuvj420p")
REQUIRED_METADATA = ("creator_entity", "generated_on", "batch_id")
MAX_METADATA_CHARS = 1024
INTERPOLATION_LOOKAHEAD_FRAMES = 3


def seconds(value: float) -> str:
    """Format seconds for a filter argument."""
    return f"{value:.6f}"


def region_length(slot: tuple[float, float], plan: TimingPlan) -> float:
    """Output length of the part that replaces the slot (slot + absorbed + extension + gap)."""
    return slot[1] - slot[0] + plan.pause_absorbed_s + plan.extension_s + plan.gap_s


def tail_start(slot: tuple[float, float], plan: TimingPlan) -> float:
    """Template time where untouched audio resumes."""
    return slot[1] + plan.pause_absorbed_s


def audio_format(facts: TemplateFacts) -> str:
    """Filter that converts any audio to the template's rate and channel layout."""
    return (
        f"aformat=sample_fmts=fltp:sample_rates={facts.sample_rate}"
        f":channel_layouts={facts.channel_layout}"
    )


def stretch_chain(facts: TemplateFacts, plan: TimingPlan) -> str:
    """Convert the new audio to the template format and apply the planned speed-up."""
    chain = audio_format(facts)
    if abs(plan.stretch_factor - 1.0) > EPSILON_S:
        chain += f",atempo={1.0 / plan.stretch_factor:.6f}"
    return chain


def region_chain(
    facts: TemplateFacts, slot: tuple[float, float], plan: TimingPlan, gain_db: float
) -> str:
    """Full filter chain that turns the new recording into the region audio."""
    return f"{stretch_chain(facts, plan)},volume={gain_db:.3f}dB,{_fill_region(slot, plan)}"


def measure_chain(facts: TemplateFacts, slot: tuple[float, float], plan: TimingPlan) -> str:
    """The region audio before any gain, so its loudness is measured as the output check does.

    Speech shorter than the region is padded to it, and a region shorter than one measuring
    block is padded to a block, as the template side is.
    """
    return f"{stretch_chain(facts, plan)},{_fill_region(slot, plan)},{BLOCK_PAD}"


def _fill_region(slot: tuple[float, float], plan: TimingPlan) -> str:
    """Pad or cut the audio to exactly the region's length."""
    length = seconds(region_length(slot, plan))
    return f"apad=whole_dur={length},atrim=end={length},asetpts=PTS-STARTPTS"


def audio_graph(
    facts: TemplateFacts,
    slot: tuple[float, float],
    plan: TimingPlan,
    crossfade_s: float,
    gain_db: float,
    room_tone: tuple[float, float] | None = None,
) -> str:
    """Filter graph producing ``[aout]``: head + crossfade + region + crossfade + tail.

    ``room_tone`` is a stretch of the template's room noise to play under the region.
    """
    start, _ = slot
    resume = min(tail_start(slot, plan), facts.duration_s)
    before = start > crossfade_s  # room to fade out before the slot
    lead = f",{ONSET_FADE},adelay=delays={crossfade_s * 1000:.3f}:all=1" if before else ""
    region = f"[1:a]{region_chain(facts, slot, plan, gain_db)}{lead}"
    if room_tone is None:
        parts = [f"{region}[mid]"]
    else:
        length = region_length(slot, plan) + (crossfade_s if before else 0.0)
        parts = [
            f"{region}[voice]",
            *_room_noise(facts, room_tone, length),
            "[voice][room]amix=inputs=2:duration=first:normalize=0[mid]",
        ]
    current = "mid"
    fade = f"acrossfade=d={seconds(crossfade_s)}:c1={CROSSFADE_CURVE}:c2={CROSSFADE_CURVE}"
    if start > EPSILON_S:
        head_end = seconds(start if before else start + crossfade_s)
        parts.append(f"[0:a]{audio_format(facts)},atrim=end={head_end},asetpts=PTS-STARTPTS[head]")
        parts.append(f"[head][{current}]{fade}[joined]")
        current = "joined"
    if resume < facts.duration_s - EPSILON_S:
        tail_from = seconds(resume - crossfade_s)
        parts.append(
            f"[0:a]{audio_format(facts)},atrim=start={tail_from},asetpts=PTS-STARTPTS[tail]"
        )
        parts.append(f"[{current}][tail]{fade}[final]")
        current = "final"
    parts.append(f"[{current}]anull[aout]")
    return ";".join(parts)


def _room_noise(facts: TemplateFacts, stretch: tuple[float, float], length_s: float) -> list[str]:
    """Filters producing ``[room]``: the stretch played forward and backward until it is long
    enough. Turning round at the ends leaves no jump, so the repeat cannot click."""
    first, last = (round(edge * facts.sample_rate) for edge in stretch)
    return [
        f"[0:a]{audio_format(facts)},atrim=start_sample={first}:end_sample={last}"
        ",asetpts=PTS-STARTPTS,asplit[forth][turn]",
        "[turn]areverse[back]",
        f"[forth][back]concat=n=2:v=0:a=1,aloop=loop=-1:size={2 * (last - first)}"
        f",atrim=end={seconds(length_s)}[room]",
    ]


def _frames_before(time_s: float, fps: Fraction) -> int:
    """How many frames of a constant-rate video start before ``time_s``."""
    return math.ceil(time_s * float(fps) - EPSILON_S)


def _nearest_frames(duration_s: float, fps: Fraction) -> int:
    """A duration in whole frames, rounded half up as FFmpeg's ``tpad`` rounds it."""
    return math.floor(duration_s * float(fps) + 0.5)


def _video_segments(facts: TemplateFacts, slot: tuple[float, float], plan: TimingPlan) -> list[str]:
    """Trim expressions for the template video, with the slot slowed by the extension (D-11).

    A name longer than the slot goes on into the pause after it, so that part of the video plays
    before the last frame is cloned for ``gap_s`` seconds (DD-34). Holding at the slot's end
    would freeze the mouth while the name is still being said.

    A slot rarely starts and ends exactly on a frame, so the slot segment is measured in whole
    frames and cut to an exact frame count. Otherwise the slow-down multiplies the rounding and
    the picture ends up longer than the sound.
    """
    start, end = slot
    fps = Fraction(facts.fps)
    frames = _frames_before(min(end, facts.duration_s), fps) - _frames_before(start, fps)
    length_s = float(frames / fps)
    slow = (length_s + plan.extension_s) / length_s
    # Without a hold there is nothing to place, so the pause stays part of the tail.
    resume = min(tail_start(slot, plan), facts.duration_s) if plan.gap_s > EPSILON_S else end
    # A pause too short to contain a frame has nothing to hold, so the hold stays on the slot.
    moving_pause = _frames_before(resume, fps) > _frames_before(min(end, facts.duration_s), fps)
    # The hold ends whichever segment comes last before the tail. After a moving pause it is
    # outside the slot segment, so its frames come out of that segment's exact count.
    hold = f",tpad=stop_mode=clone:stop_duration={seconds(plan.gap_s)}"
    hold = hold if plan.gap_s > EPSILON_S else ""
    wanted = frames + _nearest_frames(plan.extension_s + plan.gap_s, fps)
    if moving_pause:
        wanted -= _nearest_frames(plan.gap_s, fps)
    segments: list[str] = []
    if start > EPSILON_S:
        segments.append(f"trim=end={seconds(start)},setpts=PTS-STARTPTS")
    slot_hold = "" if moving_pause else hold
    respace = f"{slot_hold},fps={facts.fps}"
    if plan.extension_s > EPSILON_S:
        respace = _interpolated(facts.fps, slow / float(fps)) + respace
    padding = slow / float(fps) + (0.0 if moving_pause else plan.gap_s)
    # Respace to the output rate, hold the last frame long enough, then keep exactly ``wanted``.
    # The last slowed picture needs the one after the slot to move towards, or it stands still.
    source_end = end + 1 / float(fps) if plan.extension_s > EPSILON_S else end
    segments.append(
        f"trim=start={seconds(start)}:end={seconds(source_end)},setpts=(PTS-STARTPTS)*{slow:.6f}"
        f"{respace}"
        f",tpad=stop_mode=clone:stop_duration={seconds(padding)}"
        f",trim=end_frame={wanted},setpts=PTS-STARTPTS"
    )
    if moving_pause:
        segments.append(
            f"trim=start={seconds(end)}:end={seconds(resume)},setpts=PTS-STARTPTS{hold}"
        )
    if resume < facts.duration_s - EPSILON_S:
        segments.append(f"trim=start={seconds(resume)},setpts=PTS-STARTPTS")
    return segments


def _interpolated(fps: str, slowed_frame_s: float) -> str:
    """Fill a slowed-down slot with in-between pictures; repeating frames looks like a stutter.

    ``minterpolate`` looks ahead and drops the last frames, so some clones are added first.
    """
    spare = seconds(INTERPOLATION_LOOKAHEAD_FRAMES * slowed_frame_s)
    return f",tpad=stop_mode=clone:stop_duration={spare},minterpolate=fps={fps}:mi_mode=mci"


def slow_graph(facts: TemplateFacts, slot: tuple[float, float], extension_s: float) -> str:
    """Filter graph producing ``[vout]`` and ``[aout]``: the slot slowed, nothing else changed.

    Silence of the same length goes in where the slot starts. The new name replaces it later.
    """
    plan = TimingPlan(1.0, 0.0, extension_s, 0.0, slot[1] - slot[0] + extension_s)
    cut = seconds(slot[0])
    sound = [
        f"[0:a]{audio_format(facts)},asplit[a0][a1]",
        f"[a0]atrim=end={cut},apad=pad_dur={seconds(extension_s)},asetpts=PTS-STARTPTS[before]",
        f"[a1]atrim=start={cut},asetpts=PTS-STARTPTS[after]",
        "[before][after]concat=n=2:v=0:a=1[aout]",
    ]
    if slot[0] <= EPSILON_S:  # nothing before the slot to add the silence to
        delay = f"adelay=delays={extension_s * 1000:.3f}:all=1"
        sound = [f"[0:a]{audio_format(facts)},{delay}[aout]"]
    picture = f"{_timed_video(facts, slot, plan)};[base]format={facts.pix_fmt}[vout]"
    return ";".join([picture, *sound])


def _timed_video(facts: TemplateFacts, slot: tuple[float, float], plan: TimingPlan) -> str:
    """Filters producing ``[base]``: the template picture with the planned slow-down and hold."""
    if plan.extension_s > EPSILON_S or plan.gap_s > EPSILON_S:
        segments = _video_segments(facts, slot, plan)
        names = [f"[s{i}]" for i in range(len(segments))]
        split = f"[0:v]split={len(segments)}" + "".join(f"[i{i}]" for i in range(len(segments)))
        trims = [f"[i{i}]{seg}{names[i]}" for i, seg in enumerate(segments)]
        join = f"{''.join(names)}concat=n={len(segments)}:v=1:a=0,fps={facts.fps}[base]"
        return ";".join([split, *trims, join])
    return f"[0:v]fps={facts.fps}[base]"


def video_graph(facts: TemplateFacts, slot: tuple[float, float], plan: TimingPlan) -> str:
    """Filter graph producing ``[vout]``: optional slow-down and hold, fps, label overlay."""
    base = _timed_video(facts, slot, plan)
    # format=auto converts every full frame to draw a small badge (about 4x slower), so it is
    # only used when the default 4:2:0 blend would lose precision the template has.
    blend = "" if facts.pix_fmt in PLAIN_PIX_FMTS else ":format=auto"
    overlay = f"[base][{LABEL_INPUT}]overlay=0:0{blend},format={facts.pix_fmt}[vout]"
    return f"{base};{overlay}"


def codec_args(facts: TemplateFacts, crf: str = VIDEO_CRF) -> list[str]:
    """Video encoder options that keep the template's codec family."""
    if facts.video_codec == H264:
        return ["-c:v", "libx264", "-preset", VIDEO_PRESET, "-crf", crf]
    if facts.video_codec == HEVC:
        return ["-c:v", "libx265", "-preset", VIDEO_PRESET, "-crf", crf,
                "-tag:v", "hvc1", "-x265-params", "log-level=error"]  # fmt: skip
    raise DomainError(FailureCode.UNSUPPORTED_VIDEO)


def metadata_args(metadata: dict[str, str]) -> list[str]:
    """``-metadata`` options for our keys only; template tags are dropped by the caller."""
    args: list[str] = []
    for key, value in metadata.items():
        args += ["-metadata", f"{key}={value[:MAX_METADATA_CHARS]}"]
    return args


def validate_metadata(metadata: dict[str, str]) -> None:
    """The creator entity, date and batch id are mandatory and non-blank (C3)."""
    for key in REQUIRED_METADATA:
        if not metadata.get(key, "").strip():
            raise ValueError(f"metadata '{key}' is required")
