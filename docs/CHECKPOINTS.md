# CHECKPOINTS: proof that we are on track

Owner: the CEO. Created 2026-12-07. Evidence: `docs/reports/REQUIREMENTS-AUDIT-2026-12-07.md` (row IDs in brackets).
Goals and finish lines: `docs/GOAL.md`. Current picture: `docs/STATE.md`.

## Rules
- A checkpoint is **PROVEN** only with a named test or a recorded real run (report in `docs/reports/`). "The code exists" is not proof.
- Status words: **PROVEN** · **PARTLY** (some parts proven, the rest listed) · **OPEN** (work or a decision is missing) · **PARKED** (stopped on purpose) · **UNMEASURED** (a number we have never measured).
- "(stubbed)" means the code is tested with fake models; the real model ran only in a manual Mac run.
- The CEO re-checks this file after every merged PR and every real run, and updates `docs/STATE.md`. At each finish line the CEO asks an Opus or Fable sub-agent to re-audit the whole list (DD-58: audits are done by a strong model).

## G1: Mac pilot (the Admin runs real batches on the Mac)

| # | Checkpoint | Status | Proof / what is missing |
|---|---|---|---|
| C-01 | Upload and validation of video and sheet [R1, AC1-AC4] | PROVEN | tests in the audit, rows R1.1-R1.5 |
| C-02 | Template analysis finds the name slot; manual slot; several slots [R2] | PROVEN (stubbed) | name-detection tests (0 of 252 false positives); real run 2026-11-22 found the slot (0.80) |
| C-03 | Cloned voice, spelling pre-fill (Qwen), spoken-name override, "जी" suffix [R3.1-R3.3] | PARTLY | tests pass (stubbed); voice judged by ear in the real run; **Qwen spellings for every row (BL-11) never checked in a real run** |
| C-04 | Splice only the slot, crossfade, loudness, timing rules [R3.4, R3.5] | PARTLY | timing and splice tested; **no music separation**, so background music under the slot is not kept (Demucs never built) |
| C-05 | Lip sync changes the mouth only [R4.1] | PROVEN (stubbed) | real run judged by eye; no automatic quality score (see C-31) |
| C-06 | Output format, duration and loudness checks (BL-14) [R6.1, Q6, Q7] | PARTLY | tests pass (#49); **#64 follow-ups not merged**; **10-20 real rows on the Mac never checked for false failures** |
| C-07 | Output folder, file names, manifest [R6.2-R6.4] | PROVEN | tests in the audit |
| C-08 | Dashboard: progress, rows, controls, downloads [R7, AC13-AC15] | PARTLY | Playwright and Vitest green; **design sign-off UI-AC1 (W-4) open**; BL-10 stale numbers open; per-row download exists (`RowsTable.tsx:78`), BL-9 needs a real-run look |
| C-09 | Consent, AI label (bubble, as amended), metadata, audit log, encryption, no names in logs, content lock [C1-C6] | PROVEN | tests in the audit |
| C-10 | Auto-delete after 30 days [C5e, AC17] | **OPEN** | `run_retention` exists and is tested, but **nothing ever calls it**: data is never auto-deleted |
| C-11 | Login hardening: session 120 min, login brake before the first migration | OPEN | PRs #59 and #60 green, not merged |
| C-12 | Engineering health: CI green on main, coverage at least 85 % new code, guard hook applied | PARTLY | CI green (#63); guard patch merged (#52) but **applied on the Mac only when the Admin copies it** |
| C-13 | Template analysis works in the route the Admin uses (BL-4, DD-55) | PARTLY | works with `VIDGEN_AI_MODE=local scripts/dev_up.sh` (the real run used it); the Docker app cannot analyse a template in local mode. **Decision open:** accept `dev_up.sh` as the pilot route, or fix it (ADR-014, or options A to C in the native-worker checklist) |

## G2: Cloud render (same batches on a GPU, demo data only)

| # | Checkpoint | Status | Proof / what is missing |
|---|---|---|---|
| C-20 | A GPU provider that works from India within budget | PARKED | Modal parked for budget (DD-53); a payment problem is also recorded in ADR-013. Kaggle is a manual measuring tool only, never a render worker |
| C-21 | Models run on a CUDA GPU (adapters pick a CUDA device) | OPEN | `local_ai/loaders.py:34` picks MPS or CPU only; no CUDA worker image |
| C-22 | Shared storage for a remote worker (S3-compatible adapter) | OPEN | only local disk storage exists |
| C-23 | Lip sync (MuseTalk) runs and is timed on a GPU | UNMEASURED | never run on any GPU; Modal lip sync fails on purpose with `LIPSYNC_UNAVAILABLE` (licence) |
| C-24 | 100 or more videos per hour per GPU | UNMEASURED | never measured |
| C-25 | First preview under 2 minutes on a GPU | UNMEASURED | Mac only: 109 s cold, 45 s warm (10.5 s demo template) |
| C-26 | Cloud mode accepts demo data only (C5) | PROVEN | `test_provider_guard.py`, `test_batch_data_class.py`, `test_setup_c5_demo_only.py` |

## G3: Production (real campaign data)

| # | Checkpoint | Status | Proof / what is missing |
|---|---|---|---|
| C-30 | Licence gate G8: no weight without a commercial licence | OPEN (Admin decision) | face-parse-bisent and S3FD/FAN are in the lip-sync path; plan `docs/plans/g8-licence-gate.md` waits for approval. Demucs is not used by the app, but the G8 plan still lists it: the scope has to be amended when the Admin decides |
| C-31 | Quality gate: the new name is heard in the output (Q1), the rest is unchanged (Q2), lip-sync score (Q3), picture unchanged outside the slot (Q4), no seam (Q5) | OPEN | none built; `LIPSYNC_LOW_QUALITY` is defined but never raised |
| C-32 | Template analysis runs in the worker, not in the web request (ADR-014) | OPEN (Admin decision) | `services/templates.py:157-267` runs speech-to-text inside the request |
| C-33 | The template is streamed per row, not read whole into memory | OPEN | PR #58 green, not merged |
| C-34 | Spoken AI disclosure, if the law needs it [C2a, D12] | OPEN (Admin and counsel) | not built |
| C-35 | Deployment, backups, monitoring | OPEN | not planned yet; CI only, no CD (DD-28) |
| C-36 | A 1,000-row batch rendered end to end | UNMEASURED | largest real-AI batch: 4 rows; largest fake batch: 10 rows |
| C-37 | Legal sign-off by the Admin (consent wording, AI label, data retention) | OPEN (Admin) | |
