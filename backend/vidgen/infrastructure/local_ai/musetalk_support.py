"""MuseTalk helpers without heavy imports: ffmpeg calls, template fingerprint, landmark cache.

Memory note (measured in the M2 spike, RESULTS.md): one MuseTalk render peaks at 16-18 GB on
the 24 GB Mac, so only one runs at a time (``SingleRenderGuard``) and the models stay loaded
between renders instead of being rebuilt.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import subprocess
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from fractions import Fraction
from pathlib import Path
from typing import Any

from vidgen.infrastructure.local_ai.errors import LocalAiError
from vidgen.logging import log_event

logger = logging.getLogger(__name__)

Box = tuple[int, int, int, int]

MUSETALK_FPS = 25  # the rate MuseTalk v1.5 was validated at (S6)
CACHE_VERSION = "v2"  # bump when the cropping logic changes
FINGERPRINT_CHUNK = 1 << 20
TOOL_TIMEOUT_S = 600.0
CRF = "18"
FRAME_EPSILON = 1e-6  # a time this close to a frame time counts as that frame
STDERR_TAIL_CHARS = 300
CACHE_DIR_NAME = "landmark_cache"


@contextmanager
def timed(step: str) -> Iterator[None]:
    """Log how long a lip sync step took, also when it fails."""
    started = time.perf_counter()
    try:
        yield
    finally:
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        log_event(logger, "stage finished", stage=step, duration_ms=duration_ms)


def run_tool(command: list[str], env: dict[str, str] | None = None) -> str:
    """Run an ffmpeg-family command; raise ``LocalAiError`` with a short tail on failure."""
    try:
        done = subprocess.run(  # noqa: S603 - fixed argument list, no shell
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=TOOL_TIMEOUT_S,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except subprocess.CalledProcessError as exc:
        raise LocalAiError(f"{command[0]} failed: {exc.stderr[-STDERR_TAIL_CHARS:]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise LocalAiError(f"{command[0]} timed out") from exc
    return done.stdout


def video_fps(video: Path, ffprobe: str = "ffprobe") -> float:
    """Average frame rate of the first video stream."""
    command = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=avg_frame_rate", "-of", "default=nw=1:nk=1", str(video),
    ]  # fmt: skip
    text = run_tool(command).strip()
    try:
        fps = float(Fraction(text))
    except (ValueError, ZeroDivisionError) as exc:
        raise LocalAiError("could not read the frame rate of the template") from exc
    if fps <= 0:
        raise LocalAiError("template has no frame rate")
    return fps


def video_duration(video: Path, ffprobe: str = "ffprobe") -> float:
    """Container duration of ``video`` in seconds."""
    command = [
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(video),
    ]  # fmt: skip
    text = run_tool(command).strip()
    try:
        seconds = float(text)
    except ValueError as exc:
        raise LocalAiError("could not read the length of the template") from exc
    if not math.isfinite(seconds) or seconds <= 0:
        raise LocalAiError("template has no length")
    return seconds


def landmark_key(fingerprint: str, start_s: float) -> str:
    """Face-box cache key for a template lip-synced from ``start_s``.

    Face boxes depend on the frames read, so each start gets its own key; a start of 0.0 keeps
    the plain fingerprint, so the cache written before this change still applies.
    """
    if start_s == 0.0:
        return fingerprint
    return f"{fingerprint}-s{round(start_s * 1000)}"


def extract_frames(
    video: Path, folder: Path, count: int, ffmpeg: str = "ffmpeg", *, start_s: float = 0.0
) -> list[Path]:
    """Write ``count`` frames at ``MUSETALK_FPS`` from ``start_s`` as numbered PNGs.

    The seek goes before ``-i`` so ffmpeg jumps to the frame instead of decoding up to it.
    """
    seek = ["-ss", f"{start_s:.6f}"] if start_s > 0 else []
    command = [
        ffmpeg, "-v", "error", "-y", *seek, "-i", str(video), "-vf", f"fps={MUSETALK_FPS}",
        "-frames:v", str(count), "-start_number", "0", str(folder / "%08d.png"),
    ]  # fmt: skip
    run_tool(command)
    frames = sorted(folder.glob("*.png"))
    if not frames:
        raise LocalAiError("no frames could be read from the template")
    return frames


def assemble_video(
    blended_dir: Path,
    frame_count: int,
    video: Path,
    out: Path,
    ffmpeg: str = "ffmpeg",
    *,
    start_s: float = 0.0,
) -> None:
    """Write ``video`` with the blended frames in place of the part from ``start_s``.

    With ``start_s`` 0.0 the blended frames come first (the original behaviour). Otherwise the
    output is the original up to ``start_s``, the blended frames, then the original from where
    they end; the output never runs longer than ``video``, and the original audio is copied.
    """
    head_s = frame_count / MUSETALK_FPS
    native = video_fps(video)
    duration = video_duration(video)
    graph = _splice_graph(native, start_s, head_s, duration)
    limit = [] if start_s == 0.0 else ["-t", f"{duration:.6f}"]
    command = [
        ffmpeg, "-v", "error", "-y", "-framerate", str(MUSETALK_FPS),
        "-i", str(blended_dir / "%08d.png"), "-i", str(video),
        "-filter_complex", graph, "-map", "[v]", "-map", "1:a?",
        "-c:v", "libx264", "-crf", CRF, "-c:a", "copy", *limit,
        "-movflags", "+faststart", str(out),
    ]  # fmt: skip
    run_tool(command)


def _splice_graph(native: float, start_s: float, head_s: float, duration: float) -> str:
    """Filter graph: original 0..start_s, blended frames, original from start_s + head_s.

    The joins are counted in whole frames of the template: cutting by time on each side lost a
    frame when the lengths did not fall on frame times, and the picture then ran ahead of the
    sound. A segment with no frames is left out, so no empty stream reaches ``concat``.
    """
    total = round(duration * native)
    first = min(math.ceil(start_s * native - FRAME_EPSILON), total)
    after = max(first + 1, round((start_s + head_s) * native))
    plain = "setpts=PTS-STARTPTS,setsar=1,format=yuv420p"
    # the last blended frame is repeated if rounding leaves the segment one frame short
    mid = (
        f"[0:v]fps={native},tpad=stop_mode=clone:stop_duration={1 / native:.6f},"
        f"trim=end_frame={after - first},{plain}[mid];"
    )
    cuts = []
    if first > 0:
        cuts.append(("head", f"trim=end_frame={first}"))
    if after < total:
        cuts.append(("tail", f"trim=start_frame={after}"))
    if not cuts:
        return mid + "[mid]null[v]"
    sources = "".join(f"[src_{name}]" for name, _ in cuts)
    split = f"[1:v]fps={native},split={len(cuts)}{sources};"
    parts = "".join(f"[src_{name}]{cut},{plain}[{name}];" for name, cut in cuts)
    names = [name for name, _ in cuts]
    order = [n for n in ("head",) if n in names] + ["mid"] + [n for n in ("tail",) if n in names]
    joined = "".join(f"[{name}]" for name in order)
    return f"{split}{parts}{mid}{joined}concat=n={len(order)}:v=1:a=0[v]"


def video_fingerprint(video: Path) -> str:
    """SHA-256 of the file content, streamed. Identifies a template, not a path."""
    digest = hashlib.sha256(CACHE_VERSION.encode())
    with video.open("rb") as handle:
        while chunk := handle.read(FINGERPRINT_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


class LandmarkCache:
    """Face boxes per template, so repeated renders skip the slow face detection.

    Boxes are kept for a prefix of the frames (the name slot starts the clip); a request for
    fewer frames reuses them, a longer one recomputes and replaces them. Stored as JSON next
    to the weights; holds numbers only, no personal data.
    """

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._memory: dict[str, list[Box]] = {}
        self._lock = threading.Lock()

    def get(self, key: str, count: int) -> list[Box] | None:
        """The first ``count`` boxes for ``key``, or ``None`` if fewer are cached."""
        boxes = self.prefix(key, count)
        return boxes if len(boxes) == count else None

    def prefix(self, key: str, count: int) -> list[Box]:
        """Up to ``count`` cached boxes from the first frame on; empty if nothing is known."""
        with self._lock:
            boxes = self._memory.get(key) or self._read(key)
            if boxes is None:
                return []
            self._memory[key] = boxes
            return boxes[:count]

    def put(self, key: str, boxes: list[Box]) -> None:
        """Remember ``boxes`` in memory and on disk (atomic write)."""
        with self._lock:
            self._memory[key] = list(boxes)
            self._folder.mkdir(parents=True, exist_ok=True)
            path = self._path(key)
            tmp = path.with_suffix(f".{os.getpid()}.part")
            try:
                tmp.write_text(json.dumps(boxes))
                os.replace(tmp, path)
            finally:
                with suppress(FileNotFoundError):
                    tmp.unlink()

    def _path(self, key: str) -> Path:
        return self._folder / f"{key}.json"

    def _read(self, key: str) -> list[Box] | None:
        try:
            raw = json.loads(self._path(key).read_text())
            return [(int(a), int(b), int(c), int(d)) for a, b, c, d in raw]
        except (FileNotFoundError, ValueError, TypeError):
            logger.info("landmark cache miss", extra={"cached": False})
            return None


def boxes_and_frames(
    cache: LandmarkCache, preprocessing: Any, key: str, paths: list[Path]
) -> tuple[list[Any], list[Any]]:
    """Face boxes and decoded frames; only frames without a cached box are searched.

    The search is the slow part (CPU, seconds per frame) and treats every frame on its own, so a
    longer name than any before pays for its extra frames only.
    """
    names = [str(p) for p in paths]
    known = cache.prefix(key, len(names))
    if len(known) == len(names):
        return list(known), preprocessing.read_imgs(names)
    found, frames = preprocessing.get_landmark_and_bbox(names[len(known) :], 0)
    boxes = known + [(int(b[0]), int(b[1]), int(b[2]), int(b[3])) for b in found]
    cache.put(key, boxes)
    if known:
        frames = preprocessing.read_imgs(names[: len(known)]) + frames
    return boxes, frames
