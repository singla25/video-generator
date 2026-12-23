"""One-time MuseTalk setup for AI_MODE=local (run by a person, with internet, never by the app).

Usage: python backend/scripts/setup_musetalk.py <weights_dir>

Creates ``<weights_dir>/musetalk/`` with the pinned upstream clone in ``repo/`` (patched for
Apple silicon, see ``musetalk_mac.patch``) and the model files, the face model included, in
``repo/models/``. After this the app runs fully offline (ADR-012).
Every step is skipped when already done, so the script is safe to run again.
Pilot use, this Mac (DD-31), until the face model licence is confirmed (ADR-012).
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO_URL = "https://github.com/TMElyralab/MuseTalk.git"
REPO_COMMIT = "0a89dec45a0192b824e3cf4daf96c239440c5ed8"
PATCH = Path(__file__).resolve().parent / "musetalk_mac.patch"
# (HF repo, sub-folder under models/, files); mirrors the weights used in the M2 spike.
HF_JOBS = [
    ("TMElyralab/MuseTalk", "", ["musetalkV15/*"]),
    ("stabilityai/sd-vae-ft-mse", "sd-vae", ["config.json", "diffusion_pytorch_model.bin"]),
    (
        "openai/whisper-tiny",
        "whisper",
        ["config.json", "pytorch_model.bin", "preprocessor_config.json"],
    ),
]


FACE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)
FACE_MODEL_SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"


def run(*command: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run a command and return its result without raising on a non-zero exit."""
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)  # noqa: S603


def clone_and_patch(repo: Path) -> None:
    """Clone the pinned commit and apply the Mac patch once."""
    if not (repo / ".git").is_dir():
        done = run("git", "clone", REPO_URL, str(repo))
        if done.returncode:
            sys.exit(f"git clone failed: {done.stderr[-300:]}")
    if run("git", "checkout", "--quiet", REPO_COMMIT, cwd=repo).returncode:
        sys.exit("could not check out the pinned MuseTalk commit")
    if run("git", "apply", "--check", "--reverse", str(PATCH), cwd=repo).returncode == 0:
        print("patch already applied")
        return
    done = run("git", "apply", str(PATCH), cwd=repo)
    if done.returncode:
        sys.exit(f"patch failed: {done.stderr[-300:]}")
    print("patch applied")


def download_models(models: Path) -> None:
    """Fetch the model files from Hugging Face; no face-parsing weights are needed."""
    from huggingface_hub import snapshot_download

    for repo_id, sub, patterns in HF_JOBS:
        target = models / sub if sub else models
        snapshot_download(repo_id, local_dir=str(target), allow_patterns=patterns)
        print("ok", repo_id)


def download_face_model(models: Path) -> None:
    """Fetch MediaPipe's face landmarker once and check it is the file we tested (G8)."""
    target = models / "mediapipe" / "face_landmarker.task"
    if target.is_file() and _sha256(target) == FACE_MODEL_SHA256:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    urllib.request.urlretrieve(FACE_MODEL_URL, part)  # noqa: S310 - fixed https address
    if _sha256(part) != FACE_MODEL_SHA256:
        part.unlink()
        sys.exit("the face model download does not match the expected checksum")
    part.replace(target)
    print("face model downloaded")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    """Run all setup steps for the weights folder given on the command line."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = Path(sys.argv[1]).resolve() / "musetalk"
    repo = root / "repo"
    root.mkdir(parents=True, exist_ok=True)
    clone_and_patch(repo)
    download_models(repo / "models")
    download_face_model(repo / "models")
    print(f"MuseTalk ready in {root}")


if __name__ == "__main__":
    main()
