# ROADMAP: the order of work

Owner: the CEO. Created 2026-12-07, updated 2026-12-22. Goal: `docs/GOAL.md`. Proof: `docs/CHECKPOINTS.md`. Today: `docs/STATE.md`. Next steps in detail: `docs/PLAN.md`.
Read this file first after a break, then `docs/STATE.md`.

## Where the project came from (done)
| Phase | What | Result |
|---|---|---|
| M1 | Whole product flow on fake models (upload, preview gate, queue, render, manifest, privacy) | Done 2026-10-19 (DD-12) |
| M3 | Dashboard (React) on the real stack | Done 2026-10-20 (DD-25) |
| M2-local | Real AI on the Admin's Mac: Whisper, Qwen spelling pre-fill, Chatterbox voice, MuseTalk lip sync | Built; first real dashboard run 2026-11-22 |
| Extras | Several name slots, spoken suffix, better name detection, schema check, provider chooser with spend cap, Modal code (parked), output checks BL-14, parallel tests, CI speed-up | Merged up to #70 |

## What comes next (in this order)
| Step | Finish line | What | Who decides | Status |
|---|---|---|---|---|
| R1 | housekeeping | Merge the green PRs; apply the guard on the Mac; delete merged branches | Admin | PRs #56-#62 and #64-#70 merged; guard and branches still open |
| R2 | G1 | Close the pilot gaps: real 10-20 row check of the output checks and the Qwen spellings (C-03, C-06), BL-10, design sign-off (C-08), decide the BL-4 route (C-13) | Admin for the Mac run, the sign-off and C-13 | **now**; the 30-day auto-delete (C-10) is done (#69) |
| R3 | G1 | Clean the doc drift: REQ-001 amended for the bubble label and the name gap, ADR-010 status | Admin yes to the wording | most of it done (#70); the wording waits for the Admin |
| R4 | G1 done | Opus re-audit of C-01 to C-13; then the pilot is called complete | CEO | after R2, R3 |
| R5 | G3 prep (no cloud needed) | Quality gate on the Mac: Q1 and Q2 (Whisper hears the new name, the rest unchanged), Q4 and Q5 (picture unchanged outside the slot, no seam), wired to `LIPSYNC_LOW_QUALITY`. Q3 (SyncNet) only if the Admin approves a new model | Admin (7 open questions in the memo) | design written (`docs/research/quality-gate-design.md`), not built |
| R6 | G3 prep | ADR-014: template analysis moves into the worker | Admin | proposal ready |
| R7 | G2 | Move the AI models to a cloud GPU, demo data only: get Kaggle's written permission, add a GPU (CUDA) path, measure lip sync, speed and first preview (C-20 to C-25) | Admin (provider, lip-sync weights, money) | **waiting for Kaggle's written yes** (DD-59); nothing is being built (`docs/plans/cloud-gpu-worker.md`, #71) |
| R8 | G3 | Licence gate G8 (C-30), spoken disclosure if needed (C-34), deployment, backups, monitoring (C-35), 1,000-row run (C-36), legal sign-off (C-37) | Admin | not started |

## Rules for this roadmap
- One finish line at a time: G1 before G3 prep, G3 prep before G2. The Admin asked for the cloud step (R7) on 2026-12-22, so its planning runs beside R2.
- A step is done only when its checkpoints are PROVEN in `docs/CHECKPOINTS.md`.
- Update the Status column after every step, and the date at the top of `docs/STATE.md`.
