# Research — G8 licence options for lip sync (face parser and face detector)

**Date:** 2026-12-07 · **Author:** CEO research sub-agent · **Status:** research only, no code changed.
**Inputs:** `docs/plans/g8-licence-gate.md`, `docs/decisions/ADR-012-local-ai-licences.md`, ADR-013 ("Open point").
**Not legal advice.** This is a technical reading of public project pages. A lawyer or a written licence from the rights
holder is the only way to be certain.

**How this was checked.** Web searches on 2026-12-07 with generic terms. The project pages could not be opened directly
from this session (network allowlist), so each claim comes from the search engine's excerpt of the cited page, accessed
2026-12-07. Claims with conflicting or missing sources are **UNVERIFIED**. G8-1 still requires reading each official
LICENSE / model card and recording URL + date in ADR-012.

## 1. What has to be replaced (from the repo)

| Weight | Where it is loaded | Problem (ADR-012) |
|---|---|---|
| `face-parse-bisent/79999_iter.pth` (BiSeNet, zllrunning) | `backend/scripts/setup_musetalk.py` (download); MuseTalk blending mask | Trained on CelebAMask-HQ, "non-commercial research" → **non-commercial** |
| S3FD + FAN (via `face-alignment==1.5.0`, `FaceAlignment(TWO_D)`) | `setup_musetalk.py` line ~79; face box + landmarks before MuseTalk | No licence stated for the weights → **UNVERIFIED** |

**New findings to add to the G8 audit (not in ADR-012 today):**
- `face-parse-bisent/resnet18-5c106cde.pth` (ImageNet backbone used by BiSeNet) — weight terms **UNVERIFIED**. Goes away if
  BiSeNet goes.
