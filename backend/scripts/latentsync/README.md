# LatentSync 1.5 (the "higher quality" lip sync)

Optional. It runs in its own virtualenv because its libraries clash with the app's. Apple
Silicon only; a render peaks at about 19 GB and takes about a minute per name.

A home folder holds three things:

```
<home>/repo/     git clone of github.com/bytedance/LatentSync (tested at a229c39)
<home>/venv/     Python 3.11 virtualenv with requirements.txt from this folder, then mediapipe
<home>/weights/  latentsync_unet.pt, whisper/tiny.pt (huggingface.co/ByteDance/LatentSync-1.5),
                 vae/ (stabilityai/sd-vae-ft-mse), mediapipe/face_landmarker.task
```

Two extra steps after `pip install -r requirements.txt`. MediaPipe goes in without its own
dependencies, because it would pull a second copy of OpenCV:

```
<home>/venv/bin/pip install --no-deps mediapipe==1.5.0
mkdir -p <home>/weights/mediapipe
curl -o <home>/weights/mediapipe/face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
shasum -a 256 <home>/weights/mediapipe/face_landmarker.task
# expect 64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff
```

Point the app at it with `VIDGEN_LATENTSYNC_DIR=<home>`. Without that setting the choice is not
offered.

Licences: code Apache 2.0, LatentSync weights OpenRAIL++ (has use restrictions), VAE and Whisper
MIT, MediaPipe Apache 2.0 (not confirmed for the face model bundle). InsightFace, whose models are
for non-commercial research only, is no longer used; `latentsync_face.py` finds the face instead.
The app still accepts this option for demo and learning batches only (ADR-015).
