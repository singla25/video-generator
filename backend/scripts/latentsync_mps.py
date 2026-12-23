"""Run official LatentSync 1.5 inference on Apple Silicon (MPS), outside the app's environment.

LatentSync needs other library versions than the app, so the app starts this file with the
Python of LatentSync's own virtualenv (see ``backend/scripts/latentsync/README.md``). The clone
is not edited; CUDA-only parts are swapped out at runtime. Usage::

    python latentsync_mps.py <latentsync_home> <video> <speech.wav> <start_s> <frames> <out_dir>

The lip-synced frames are written as ``<out_dir>/frames_out/%08d.png``.
"""

# mypy and the app's imports do not apply: these libraries exist only in LatentSync's virtualenv.
from __future__ import annotations

import os
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

FPS = 25
STEPS, GUIDANCE, SEED = 20, 1.5, 1247  # the values of the repo's inference.sh


def main(argv: list[str]) -> None:
    """Lip-sync ``frames`` frames of the video from ``start_s`` to the speech."""
    home, video, speech, start_s, count, out_dir = argv
    home_dir, out = Path(home).resolve(), Path(out_dir).resolve()
    weights, repo = home_dir / "weights", home_dir / "repo"
    sys.path.insert(0, str(repo))
    os.chdir(repo)  # the repo's configs are relative paths

    # decord has no Apple Silicon build; video and audio are read below without it.
    decord: Any = types.ModuleType("decord")
    decord.AudioReader = decord.VideoReader = decord.cpu = None
    sys.modules["decord"] = decord

    import cv2
    import librosa
    import numpy as np
    import torch
    from diffusers import AutoencoderKL, DDIMScheduler
    from insightface.app import FaceAnalysis
    from latentsync.models.unet import UNet3DConditionModel
    from latentsync.pipelines import lipsync_pipeline as lp
    from latentsync.utils import face_detector
    from latentsync.utils.affine_transform import AlignRestore
    from latentsync.utils.image_processor import ImageProcessor
    from latentsync.whisper.audio2feature import Audio2Feature
    from omegaconf import OmegaConf

    frames_in, frames_out = out / "frames_in", out / "frames_out"
    for folder in (frames_in, frames_out):
        folder.mkdir(parents=True, exist_ok=True)
    # same seek and rate as the app's MuseTalk path, so both models see the same frames
    subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["ffmpeg", "-v", "error", "-y", "-ss", start_s, "-i", video, "-vf", f"fps={FPS}",  # noqa: S607
         "-frames:v", count, "-start_number", "0", str(frames_in / "%08d.png")],
        check=True,
    )  # fmt: skip
    frames = np.stack(
        [cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB) for p in sorted(frames_in.glob("*"))]
    )

    def cpu_face_init(self: Any, device: str = "cpu") -> None:
        self.app = FaceAnalysis(
            allowed_modules=["detection", "landmark_2d_106"],
            root=str(weights / "insightface"),
            providers=["CPUExecutionProvider"],
        )
        self.app.prepare(ctx_id=-1, det_size=(512, 512))

    def cpu_image_processor(resolution: int, device: str, mask_image: Any) -> Any:
        # warping stays on the CPU in float32; only the neural networks run on MPS
        processor = ImageProcessor(resolution, device="cpu", mask_image=mask_image)
        processor.restorer = AlignRestore(resolution=resolution, device="cpu", dtype=torch.float32)
        processor.face_detector = face_detector.FaceDetector()
        return processor

    real_write = lp.write_video

    def write_video(path: str, video_frames: Any, fps: int) -> None:
        for i, frame in enumerate(video_frames):
            cv2.imwrite(str(frames_out / f"{i:08d}.png"), cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
        real_write(path, video_frames, fps)

    # decoded faces come off MPS; the paste-back runs on the CPU
    real_restore = lp.LipsyncPipeline.restore_video

    def restore(self: Any, faces: Any, *rest: Any) -> Any:
        return real_restore(self, faces.cpu(), *rest)

    face_detector.FaceDetector.__init__ = cpu_face_init
    lp.ImageProcessor = cpu_image_processor
    lp.read_video = lambda path, use_decord=False: frames
    lp.read_audio = lambda path: torch.from_numpy(librosa.load(path, sr=16000, mono=True)[0])
    lp.write_video = write_video
    lp.LipsyncPipeline.restore_video = restore

    dtype = torch.float32
    config = OmegaConf.load("configs/unet/stage2.yaml")  # the 1.5 (256 px) config
    vae = AutoencoderKL.from_pretrained(str(weights / "vae"), torch_dtype=dtype)
    vae.config.scaling_factor, vae.config.shift_factor = 0.18215, 0
    unet, _ = UNet3DConditionModel.from_pretrained(
        OmegaConf.to_container(config.model), str(weights / "latentsync_unet.pt"), device="cpu"
    )
    pipeline = lp.LipsyncPipeline(
        vae=vae,
        audio_encoder=Audio2Feature(
            model_path=str(weights / "whisper/tiny.pt"),
            device="cpu",
            num_frames=config.data.num_frames,
            audio_feat_length=config.data.audio_feat_length,
        ),
        unet=unet.to(dtype=dtype),
        scheduler=DDIMScheduler.from_pretrained("configs"),
    ).to("mps")
    torch.manual_seed(SEED)
    pipeline(
        video_path=video,
        audio_path=speech,
        video_out_path=str(out / "clip.mp4"),
        num_frames=config.data.num_frames,
        num_inference_steps=STEPS,
        guidance_scale=GUIDANCE,
        weight_dtype=dtype,
        width=config.data.resolution,
        height=config.data.resolution,
        mask_image_path=config.data.mask_image_path,
        temp_dir=str(out / "temp"),
    )


if __name__ == "__main__":
    main(sys.argv[1:])