- **DWPose** `dw-ll_ucoco_384.pth` — MuseTalk's README names dwpose and S3FD as models that "must comply with their
  license"; this repo downloads it in `backend/spikes/m2_mac/s5_download_weights.py`. Apache-2.0 tags seen only on
  third-party re-hosts → **UNVERIFIED**. Check whether the production path loads it.
  Source: [MuseTalk README](https://github.com/TMElyralab/MuseTalk); [hr16/UnJIT-DWPose](https://huggingface.co/hr16/UnJIT-DWPose/commit/52857f324b1254fba014e27742f04369c24f119d).
- Training-data caveat: most open face detectors (S3FD, RetinaFace, YuNet) are trained on WIDER FACE. A weight with an
  **explicit permissive licence** (YuNet: MIT) is a much better position than a weight with **no licence** (S3FD), but
  dataset terms are a residual risk the Admin should knowingly accept or not.

## 2. Replacement building blocks (detector, landmarks, mask)

| Component | Code licence | Weights licence | Commercial? | Sources (2026-12-07) |
|---|---|---|---|---|
| **YuNet** (OpenCV Zoo, `cv2.FaceDetectorYN`) — detector + 5 points | Apache-2.0 (zoo repo) | **MIT** ("all files in this directory") | Yes, per stated licence | [HF opencv/face_detection_yunet](https://huggingface.co/opencv/face_detection_yunet); [zoo README](https://huggingface.co/opencv/opencv_zoo/blob/d33294bfaec5f2386dab1783e1a4031330645f57/models/face_detection_yunet/README.md) |
| **MediaPipe Face Landmarker** (BlazeFace + 478-point mesh) — detector, landmarks, mask from mesh | Apache-2.0 | Model cards reference Apache-2.0; whether it covers the whole `.task` bundle is an **open forum question** → **UNVERIFIED** | Probably yes | [Face Landmarker guide](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker); [Google AI forum thread (Nov 2026)](https://discuss.ai.google.dev/t/mediapipe-face-landmarker-license-coverage-and-third-party-hosting-clarification/197824); [Luxonis listing](https://models.luxonis.com/luxonis/mediapipe-face-landmarker/aim_AHWHb5AGeTeUve3J2gk4Sy) |
| **MediaPipe selfie multiclass** (hair / face-skin / body / clothes) — segmentation mask | Apache-2.0 | Apache-2.0 per re-hosts only → **UNVERIFIED** | Probably yes | [Image segmenter guide](https://developers.google.com/edge/mediapipe/solutions/vision/image_segmenter); [Qualcomm card](https://huggingface.co/qualcomm/MediaPipe-Selfie-Segmentation) |
| **InsightFace RetinaFace / buffalo_l** | MIT | **Non-commercial research only** (licensing by request since 2025-11) | **No** | [InsightFace README](https://raw.githubusercontent.com/deepinsight/insightface/HEAD/README.md); [model zoo](https://github.com/deepinsight/insightface/blob/e68b8b076fb11e9f75c87244d234385f0f318181/model_zoo/README.md) |
| Other CelebAMask-HQ face parsers (any BiSeNet / SegFormer trained on it) | various | Same dataset problem | **No** | ADR-012 |

## 3. Lip-sync options

| # | Option | Code licence | Weights licence | Quality / fit | GPU need | Integration effort | Sources (2026-12-07) |
|---|---|---|---|---|---|---|---|
| **A** | **MuseTalk 1.5 + YuNet (detector) + MediaPipe Face Landmarker (landmarks + mesh-hull mouth/jaw mask)** | MIT + Apache-2.0 | MuseTalk MIT (ADR-012, 2026-10-28) + YuNet MIT + MediaPipe Apache-2.0 (**bundle UNVERIFIED**) | Same generator as the pilot, so mouth quality unchanged; **risk is the blend mask**: a mesh hull has no hair/beard class, so beard edges may seam (criterion 3, beard ≥ 0.85) | Same as pilot; detectors run on CPU | **Medium**: rewrite box/landmark step and blending mask in the adapter; keep pilot path | see §2 |
| A2 | Same as A, mask from MediaPipe selfie multiclass (face-skin vs hair) | as A | as A, segmentation weights **UNVERIFIED** | Separate hair class may treat beard better than a hull — **UNVERIFIED**, must be measured | as A | Medium | see §2 |
| B | MuseTalk + RetinaFace (InsightFace) | MIT | **Non-commercial** | — | — | — | **Rejected** (licence) |
| C | **LatentSync 1.5 / 1.6** (ByteDance) | Apache-2.0 | **OpenRAIL++** (commercial allowed with use-based restrictions; full text **UNVERIFIED**) — **but its preprocessing uses InsightFace landmarks**, which are non-commercial, so a detector swap is still needed | Diffusion-based, strong sync; slower than MuseTalk | **8 GB VRAM (1.5), ≥ 18 GB (1.6)** → T4 ok for 1.5, L4 for 1.6 | **High**: new adapter, new weights (~GBs), still needs a YuNet/MediaPipe swap; landmark format differs (106 vs 68 points) | [GitHub](https://github.com/bytedance/LatentSync); [HF LatentSync-1.5 (openrail++)](https://huggingface.co/ByteDance/LatentSync-1.5); [aifreeapi guide](https://www.aifreeapi.com/en/posts/latentsync-bytedance) |
| D | Wav2Lip (and forks) | Non-commercial (changed from MIT) | Trained on LRS2 (BBC, non-commercial) | Low resolution | Low | — | **Rejected** — [Wav2Lip issue #104](https://github.com/Rudrabha/Wav2Lip/issues/104); [HF mirror README](https://huggingface.co/Nekochu/Wav2Lip/raw/main/README.md) |
| E | SadTalker | **Apache-2.0** (non-commercial restriction removed) | **UNVERIFIED** | Single-image talking head, not dubbing of an existing video → poor fit for templates | Medium | High | [OpenTalker/SadTalker](https://github.com/OpenTalker/SadTalker) |
| F | LivePortrait | MIT | MIT, **but bundled InsightFace detectors are non-commercial** (its own LICENSE says replace them) | Expression retargeting, not audio-driven → would need an extra audio-to-motion model | Medium | High | [HF KwaiVGI/LivePortrait](https://huggingface.co/KwaiVGI/LivePortrait/raw/main/README.md); [FacePoke LICENSE note](https://huggingface.co/spaces/jbilcke-hf/FacePoke/blob/main/LICENSE) |
| G | Hallo / Hallo2 (Fudan) | **UNVERIFIED** | **UNVERIFIED**; Hallo2 includes CodeFormer under **S-Lab License 1.0** (non-commercial terms) | Image animation, very slow, not template dubbing | High (≥ 24 GB class) | High | [Hallo2 fork README](https://github.com/Newgler/hallo2) |
| H | EchoMimic (Ant Group) | Apache-2.0 per a PR-branch card → **UNVERIFIED** | **UNVERIFIED** | Image animation, not dubbing | High | High | [HF BadToBest/EchoMimic (PR branch)](https://huggingface.co/BadToBest/EchoMimic/blob/refs%2Fpr%2F1/README.md?code=true) |
| I | Commercial API (e.g. sync.so, the commercial Wav2Lip successor) | — | Not self-hostable | High quality | none | Low | **Rejected**: faces/voices leave our servers → conflicts with C5 for real data — [Wav2Lip README contact](https://github.com/ithanhvv/Wav2Lip) |
| J | Keep current weights, get **written licences** (CelebAMask-HQ / face-parsing authors; S3FD/FAN authors) | — | — | Unchanged | — | Low code, slow and uncertain | Plan option in `g8-licence-gate.md` |

## 4. Recommendation

**Option A (A2 as a fallback for the mask): keep MuseTalk 1.5, replace S3FD/FAN with YuNet and replace face-parse-bisent
with a MediaPipe-based mouth/jaw mask.** Reasons: the generator (MuseTalk, MIT) and its quality stay the same; YuNet
needs no new dependency (`opencv-python-headless` is already pinned in `pyproject.toml`); every replacement weight has an
explicit permissive licence; it removes `face-alignment` and the BiSeNet ImageNet backbone from the production path.
LatentSync (C) is the only serious second choice, but it costs more GPU and still needs the same detector swap.
The deciding test is G8-4: beard texture ≥ 0.85 and no seam on the sample row; if the mesh-hull mask fails, try A2.

## 5. What the Admin must decide

1. **Approve option A** (or C / J) as the G8 replacement path, so the G8 plan's open question is closed.
2. **Approve `mediapipe` as a new dependency** (separate gate, CLAUDE.md §2.5). YuNet needs none.
3. **Accept or reject the residual dataset risk**: weights with an explicit MIT/Apache licence but trained on research
   datasets (WIDER FACE). If rejected, only option J (written licences) or a self-trained model remains.
4. **Add DWPose and the ResNet-18 backbone to the G8 audit** (ADR-012 does not list them).
5. Until 1–3 are decided, lip sync stays on the Mac (ADR-013 option (c)) and off every cloud provider.

This memo is not legal advice.
