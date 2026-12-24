# CEO agent — Changelog

Newest first. One entry per task.

## 2026-12-24 — Version 1 closed, Version 2 starts with better lip sync
- STATE, ROADMAP and PLAN: Version 1 closed by the Admin with lip sync quality as a known limit; Version 2 starts with an online lip sync test on an AI-made video; Kaggle stays. Docs only, no tests.
- Open: online model not tried; open Version 1 items are still listed in PLAN.

## 2026-12-24 — Status docs after #104, #105 and #98
- STATE, PLAN, CHECKPOINTS, PROGRESS and ROADMAP updated to `main` f384338. Docs only, no tests.
- Open: no one has watched a higher-quality video made after #98.

## 2026-12-22 — Control files brought up to date, PROGRESS.md added (docs only)
- Built from the history of the eight old chats, checked against GitHub. Updated GOAL, PLAN, ROADMAP, CHECKPOINTS and STATE: PRs #56 to #70 are merged; C-10, C-11 and C-33 are now PROVEN.
- New: `docs/PROGRESS.md` (timeline, measured numbers, lessons). The Planner TODO is closed and points to `docs/PLAN.md`.
- Recorded DD-59: the Admin asks Kaggle for written permission before any Kaggle work.
- Tests added: none. Open: the Admin decisions D2 to D9 in `docs/STATE.md`.

