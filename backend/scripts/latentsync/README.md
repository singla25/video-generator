# LatentSync 1.5 (the "higher quality" lip sync)

Optional. It runs in its own virtualenv because its libraries clash with the app's. Apple
Silicon only; a render peaks at about 19 GB and takes about a minute per name.

A home folder holds three things:

```
<home>/repo/     git clone of github.com/bytedance/LatentSync (tested at a229c39)
<home>/venv/     Python 3.11 virtualenv with requirements.txt from this folder
<home>/weights/  latentsync_unet.pt, whisper/tiny.pt (huggingface.co/ByteDance/LatentSync-1.5),
                 vae/ (stabilityai/sd-vae-ft-mse), insightface/models/buffalo_l/
```

Point the app at it with `VIDGEN_LATENTSYNC_DIR=<home>`. Without that setting the choice is not
offered.

Licences: code Apache 2.0, model weights OpenRAIL++, and the InsightFace face models are for
non-commercial research only, so do not use this option for client work without replacing
them or buying a licence.
