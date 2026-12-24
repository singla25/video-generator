# ROADMAP: the order of work

Owner: the CEO. Created 2026-12-07, updated 2026-12-23. Goal: `docs/GOAL.md`. Proof: `docs/CHECKPOINTS.md`. Today: `docs/STATE.md`. Next steps in detail: `docs/PLAN.md`.
Read this file first after a break, then `docs/STATE.md`.

## Where the project came from (done)
| Phase | What | Result |
|---|---|---|
| M1 | Whole product flow on fake models (upload, preview gate, queue, render, manifest, privacy) | Done 2026-10-19 (DD-12) |
| M3 | Dashboard (React) on the real stack | Done 2026-10-20 (DD-25) |
| M2-local | Real AI on the Admin's Mac: Whisper, Qwen spelling pre-fill, Chatterbox voice, MuseTalk lip sync | Built; first real dashboard run 2026-11-22 |
| Extras | Several name slots, spoken suffix, better name detection, schema check, provider chooser with spend cap, Modal code (parked), output checks BL-14, parallel tests, CI speed-up | Merged up to #70 |

| M4-M5 | Audit fixes, faster renders, lip sync fix and a higher-quality option | Merged up to #83 |

## Version 1: really good on the Mac (closed 2026-12-24 with lip sync quality as a known limit)
| Step | What | Who | Status |
|---|---|---|---|
| V1.1 | Land the open work: voices first (#84), MediaPipe faces (#85) | threads, Admin merges | done |
| V1.2 | Test the whole app on the Mac and compare with competitors | two threads | done: both reports written |
| V1.3 | Fix quality: weak mouth movement, unclear names, output checks, memory | threads | fixes merged up to #105; a few names and short-name mouths left |
| V1.4 | Make it showable: README, demo video, licence list, dashboard polish | threads, Admin sign-off | demo video made; licence list and sign-off open |
| V1.5 | Real app: backup and database update | threads | done: database backed up and at 0005 |
| V1.6 | Accept: the 8 points in `docs/GOAL.md` | Admin | closed by the Admin with lip sync as a known limit; see `docs/STATE.md` |

## Version 2: better lip sync, then Kaggle (next)
| Step | What | Status |
|---|---|---|
| V2.0 | Test a stronger online lip sync model (Sync `sync-3`) on an AI-made demo video. Nobody has tried it | not started |
| V2.1 | Settle permission: DD-59 (ask Kaggle first) was set aside for one test only | Admin decides when V2 starts |
| V2.2 | Run the lip sync test notebook (`docs/kaggle/musetalk-t4-test.ipynb`) | not run |
| V2.3 | GPU (CUDA) path in the model loaders; measure speed and first preview | not built |
| V2.4 | A notebook that runs the whole demo with made-up data | not built |

Version 2.0, as read on Sync's pages on 2026-12-24 ([model](https://sync.so/docs/models/lipsync), [pricing](https://sync.so/pricing)): `sync-3` is described as their highest quality model; the cheapest plan is $5 a month plus about $0.13 per second of video, so about $0.27 for the 2 seconds around a name. Check again before paying.
**Online services get no real person's video, voice or name without a new decision by the Admin.**

## Version 3: paid, only if needed
Start only if V1 and V2 cannot meet a real need. Options and prices to re-check are in `docs/plans/cloud-gpu-worker.md`.

## Before any real campaign or client use
Licence gate (C-30), legal sign-off including the AI label (C-37), spoken disclosure if the law needs it (C-34), backups and monitoring (C-35), 1,000-row run (C-36).

## Rules for this roadmap
- One version at a time. No Version 2 work until Version 1 is accepted (planning and reading are fine).
- A step is done only when its checkpoints are PROVEN in `docs/CHECKPOINTS.md`.
- Update the Status column after every step, and the date at the top of `docs/STATE.md`.