## 2026-12-22 — P3 retention (PR #69) and AC4 memory test (PR #68) waiting for merge (docs only)
- P3 30-day auto-delete ([PR #69](https://github.com/singla25/video-generator/pull/69)) and the AC4 100,000-row memory test on the real ingest path ([PR #68](https://github.com/singla25/video-generator/pull/68)) have green CI and wait for Admin merge. Recorded in `docs/plans/CURRENT-PLAN.md` (section 6) and TASK-LOG rows P3 and AC4. Not committed.

## 2026-12-03 — BL-14b CI green on PR #64 (docs only)
- PR #64 CI is green on head e880530 (python 273 s, e2e 217 s, frontend 119 s, whole run about 4 min 33 s), waiting for Admin merge. Recorded in TASK-LOG and CURRENT-PLAN. Not committed.

## 2026-12-03 — BL-14 merged, BL-14b in PR #64 (docs only)
- BL-14 ([PR #49](https://github.com/singla25/video-generator/pull/49)) recorded as merged in `docs/plans/CURRENT-PLAN.md` and TASK-LOG.
- BL-14b follow-ups are in [PR #64](https://github.com/singla25/video-generator/pull/64), waiting for Admin merge. 4 items done. Local: 4215 passed, 6 skipped, 1 failed (root-only test). CI pending. A tool timeout is still reported as a bad video; it is not one of the 4 items.
- Updated `docs/plans/CURRENT-PLAN.md` and TASK-LOG rows BL-14 and BL-14b. Not committed.

## 2026-12-03 — BL-14b follow-ups planned (tests first)
- Added section "Follow-ups after PR 49 (BL-14b)" to `docs/plans/bl14-output-checks.md`: INTERNAL_ERROR for missing ffmpeg/ffprobe, `VIDGEN_OUTPUT_CHECK_MODE` (enforce default, log_only safety valve), `temp_max_age_seconds` 3600 to 86400, silence with no slot regions is not AUDIO_SILENT. No migration, no new dependency. Reviewer: the Optimizer.
- TASK-LOG row BL-14b added (status: tests first). Not committed.

## 2026-11-22 — BL-14 PR #49 open (docs only)
- BL-14 (real output checks AC8/AC9, stale temp cleanup in the worker) is in [PR #49](https://github.com/singla25/video-generator/pull/49), waiting for Admin merge. The QualityChecker port has an additive optional `expected` argument (gate 7, for Admin review). Local: 4165 passed, 5 skipped, 1 environmental failure (root user). CI pending.
- Updated `docs/plans/CURRENT-PLAN.md` and TASK-LOG row BL-14.

## 2026-11-22 — BL-14 plan written
- Wrote `docs/plans/bl14-output-checks.md`: real output quality checker (AC8, AC9), additive QualityChecker port change (flagged for gate 7 review), worker wiring, periodic temp cleanup. No migration, no new dependency. Tests next.

## 2026-11-17 — Render providers plan drafted; backlog recorded
- Drafted `docs/plans/render-providers.md` and ADR-013 amendment A1 (both proposed, not accepted): provider registry (name, kind local / remote function / remote worker, measured-only estimates, C5 data rule, derived setup state, spend cap), chooser at preview approval, one queue per provider, pause at the cap. Remote worker needs G6 (CUDA image), shared storage and a private network. Open questions Q1–Q3 for the Admin.
- TASK-LOG: Admin's backlog order BL-1 … BL-7 recorded, including BL-6 (name detection, last) and BL-7 (lip sync on Modal blocked on licence (a)/(b)).
- Spike P2-S: harness built, GPU runs blocked by Modal ("Please add a payment method to use L4/T4 GPU functions"). Waiting for the Admin's choice A or B.

## 2026-11-16 — TASK-LOG clean-up (done items only)
- Marked 15 stale rows done, each with its evidence (merged PR #10, #11, #12, #14, #17; gate 3; migration 0002 run on 2026-11-12 after the Admin's yes). DD39-B checked against the code and tests first; T15–T16 was a duplicate of the done T15/T16 rows.
- Left open on purpose: F7 (Admin visual sign-off) and G8 (licence gate plan waiting for the Admin).

## 2026-11-13 — Docker and cloud setup, Stage 1 (T1–T3, T6)
- Plan `docs/plans/docker-and-cloud-setup.md` approved with fixes P1–P9; ADR-013 (Modal) drafted as Proposed. New licence point R5: ADR-012 limits two lip-sync weights to "this Mac only", so lip sync on Modal needs an Admin decision.
- T1 tester (sonnet): test tree + red tests; T2 backend-dev: `scripts/setup.py` (stdlib only) + `dev_setup.py hash-password` (Admin grant); T3 backend-dev + frontend-dev: `Dockerfile.backend`, `Dockerfile.frontend`, `frontend/docker/nginx.conf`, `.dockerignore`, compose profile `app` (Admin grants).
- CEO review found and got fixed: installer regenerated encryption keys on overwrite (data loss); Ctrl-D traceback; misleading token message; worker lost Modal tokens when the settings file came only via `VIDGEN_ENV_FILE` (verified with `docker compose config` and demo values); unpinned `uv` in the image.
- T6: full suite 2653 passed; `scripts/setup.py` coverage 99 %; isolated Docker e2e (project `vidgen-t3test`) 2 passed and fully torn down; ruff + mypy --strict clean.
- Guard hook blocked agents in worktrees twice; the Admin fixed `guard.py`. Agents reported the blocks instead of working around them.
- Branches (not pushed): `feat/tester/cloud-setup` (integrated, 600f699), `feat/backend/installer`, `feat/frontend/dashboard-image`. Open: T4 (held for spike P2-S: credit cap + licence choice), T5 README.

## 2026-11-13 — Status report written
- Report `docs/reports/PROJECT-STATUS-2026-11-13.md` (branch `docs/ceo/status-report-2026-11-13`, from origin/main): summary, 18 PRs, DD-1 to DD-40, 35 branches classified, plans and ADRs, architecture snapshot, milestones, last quality numbers (as reported, not re-run), and next-phase backlog B1 to B20 with the Admin decisions waiting.
- Documentation only; no code, tests or migrations touched. Two example id values from the requirement docs were withheld from the report (the grep check forbids them in docs/reports); the rest of the brief was copied as given.
- Open for the Admin: merge PR #18, the branch deletions in B17, and the approvals listed in section 11 of the report.

## 2026-10-31 — PR #9 merged; DD-37 started
- PR #9 (e4b0cee): preview progress, batch controls, queue-depth fix, local autostart files. Database emptied at the Admin's request (backup in .dev/backups, old media moved to .dev/media-*).
- DD-37 built and verified (not merged yet): Running, Completed and Failed pages show real batch lists (`GET /batches?view=`); a "Videos to generate" choice on the last wizard step (All, First 5/10/15, custom; rows beyond the limit become SKIPPED with code NOT_SELECTED); Delete template (refused with 409 TEMPLATE_IN_USE while any batch uses it; removes the template, consent records and stored files); a redesigned New template form with a drop zone and an extension fallback for empty file types. No migration. Checks: backend 2381 passed, Vitest 488, E2E 21 passed. Known: `mypy --strict` reports 8 errors only in local_ai/loaders.py when the optional local-ai packages are installed (CI installs without them).

## 2026-10-30 — M2 local real AI merged (PRs #5, #6, #7)
- PR #5 (bf14a93): local real AI on the Admin's Mac (pilot): faster-whisper, Qwen3-4B spelling pre-fill, Chatterbox voice, MuseTalk lip sync with only a mouth oval replaced, confirm-spelling step and mode badge, stuck-queue sweep, Redis saves to disk, optional local-ai install group with uv.lock, worker-health fix (PR #4 closed as contained).
- DD-32/36: AI label is a small see-through bubble at the bottom-right (48 px at 1080, white ring), band kept as an option. DD-34: 0.25 s real gap after the name (video 0.25 s longer than the template). DD-33: pause setting has no effect when the name fits the slot.
- PR #6 (bde91b3): removed the redundant red adapter test set (DD-35). PR #7 (c3b3055): the see-through bubble.
- Tests on main: 2174 → 2192 passed, 2 skipped (unit + integration, test_worker.py run alone with the dev worker stopped).
- Open: Admin tries local mode from the dashboard; G8 production licence gate (plan docs/plans/g8-licence-gate.md, waiting for approval); CI workflow (ADR-011, approved scope B).

## 2026-10-28 — M2 re-planned Mac-first (DD-30)
- Rewrote `docs/plans/m2-real-ai.md` (Mac-first; G2 done by the spike; defaults D-M2-1..4). Started G1 (licence audit, see ADR-010) and G3.
- W-1 (GPU) no longer blocks; new W-5 (Admin reviews the 3 spike videos; later resolved when the Admin reviewed the pilot videos, TASK-LOG row M2-local).
- Files: `docs/plans/m2-real-ai.md`, `DELEGATED-DECISIONS.md`, `TASK-LOG.md`. This entry was on the unmerged branch `feat/m2-mac-first` and was rescued into main on 2026-11-16.

## 2026-10-27 — M2 Mac feasibility spike (branch spike/m2-mac-feasibility)
- Merged feat/dev-migration-prompt (dev_up.sh asks y/N before migrations); suite 1750 pass.
- Spike S1–S6: whisper ✅, IndicXlit ❌ (fairseq vs Py3.11), Chatterbox ✅, Demucs ✅, MuseTalk ✅ (patched landmarks), real sample ✅ (3 local videos, 158–189 s each, 16–18 GB peak). Results: backend/spikes/m2_mac/RESULTS.md.
- Open: Admin quality review of the 3 videos; AI-label band looks ~9 % of height (spec ≥10 %, spike only); G1 licence check for face-alignment + face-parse weights.

## 2026-10-19/20 — M1 complete (gate 3) and M3 dashboard merged, under delegated authority
- Gate 3 (`49f0767`): API, DB, auth, batches, worker, pipeline; 1611 → 1745 Python tests.
- M3 (`4979db0`): React/TS/Vite/Tailwind 4 dashboard; Vitest 207/207, Playwright 48/48, axe 0 serious; API now under `/api` (server wrapper); new endpoints: inspect-sheet, failure_code filter, per-row retry, template video + HTTP Range.
- Decisions DD-1…DD-25 in `DELEGATED-DECISIONS.md`; waiting for the Admin: W-1 GPU budget, W-2 real samples on GPU, W-3 drop 2 leftover test DBs, W-4 UI visual sign-off.
- Process: per-session throwaway test DBs (DD-20); `git commit --only` rule for agents sharing one index.

## 2026-10-19 — Slices A + B reviewed (T3–T8, T7b); gate 2 prepared
- Reviewed T3/T4 (domain) and T5–T8 (sheets, probe, storage, cipher, FFmpeg engine, label). Fix rounds: accented names (D9), invisible joiners twice, filter-name-coupled tests, 4 tester defects (T7b).
- Decisions recorded: D-1…D-12 (label style, M1 extension, libraqm). ADR-001 now documents the macOS libraqm setup (symlinks into /usr/local/lib; DYLD vars are stripped by SIP).
- Committed the Admin's fonts (08c247d) at the Admin's request. Visually verified the Devanagari label.
- Process lessons: commit CEO docs before handing the shared folder to an agent; explicit `git add` paths in every brief; scan for invisible/bidi characters on every review.

## 2026-10-18 — M1 discovery, plan, T1 + T2 review
- Phase 1–2 for REQ-001: requirement tree (`docs/requirements/REQ-001-requirement-tree.md`, D1–D17), ADR-001…008.
- Phase 3: plan `docs/plans/m1-batch-pipeline.md` approved, with addenda A (T1 gaps), B (test-tree open issues), C (CEO clarifications). Added the `regex` dependency (Admin approved).
- Reviewed T1 (test tree, 374 cases) and T2 (tooling + skeleton; one fix round). Recorded a guard-scope incident (formatter touched `.claude/`, reverted, verified identical).
- Known process limits: the guard blocks agent worktrees under `.claude/worktrees/`, so tasks run sequentially.

## 2026-10-18 — SETUP
- Agent created.

## 2026-12-23 — Version 1, 2 and 3 plan
- GOAL, ROADMAP, PLAN, STATE, CHECKPOINTS and PROGRESS now follow the Admin's three versions, checked against `main` (dbeab43) and open PRs #84, #85. Docs only, no tests.
- Open: the Mac test and competitor findings are not in PLAN yet.

## 2026-12-23 — Status and plan after #84 to #93
- PLAN now maps the Mac test and competitor findings to what is merged and what is left; STATE, ROADMAP, PROGRESS and CHECKPOINTS updated to `main` adc6f70. Docs only, no tests.
- Open: combined `main` not run on the Mac; #94, #95, #96 conflict and wait for a Mac check.

## 2026-12-23 — Status and plan after #94 to #102
- PLAN, STATE, ROADMAP, CHECKPOINTS and PROGRESS updated to `main` 3e796b9. Docs only, no tests. The 20-name run figures come from the Mac test work; this update did not repeat them.
- Open: #98 waits for the Admin; run report for the 20-name run not yet written.
