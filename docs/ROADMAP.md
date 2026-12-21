# ROADMAP: the order of work

Owner: the CEO. Created 2026-12-07. Goal: `docs/GOAL.md`. Proof: `docs/CHECKPOINTS.md`. Today: `docs/STATE.md`. Next steps in detail: `docs/PLAN.md`.
Read this file first after a break, then `docs/STATE.md`.

## Where the project came from (done)
| Phase | What | Result |
|---|---|---|
| M1 | Whole product flow on fake models (upload, preview gate, queue, render, manifest, privacy) | Done 2026-10-19 (DD-12) |
| M3 | Dashboard (React) on the real stack | Done 2026-10-20 (DD-25) |
| M2-local | Real AI on the Admin's Mac: Whisper, Qwen spelling pre-fill, Chatterbox voice, MuseTalk lip sync | Built; first real dashboard run 2026-11-22 |
| Extras | Several name slots, spoken suffix, better name detection, schema check, provider chooser with spend cap, Modal code (parked), output checks BL-14, parallel tests, CI speed-up | Merged up to #63 |

## What comes next (in this order)
| Step | Finish line | What | Who decides | Status |
|---|---|---|---|---|
| R1 | housekeeping | Merge the green PRs #56-#62 and #64; apply the guard on the Mac; delete merged branches | Admin | waiting |
| R2 | G1 | Close the pilot gaps: schedule the 30-day auto-delete (C-10), real 10-20 row check of BL-14 and the Qwen spellings (C-03, C-06), BL-10, design sign-off (C-08), decide the BL-4 route (C-13) | CEO, Admin for the Mac run and the sign-off | next |
| R3 | G1 | Clean the doc drift (18 items in the audit): CURRENT-PLAN becomes a pointer to STATE, TASK-LOG statuses, REQ-001 amended for the bubble label and the name gap, ADR-010 status | CEO (ADR and REQ wording: Admin yes) | next |
| R4 | G1 done | Opus re-audit of C-01 to C-13; then the pilot is called complete | CEO | after R2, R3 |
| R5 | G3 prep (no cloud needed) | Quality gate on the Mac: Q1 and Q2 (Whisper hears the new name, the rest unchanged), Q4 and Q5 (picture unchanged outside the slot, no seam), wired to `LIPSYNC_LOW_QUALITY`. Q3 (SyncNet) only if the Admin approves a new model | CEO decides the design (Opus); Admin for any new model | planned |
| R6 | G3 prep | ADR-014: template analysis moves into the worker | Admin | proposal ready |
| R7 | G2 | Choose a GPU provider that works from India within budget; then a CUDA device path, S3-compatible storage, and measured throughput and first preview (C-20 to C-25) | Admin (money), CEO (design) | parked until the Admin picks a provider |
| R8 | G3 | Licence gate G8 (C-30), spoken disclosure if needed (C-34), deployment, backups, monitoring (C-35), 1,000-row run (C-36), legal sign-off (C-37) | Admin | not started |

## Rules for this roadmap
- One finish line at a time: G1 before G3 prep, G3 prep before G2. The cloud only makes sense after the pilot is proven.
- A step is done only when its checkpoints are PROVEN in `docs/CHECKPOINTS.md`.
- Update the Status column after every step, and the date at the top of `docs/STATE.md`.
