"""Lip sync with LatentSync 1.5: better mouth than MuseTalk, far slower (about 1 min per name).

The model runs in a child process with its own virtualenv (its libraries clash with ours) and
needs about 19 GB, so the app's models are released first. Set up as described in
``backend/scripts/latentsync/README.md``.
"""

from __future__ import annotations

import math
import os
import shutil
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

from vidgen.infrastructure.local_ai import musetalk_support as support
from vidgen.infrastructure.local_ai._common import atomic_output, require_audio
from vidgen.infrastructure.local_ai.errors import LocalAiError
from vidgen.infrastructure.local_ai.guard import SingleRenderGuard

RUNNER = Path(__file__).resolve().parents[3] / "scripts" / "latentsync_mps.py"
# The child runs third-party code, so it gets none of the app's settings or secrets.
PASSED_ENV = ("PATH", "HOME", "TMPDIR", "LANG")
CHILD_ENV = {
    "PYTORCH_ENABLE_MPS_FALLBACK": "1",
    "HF_HUB_OFFLINE": "1",
    "NO_ALBUMENTATIONS_UPDATE": "1",
}

Runner = Callable[[list[str], dict[str, str]], str]
Paste = Callable[[Path, Path], None]  # (original frames, made frames), rewritten in place


def _run(command: list[str], env: dict[str, str]) -> str:
    return support.run_tool(command, env=env)


class LatentSyncLipSyncer:
    """``LipSyncer`` port backed by a LatentSync home folder (repo, venv, weights)."""

    def __init__(
        self,
        home: Path,
        guard: SingleRenderGuard | None = None,
        free_memory: Callable[[], None] | None = None,
        runner: Runner = _run,
        paste: Paste | None = None,
    ) -> None:
        self._home = home.resolve()
        self._guard = guard or SingleRenderGuard()
        self._free_memory = free_memory or (lambda: None)
        self._runner = runner
        self._paste = paste

    def sync(
        self,
        video: Path,
        audio: Path,
        out: Path,
        start_s: float = 0.0,
        key_from: Path | None = None,
    ) -> None:
        """Write ``video`` lip-synced to ``audio`` from ``start_s`` on to ``out``.

        ``key_from`` is part of the port and unused: LatentSync caches no face boxes.
        """
        if not math.isfinite(start_s) or start_s < 0:
            raise ValueError(f"start_s must be a finite number of seconds >= 0, got {start_s!r}")
        require_audio(audio)
        python = self._home / "venv" / "bin" / "python"
        if not python.exists() or not (self._home / "repo").is_dir():
            raise LocalAiError("LatentSync is not set up; see backend/scripts/latentsync/README.md")
        count = max(1, math.floor(support.video_duration(audio) * support.MUSETALK_FPS))
        env = {key: os.environ[key] for key in PASSED_ENV if key in os.environ} | CHILD_ENV
        with self._guard.acquire(), TemporaryDirectory(prefix="latentsync-") as folder:
            work = Path(folder)
            self._free_memory()
            command = [
                str(python), str(RUNNER), str(self._home), str(video.resolve()),
                str(audio.resolve()), f"{start_s:.6f}", str(count), str(work),
            ]  # fmt: skip
            with support.timed("lipsync.latentsync"):
                self._runner(command, env)
            frames = _first_frames(work / "frames_out", work / "blended", count)
            if self._paste:
                with support.timed("lipsync.paste"):
                    self._paste(work / "frames_in", frames)
            with atomic_output(out) as tmp:
                support.assemble_video(frames, count, video, tmp, start_s=start_s)


def _first_frames(made: Path, keep: Path, count: int) -> Path:
    """Copy exactly ``count`` frames into ``keep``; the model may round its own count up."""
    frames = sorted(made.glob("*.png"))
    if len(frames) < count:
        raise LocalAiError("lip sync produced an unexpected number of frames")
    keep.mkdir()
    for frame in frames[:count]:
        shutil.move(frame, keep / frame.name)
    return keep
