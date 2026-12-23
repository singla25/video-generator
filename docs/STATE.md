# STATE: where the project is today

Updated: 2026-12-23, from GitHub (`main` at adc6f70, #93), the [Mac test report](https://claude.ai/artifact/KpucU8pEDEBS9QbNhEk4zQ) and the project notes. Update after every merged PR and every real run.
The story so far is in `docs/PROGRESS.md`. Proof for each line is in `docs/CHECKPOINTS.md`. What is left is in `docs/PLAN.md`.

## Is Version 1 complete?
**No.** The flow works on the Mac and most findings are fixed in code, but the combined `main` has not run on the Mac.

| Area | Today |
|---|---|
| Flow (upload, preview, approve, render, download) | Worked in the Mac test, before tonight's fixes: 7 of 10 videos finished and 3 were wrongly rejected. Fix merged (#90), short names still open (#94) |
| Voice | Up to three tries per name and listening before rendering (#88). About 30 s per video against 14 s with one try on the Mac; #95 (open) aims to stop sooner. Nobody has judged by ear yet |
| Fast lip sync (MuseTalk) | Mouth freeze fixed (#89). Mouth is still soft. Beard blur and overrun fix open (#96). New face finder (#85) gave about the same lips and used less memory; beards not tested |
| Higher quality (LatentSync, demo batches only) | About 1.5 minutes a video, 20 GB peak. Some mouths barely move. Its face models are non-commercial |
| Memory | Tight on a 24 GB Mac: about 26 GB held during the first preview in the test. Fix merged (#92), not measured |
| Databases on the Mac | Demo database at migration 0005. The real one is not updated |
| Dashboard | Settings, Help, history status and phone layout added (#93); design not signed off |

## Main branch
- `main` is at adc6f70 (#93) and its GitHub checks pass.
- Open: #94, #95 and #96. All three conflict with `main` and wait for a Mac check.
- Before the next Mac run: `scripts/dev_up.sh`, then `backend/scripts/setup_musetalk.py` (#85).
- Branch protection on `main` is **off** (checked 2026-12-23).

## Other versions
- **V2 (Kaggle):** not built. Voice and speech-to-text ran by hand on a Kaggle GPU; lip sync never ran on any GPU.
- **V3 (paid):** not planned in detail. Nothing is rented.
- **Real campaign or client use:** not allowed yet (licences, legal sign-off, backups).
