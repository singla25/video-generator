# STATE: where the project is today

Updated: 2026-12-23, from GitHub (`main` at dbeab43, #83) and the project notes. Update after every merged PR and every real run.
The story so far is in `docs/PROGRESS.md`. Proof for each line is in `docs/CHECKPOINTS.md`. What is left is in `docs/PLAN.md`.

## Is Version 1 complete?
**No.** The whole flow works on the Mac, but it is not yet accepted as good.

| Area | Today |
|---|---|
| Flow (upload, preview, approve, render, download) | Works. Last measured batch: 15 made-up names, median 15 s a row, about 4 minutes |
| Fast lip sync (MuseTalk) | Doubled lips fixed (#83). Mouth movement is still soft and weak |
| Higher quality (LatentSync, demo batches only) | Works in the app, about 1.5 minutes a video, 20 GB peak. In a 2-name test one mouth barely moved on the name and one name was unclear. Its face models are non-commercial |
| Memory | Tight: 17 to 20 GB worker peak on a 24 GB Mac, swap up to 14 GB |
| Output checks | In a 22 December run, 11 of 15 failed the loudness check in `enforce` mode. The limit was loosened for short stretches (#78); not re-confirmed on a full batch |
| Databases on the Mac | Demo database at migration 0005. The real one is not updated |
| Dashboard | Works; design not signed off |

## Main branch
- `main` is at dbeab43 (#83) and CI is green.
- Open: #84 (voices first, off by default) and #85 (MediaPipe face finding for MuseTalk, not yet tried on the Mac).
- Branch protection on `main` is **off** (checked 2026-12-23).

## Other versions
- **V2 (Kaggle):** not built. Voice and speech-to-text ran by hand on a Kaggle GPU; lip sync never ran on any GPU.
- **V3 (paid):** not planned in detail. Nothing is rented.
- **Real campaign or client use:** not allowed yet (licences, legal sign-off, backups).
