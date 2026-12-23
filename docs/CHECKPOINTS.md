# CHECKPOINTS: proof that we are on track

Owner: the CEO. Created 2026-12-07, updated 2026-12-23. Evidence: `docs/reports/REQUIREMENTS-AUDIT-2026-12-07.md` (row IDs in brackets).
Goals and finish lines: `docs/GOAL.md`. Current picture: `docs/STATE.md`.

## Rules
- A checkpoint is **PROVEN** only with a named test or a recorded real run (report in `docs/reports/`). "The code exists" is not proof.
- Status words: **PROVEN** · **PARTLY** (some parts proven, the rest listed) · **OPEN** (work or a decision is missing) · **PARKED** (stopped on purpose) · **UNMEASURED** (a number we have never measured).
- "(stubbed)" means the code is tested with fake models; the real model ran only in a manual Mac run.
- The CEO re-checks this file after every merged PR and every real run, and updates `docs/STATE.md`. At each finish line the CEO asks an Opus or Fable sub-agent to re-audit the whole list (DD-58: audits are done by a strong model).

Versions (`docs/GOAL.md`): V1 uses the G1 list below plus C-31. V2 uses the G2 list. The G3 list applies before any real campaign or client use.

## G1: Mac pilot (the Admin runs real batches on the Mac)

| # | Checkpoint | Status | Proof / what is missing |
|---|---|---|---|
| C-01 | Upload and validation of video and sheet [R1, AC1-AC4] | PROVEN | tests in the audit, rows R1.1-R1.5; 100,000 rows on the real path peak at 13.1 MB (`test_sheet_scale.py`, #68). Names may use only ASCII and Devanagari letters; other scripts are rejected (Admin may change this) |
| C-02 | Template analysis finds the name slot; manual slot; several slots [R2] | PROVEN (stubbed) | name-detection tests (0 of 252 false positives); real run 2026-11-22 found the slot (0.80) |
| C-03 | Cloned voice, spelling pre-fill (Qwen), spoken-name override, "जी" suffix [R3.1-R3.3] | PARTLY | tests pass (stubbed); 20-name Mac run judged by tools, not by ear; known faults: "Stuti" spelling, "Fatima" and "S. K." onsets; run report not yet in `docs/reports/` |
| C-04 | Splice only the slot, crossfade, loudness, timing rules [R3.4, R3.5] | PARTLY | timing and splice tested; **no music separation**, so background music under the slot is not kept (Demucs never built) |
| C-05 | Lip sync changes the mouth only [R4.1] | PROVEN (stubbed) | real run judged by eye; no automatic quality score (see C-31) |
| C-06 | Output format, duration and loudness checks (BL-14) [R6.1, Q6, Q7] | PARTLY | tests pass (#49, #64, #90, #94); 20 of 20 passed in `enforce` mode on the Mac at 0d641e4; run report not yet in `docs/reports/` |
| C-07 | Output folder, file names, manifest [R6.2-R6.4] | PROVEN | tests in the audit |
| C-08 | Dashboard: progress, rows, controls, downloads [R7, AC13-AC15] | PARTLY | Playwright and Vitest green; **design sign-off UI-AC1 (W-4) open**; BL-10 stale numbers open; per-row download exists (`RowsTable.tsx:78`), BL-9 needs a real-run look |
| C-09 | Consent, AI mark (metadata only since DD-60), metadata, audit log, encryption, no names in logs, content lock [C1-C6] | PROVEN | tests in the audit |
| C-10 | Auto-delete after 30 days [C5e, AC17] | PROVEN | the worker runs it every hour (#69): `test_retention_schedule.py`, `test_retention_wiring.py`. Not yet observed in a real Mac run |
| C-11 | Login hardening: session 120 min, login brake before the first migration | PROVEN | #59 and #60: `test_session_lifetime.py`, `test_login_brake_empty_database.py`. Logging out does not revoke a copied cookie |
| C-12 | Engineering health: CI green on main, coverage at least 85 % new code, guard hook applied | PARTLY | CI green on bfad05d (#70); coverage 97 % at the last baseline; **the hardened guard is in `docs/patches/` but not applied**; branch protection is off |
| C-13 | Template analysis works in the route the Admin uses (BL-4, DD-55) | PARTLY | works with `VIDGEN_AI_MODE=local scripts/dev_up.sh` (the real run used it); the Docker app cannot analyse a template in local mode. **Decision open:** accept `dev_up.sh` as the pilot route, or fix it (ADR-014, or options A to C in the native-worker checklist) |

## G2: Cloud render (same batches on a GPU, demo data only)

| # | Checkpoint | Status | Proof / what is missing |
|---|---|---|---|
| C-20 | A GPU provider that works from India within budget | OPEN (waits for Kaggle) | Modal parked (DD-53). Kaggle's quoted terms may not allow this use, so the Admin is asking for written permission first (DD-59). Renting a GPU is not approved. Plan: `docs/plans/cloud-gpu-worker.md` (#71) |
| C-21 | Models run on a CUDA GPU (adapters pick a CUDA device) | OPEN | `local_ai/loaders.py:34` picks MPS or CPU only; no CUDA worker image |
| C-22 | Shared storage for a remote worker (S3-compatible adapter) | OPEN | only local disk storage exists |
| C-23 | Lip sync (MuseTalk) runs and is timed on a GPU | UNMEASURED | never run on any GPU. DD-31 and ADR-012 keep the face-parsing and face-detection weights on the Admin's Mac, so any GPU test needs the Admin's yes or replacement weights |
| C-24 | 100 or more videos per hour per GPU | UNMEASURED | never measured |
| C-25 | First preview under 2 minutes on a GPU | UNMEASURED | Mac only: 109 s cold, 45 s warm (10.5 s demo template) |
| C-26 | Cloud mode accepts demo data only (C5) | PROVEN | `test_provider_guard.py`, `test_batch_data_class.py`, `test_setup_c5_demo_only.py` |

## G3: Production (real campaign data)

| # | Checkpoint | Status | Proof / what is missing |
|---|---|---|---|
| C-30 | Licence gate G8: no weight without a commercial licence | PARTLY | MuseTalk now finds faces with MediaPipe (#85); the MediaPipe model licence is unconfirmed, ADR-012 is not updated, and the higher-quality option still uses non-commercial InsightFace models |
| C-31 | Quality gate: the new name is heard in the output (Q1), the rest is unchanged (Q2), lip-sync score (Q3), picture unchanged outside the slot (Q4), no seam (Q5) | OPEN | design for Q1, Q2, Q4 and Q5 written (`docs/research/quality-gate-design.md`), none built; `LIPSYNC_LOW_QUALITY` is defined but never raised |
| C-32 | Template analysis runs in the worker, not in the web request (ADR-014) | OPEN (Admin decision) | `services/templates.py:157-267` runs speech-to-text inside the request |
| C-33 | The template is streamed per row, not read whole into memory | PROVEN | #58: `test_render_row_streams_template.py` |
| C-34 | Spoken AI disclosure, if the law needs it [C2a, D12] | OPEN (Admin and counsel) | not built |
| C-35 | Deployment, backups, monitoring | OPEN | not planned yet; CI only, no CD (DD-28) |
| C-36 | A 1,000-row batch rendered end to end | UNMEASURED | largest real-AI batch: 4 rows; largest fake batch: 10 rows |
| C-37 | Legal sign-off by the Admin (consent wording, AI label, data retention) | OPEN (Admin) | |
