# Requirements audit (2026-12-07)

Read-only audit made for the CEO by an Opus sub-agent (DD-58) on `origin/main` at 757aa95. It is the evidence behind `docs/CHECKPOINTS.md` and `docs/STATE.md`. Not re-run: test counts and coverage are quoted from `docs/agents/tester/COVERAGE.md` and OPTIMIZATION-ROUND-6. The CEO re-checked the top two gaps in the code (retention never scheduled; LIPSYNC_LOW_QUALITY never raised).

Status key: DONE-TESTED (a named test exercises it) · DONE-CODE-ONLY · PARTIAL · NOT-BUILT · PARKED · UNVERIFIED.

## 1. Requirement table

### Functional (R1-R8)

| ID | Requirement (short) | Status | Evidence | Note |
|---|---|---|---|---|
| R1.1 | Video MP4/MOV, H.264/5, size/length limits, ffprobe type check | DONE-TESTED | tests/integration/ingest/test_video_probe.py, tests/integration/api/test_templates.py; tests/unit/meta/test_nginx_config.py (520m limit, PR #46) | |
| R1.2 | .xlsx + .csv, headers case-insensitive and trimmed | DONE-TESTED | backend/vidgen/domain/headers.py; tests/unit/domain/test_headers.py, tests/integration/ingest/test_sheet_reader.py | |
| R1.3 | Column mapping Name / ID / optional Spoken name | DONE-TESTED | tests/integration/api/test_batches_create.py, test_inspect_sheet.py | |
| R1.4 | Row checks: empty, duplicate ID, >40 graphemes, bad chars | DONE-TESTED | backend/vidgen/domain/validation.py; tests/unit/domain/test_row_validation.py | |
| R1.5 | Invalid rows SKIPPED, never rendered | DONE-TESTED | tests/integration/api/test_batches_create.py, tests/unit/domain/test_count_invariants.py | |
| R2.1 | STT with word timestamps, locate the name slot | DONE-TESTED (stubbed model) | backend/vidgen/infrastructure/local_ai/stt.py:15, domain/name_match.py, domain/name_sounds.py; tests/unit/name_detection/* (0/252 false positives), tests/unit/ai_local/test_name_slot.py | Real Whisper only in manual runs (FIRST-DASHBOARD-RUN: slot found, conf 0.80). Runs inside the HTTP request (see NFR-1) |
| R2.2 | OCR of on-screen text | NOT-BUILT (out of scope) | backend/vidgen/ports/interfaces.py:72 `TextDetector` port only | Out of scope per REQ-001 tree |
| R2.3 | Reusable template profile | DONE-TESTED | tests/integration/api/test_template_profile.py | |
| R2.4 | Manual slot marking (API + timeline UI) | DONE-TESTED | frontend/src/pages/wizard/SlotEditor.tsx; test_template_profile.py; Playwright main flow (COVERAGE.md:157) | |
| R2-x | Several name slots per template (DD-40) | DONE-TESTED | tests/integration/worker/test_render_row_multi_slot.py, tests/integration/api/test_template_extra_slots.py | Extension beyond REQ |
| R3.1 | Cloned voice of the speaker | DONE-TESTED (stubbed model) | backend/vidgen/infrastructure/local_ai/tts.py:67 (Chatterbox); tests/unit/ai_local/test_adapters.py, test_tts_trim_and_release.py | Quality judged only by ear on the Mac (DD-33, first dashboard run) |
| R3.2 | Transliteration; Spoken name override | DONE-TESTED | Qwen pre-fill local_ai/transliterate.py:36; BL-11 (#39) tests/integration/worker/test_spellings_end_to_end.py, tests/unit/services/test_spelling_filler.py, tests/integration/api/test_confirm_spelling.py | Uses Qwen3-4B, not IndicXlit (ADR-010); about 45-55 % exact, human confirmation is the safety net. `PRONUNCIATION_UNCERTAIN` not built |
| R3.3 | Full name, titles kept, ID never spoken | DONE-TESTED | tests/unit/services/test_spoken_text.py:41; tests/integration/worker/test_render_row.py | |
| R3.3s | Spoken suffix "जी" (DD-39, BL-12) | DONE-TESTED | tests/integration/worker/test_render_row_spoken_suffix.py, tests/unit/api/test_system_status_spoken_suffix.py | Global only, no per-template switch |
| R3.4 | Splice only the slot, 20-50 ms crossfade, loudness ±1 LU | DONE-TESTED | settings.py:57,61; tests/integration/ffmpeg/test_audio_splice.py; infrastructure/ffmpeg/quality.py:98-115 + test_output_quality_expected.py (BL-14) | |
| R3.5 | Time-stretch ±15 %, pause, extension ≤1.5 s, NAME_TOO_LONG_TO_SPEAK; music continuous | PARTIAL | domain/timing.py; tests/unit/domain/test_timing_plan.py; ffmpeg/graph.py:60 (`atempo`) | Timing math tested. No vocal/music separation anywhere (`grep -i demucs\|separat backend/vidgen` empty); g8 plan line 47 says the music bed is not preserved under the slot. No rubberband |
| R4.1 | Lip sync of the mouth region only | DONE-TESTED (stubbed model) | local_ai/lipsync.py, compositing.py:60; tests/unit/ai_local/test_musetalk_model.py, test_compositing_fidelity.py, test_mid_slot_adapter.py | MPS or CPU only (local_ai/loaders.py:34), no CUDA path |
| R4.2 | Keep identity, 60 fps, no seam, 3-5 frame blend | PARTIAL | musetalk_support.py:27,132 (25 fps model, back to native fps); compositing.py feathered mouth mask | Spatial feather only; no temporal 3-5 frame blend found; no seam metric in the pipeline |
| R4.3 | Low lip-sync quality → LIPSYNC_LOW_QUALITY | NOT-BUILT | Code defined in domain/codes.py:18; no production code raises it (grep backend: codes.py only); tests inject it via fakes (test_render_row.py:235) | No lip-sync quality measure exists |
| R5 | TextRenderer port only | DONE-CODE-ONLY (by design) | ports/interfaces.py:80 | Implementation out of scope |
| R6.1 | Same res/fps/codecs, duration = template + delta ±50 ms | DONE-TESTED | tests/integration/ffmpeg/test_output_format.py, test_name_gap_output.py; worker/quality_wiring.py:19-28 + tests/unit/worker/test_quality_wiring.py (BL-14, #49) | Real check runs only in local/modal mode; false-fail rate on real models unmeasured (OPT-6 rank 1) |
| R6.2 | Folder default/custom, -2 suffix, never overwrite, traversal rejected | DONE-TESTED | tests/unit/domain/test_folder_names.py | DD-4 on-disk check |
| R6.3 | `<ID>.mp4`, unsafe chars → `_` | DONE-TESTED | tests/unit/domain/test_file_names.py | |
| R6.4 | manifest.csv one line per row | DONE-TESTED | tests/unit/services/test_manifest.py, tests/integration/worker/test_completion.py | |
| R7.1-7.3 | KPI cards, live progress + ETA, failure breakdown | DONE-TESTED | tests/integration/api/test_batches_status.py; Playwright 48/48 (COVERAGE.md:197) | BL-10 stale numbers after login still open |
| R7.4 | Rows table: search/filter, chip, preview, download, retry | DONE-TESTED | frontend/src/components/RowsTable.tsx:58-90; api/routes_batch_files.py:21; tests/frontend/unit/rows-table.test.tsx, tests/integration/api/test_row_retry.py | Conflicts with BL-9 ("only ZIP"), see Doc drift |
| R7.5-7.6 | History; charts over time, avg render time, success rate | DONE-TESTED | tests/integration/api/test_batches_status.py, test_batch_views.py | |
| R7.7 | Pause/resume/cancel/retry failed/ZIP/failures CSV | DONE-TESTED | tests/integration/api/test_batches_control.py, test_batches_downloads.py | |
| R8 | Fixed failure codes with plain messages | PARTIAL | domain/codes.py:8-66; tests/unit/domain/test_codes.py | `TEXT_TOO_LONG`, `TEXT_RENDER_FAILED` (R5, out of scope) and `PRONUNCIATION_UNCERTAIN` absent; `LIPSYNC_LOW_QUALITY` never raised |
| Flow | Preview row 1 approved before start, audited | DONE-TESTED | tests/integration/api/test_batches_start.py, tests/integration/worker/test_preview_job.py | |

### Compliance (C1-C6)

| ID | Requirement (short) | Status | Evidence | Note |
|---|---|---|---|---|
| C1 | Consent file + tick, else CONSENT_MISSING | DONE-TESTED | tests/integration/api/test_templates.py, tests/integration/worker/test_render_row.py | |
| C2 | "AI-Generated / एआई-जनित" label, top ≥10 %, every frame | DONE-TESTED (as amended) | settings.py:72 `label_style="bubble"`; tests/integration/ffmpeg/test_label_bubble_overlay.py:82-124, test_label_overlay.py:73 | Default is a small bottom-right "AI" bubble (DD-32/36, Admin accepted). The ECI rule in REQ §5 (top ≥10 %) is met only with `label_style=band` |
| C2a | Configurable spoken (audio) disclosure (D12, M2) | NOT-BUILT | `grep -i disclosure backend/vidgen` finds only the label port | |
| C3 | MP4 metadata: creator, date, batch ID | DONE-TESTED | tests/integration/ffmpeg/test_metadata.py; e2e test_synthetic_batch_e2e.py | |
| C3w | Optional invisible watermark | UNVERIFIED | No code mentions watermark/Perth; Chatterbox may add it by library default | |
| C4 | Audit log (uploads, approvals, generations) | DONE-TESTED | tests/integration/api/test_audit.py | No separate audit retention setting |
| C5a | Names/IDs encrypted at rest | DONE-TESTED | tests/integration/db/test_repositories.py, tests/unit/infra/test_cipher.py | |
| C5b | Never in logs | DONE-TESTED | tests/unit/infra/test_access_log_privacy.py, test_logging.py | |
| C5c | Single admin login | DONE-TESTED | tests/integration/api/test_auth.py, test_login_persistence.py | Session 480 min, no revocation (settings.py:100; PR #59 open); login brake off on empty DB (DD-44; PR #60 open) |
| C5d | Delete a batch on demand | DONE-TESTED | tests/integration/api/test_batches_delete_retention.py; tests/e2e/test_synthetic_batch_e2e.py:216 | |
| C5e | Auto-delete after N days (default 30) | PARTIAL | services/batch_retention.py:45 tested via test_batches_delete_retention.py:37 | **Never scheduled**: no caller of `run_retention` outside tests (worker/runner.py:243-245 schedules only requeue and temp cleanup). Data is never auto-deleted |
| C5f | No voter data to third parties | DONE-TESTED | tests/integration/api/test_batch_data_class.py, tests/integration/worker/test_provider_guard.py, tests/unit/meta/test_setup_c5_demo_only.py | Modal is demo-only (ADR-013 6a) |
| C5g | samples/ git-ignored | DONE-CODE-ONLY | .gitignore:17 | No test asserts it |
| C6 | Content lock: only the slot can change | DONE-TESTED | tests/unit/domain/test_content_lock.py, tests/integration/worker/test_render_row.py | |

### Non-functional and constraints

| ID | Requirement (short) | Status | Evidence | Note |
|---|---|---|---|---|
| NFR-1 | Rendering never in a web request | PARTIAL | Rows/previews go through the queue (worker/actors.py). Template STT runs in the request and DB transaction: services/templates.py:157-267 | ADR-014 proposes moving it; not accepted |
| NFR-2 | 1 auto retry for crash/timeout/storage only | DONE-TESTED | domain/codes.py `_RETRYABLE`; tests/unit/domain/test_retry_policy.py; tests/e2e/test_synthetic_batch_e2e.py:195 | |
| NFR-3 | Idempotent rows, no duplicate files | DONE-TESTED | tests/integration/worker/test_render_row.py, test_row_states.py | |
| NFR-4 | Stream video, never whole file in RAM | PARTIAL | ZIP streamed (test_batches_downloads.py); services/render_row.py:238-239 `template.write_bytes(source.read())` reads the whole template per row | OPT-6 rank 3, not started |
| NFR-5 | Temp files cleaned on success and failure | DONE-TESTED | worker/runner.py:245; tests/integration/storage/test_stale_temp.py | |
| NFR-6 | Upload validation < 3 s | DONE-TESTED | tests/integration/ingest/test_sheet_scale.py:46, tests/integration/api/test_batches_extra.py:132 | Sheet only; video probe time not asserted |
| NFR-7 | First preview < 2 min (GPU) | UNVERIFIED | Never measured on a GPU | See section 2 |
| NFR-8 | ≥ 100 videos/h on 1 GPU worker | UNVERIFIED | Never measured | See section 2 |
| NFR-9 | 1-1,000 rows; designed for 100k+ | DONE-TESTED (validation) | test_sheet_scale.py (100k, tracemalloc); 1,000-row UI paging (COVERAGE.md:123) | No batch larger than 10 rows ever rendered |
| NFR-10 | Scales by adding workers | PARTIAL | tests/integration/worker/test_two_workers_two_queues.py (in-memory StubBroker) | No real second process; storage is local disk only (infrastructure/storage/local.py), no S3 adapter |
| NFR-11 | Dev mode end to end on CPU with fakes | DONE-TESTED | tests/e2e/test_synthetic_batch_e2e.py:130 | |
| NFR-12 | Real renders on CUDA cloud GPU | NOT-BUILT | local_ai/loaders.py:34 picks mps or cpu; no CUDA worker image | Modal path PARKED |
| NFR-13 | Structured logs, per-stage timings, queue-depth metric | DONE-TESTED | services/render_row.py:238-265; api/routes_system.py:21; tests/unit/infra/test_redis_stage_reporter.py, test_queue_depth_redis_broker.py | |
| NFR-14 | Coverage ≥85 %, 100 % pipeline logic | PARTIAL | COVERAGE.md: backend 97-98 %, domain/render_row 100 % | local_ai/compositing.py 30 %, fidelity.py 47 % (OPT-6 rank 10). Not re-measured here |
| NFR-15 | Uploads type/size checked; no secrets in code | DONE-TESTED | AC1 tests; tests/unit/meta/test_repo_hygiene.py | |
| K-1 | Python 3.11 | DONE-CODE-ONLY | .python-version = 3.11 | |
| K-2 | Commercial-use licences verified for every weight | NOT-BUILT | ADR-012; docs/plans/g8-licence-gate.md "Draft, waiting for Admin approval" | face-parse-bisent and S3FD/FAN are in the MuseTalk path; Demucs not used |
| K-3 | Frontend matches the TrustVest reference | PARTIAL | Playwright + axe green (COVERAGE.md:193-212) | UI-AC1 Admin sign-off open (W-4, TASK-LOG F7) |
| K-4 | CI on every PR | DONE-TESTED | .github/workflows/ci.yml; tests/unit/meta/test_ci_workflow.py | |

### Output quality gate (REQ §8, Q1-Q9)

| ID | Check | Status | Evidence | Note |
|---|---|---|---|---|
| Q1 | STT on output finds the new name, old name gone | NOT-BUILT | domain/quality.py:9-19 has no transcript issue | |
| Q2 | Rest of the transcript unchanged | NOT-BUILT | same | |
| Q3 | SyncNet LSE-C/D, A/V offset | NOT-BUILT | no SyncNet anywhere | |
| Q4 | SSIM ≥ 0.98 outside the slot | NOT-BUILT (in pipeline) | local_ai/fidelity.py imported only by backend/scripts/local_ai_smoke.py | Manual smoke metric only |
| Q5 | No seam spike at boundaries | NOT-BUILT | | |
| Q6 | Loudness ±1 LU, no peak > −1 dBFS, no clicks | PARTIAL | ffmpeg/quality.py:98-115 (loudness, silence) | No peak or click check (`grep dBFS` empty) |
| Q7 | Format preserved | DONE-TESTED | test_output_quality_formats.py, test_output_quality_broken.py | |
| Q8 | Label present | DONE-TESTED | test_label_bubble_overlay.py | As amended (bubble) |
| Q9 | Manifest statuses add up | DONE-TESTED | test_manifest.py, test_count_invariants.py | |

### M1 acceptance criteria (docs/plans/m1-batch-pipeline.md:10-28)

| ID | Short | Status | Evidence | Note |
|---|---|---|---|---|
| AC1 | Video upload | DONE-TESTED | test_video_probe.py, test_templates.py | |
| AC2 | Sheet upload + mapping | DONE-TESTED | test_sheet_reader.py, test_batches_create.py | |
| AC3 | Row validation | DONE-TESTED | test_row_validation.py | |
| AC4 | 1k rows < 3 s, 100k streamed | DONE-TESTED | test_sheet_scale.py | |
| AC5 | Consent gate | DONE-TESTED | test_templates.py, test_render_row.py | |
| AC6 | Template profile | DONE-TESTED | test_template_profile.py | |
| AC7 | Preview gate | DONE-TESTED | test_batches_start.py, test_preview_job.py | |
| AC8 | Output format | DONE-TESTED | test_output_format.py, test_quality_wiring.py | |
| AC9 | Audio splice | DONE-TESTED | test_audio_splice.py, test_timing_plan.py | |
| AC10 | Label + metadata | DONE-TESTED | test_label_overlay.py, test_metadata.py, test_label_bubble_overlay.py | Default label changed by DD-32 |
| AC11 | Folder & files | DONE-TESTED | test_folder_names.py, test_file_names.py, test_completion.py | |
| AC12 | Queue reliability | DONE-TESTED | test_render_row.py, test_row_states.py, test_worker.py, e2e crash test | |
| AC13 | Batch control | DONE-TESTED | test_batches_control.py | |
| AC14 | Status & analytics | DONE-TESTED | test_batches_status.py | |
| AC15 | Downloads | DONE-TESTED | test_batches_downloads.py, test_video_range.py | Range requests added (DD-19) |
| AC16 | Auth, CSRF, rate limit | DONE-TESTED | test_auth.py, test_login_persistence.py | Brake off on empty DB (DD-44) |
| AC17 | Privacy: encryption, logs, delete, retention | PARTIAL | test_repositories.py, test_access_log_privacy.py, test_batches_delete_retention.py | Retention job logic tested but never scheduled (C5e) |
| AC18 | Content lock | DONE-TESTED | test_content_lock.py | |
| AC19 | Lint, types, coverage | DONE-TESTED | tests/unit/meta/test_architecture.py; CI | Real-model files below 85 % (NFR-14) |

### Milestones and gates

| ID | Short | Status | Evidence | Note |
|---|---|---|---|---|
| M1 | Product flow on fake models | DONE-TESTED | DD-12 gate; AC table above | Except AC17 retention scheduling |
| M2 | Real AI + quality gate | PARTIAL | Local adapters merged (PR #5); m2-real-ai.md AC5-AC9 | Built: STT, Qwen pre-fill, Chatterbox, MuseTalk (Mac MPS). Missing: Q1-Q6 gate (only format/duration/loudness), separation/`VocalSeparator`, spoken disclosure, `PRONUNCIATION_UNCERTAIN`, measured per-template pause, throughput report on the 26 s sample, CUDA |
| M2-local | Real AI on the Admin's Mac (pilot) | DONE-TESTED (stubbed) + manual run | tests/unit/ai_local/*; FIRST-DASHBOARD-RUN-2026-11-22 | Docker app cannot analyse in local mode (BL-4, DD-55): NOT-BUILT |
| M3 | Dashboard | DONE-TESTED | DD-25; Playwright 48/48, Vitest | UI-AC1 sign-off open |
| G8 | Production licence gate | NOT-BUILT | g8-licence-gate.md:3 "Draft, waiting for Admin approval" | Blocks any production run (DD-31) |
| Cloud | Modal adapters, providers, spend cap | PARKED | tests/unit/modal_ai/*, tests/unit/modal_mode/* (fake client only); render providers tests/integration/api/test_providers_chooser.py | Never run live; lip sync on Modal fails with LIPSYNC_UNAVAILABLE |
| BL-14 | Real output checks | DONE-TESTED | PR #49 (381ac57); test_output_quality_*.py | 10-20 real-row false-fail check not done |
| BL-9 | Per-row download | UNVERIFIED | Code and tests exist (RowsTable.tsx:78) yet listed as backlog | See Doc drift |
| BL-10 | Overview stale numbers | NOT-BUILT | TASK-LOG:95 backlog | |

## 2. Targets never measured

| Target | Source | What is known |
|---|---|---|
| ≥ 100 videos/hour on 1 GPU worker, ~30 s template | REQ §6, tree NFR | Never measured on any GPU. Mac spike: ~160 s/video on the 26 s sample (≈ 22/h), estimated ≈ 50-60 s after landmark caching (m2-real-ai.md). First dashboard run: rows 14.7-16.8 s on a **10.5 s** demo template (≈ 220/h, one row 85 s under swap) – not comparable to the 30 s target. Kaggle T4: only Chatterbox (4.24 s warm for 3.84 s audio) and Whisper (< 1 s) measured; **MuseTalk, the dominant cost, never measured on a GPU** |
| First preview < 2 min on GPU | REQ §6 | Never on GPU. Mac, 10.5 s demo template: 109 s cold (lip sync 72 s), 45 s warm. Not measured on the 26 s real template in the app |
| Lip-sync quality Q3 (LSE-C ≥ template −10 %, offset ±1 frame) | REQ §8 | No SyncNet code; only manual viewing |
| SSIM ≥ 0.98 outside edited region (Q4) | REQ §8 | Smoke script on the Mac: lower-face SSIM 0.96 after the fix (backend-dev CHANGELOG:138) – below 0.98 and not in the pipeline |
| False-fail rate of BL-14 checks on real models | OPT-6 rank 1 | Not measured (needs 10-20 real rows on the Mac) |
| Batch of 1,000 rows rendered | REQ §6 | Largest rendered batch: 10 rows (e2e, fake AI); 4 rows real AI |
| Horizontal scale with a real second worker process | NFR | Only an in-memory StubBroker test (COVERAGE.md:271) |
| Modal cost per video, GPU type (ADR-013 Q1/Q2) | ADR-013 | Spike never ran (parked); `modal_rate_per_second` 0.0006 is a placeholder (DD-48) |
| Whisper name detection on GPU | Kaggle | "Both sizes found the name" not confirmed by the Admin (KAGGLE-T4-TRIAL.md:183) |
| Peak memory of a full local render | m2 plans | Spike 16-18 GB; app 20-21 GB; dashboard run worker 7.5 GB + 15 GB swap – inconsistent, single runs |

## 3. Doc drift

1. **docs/plans/CURRENT-PLAN.md:24** says BL-14 is "in PR #49, waiting for your merge" – merged as 381ac57 (#49). Same line: the "overnight PR" is waiting – merged as #27.
2. **CURRENT-PLAN.md:33** (item 5) tells the Admin to paste `docs/README-additions.md` into README – applied in #30 and #32.
3. **CURRENT-PLAN.md:62** "then PR #26 if it is still open" – #26 merged (bfcdcf7).
4. **CURRENT-PLAN.md** does not list BL-9..BL-14, PR #59-#64 or ADR-014 at all; it is dated 2026-11-22.
5. **docs/agents/ceo/TASK-LOG.md:96-97** BL-11 and BL-12 "Proposed, needs the Admin's decision" – merged (#39, #38).
6. **TASK-LOG.md:98** BL-14 "PR open, not merged" – merged (#49).
7. **TASK-LOG.md:87-92** BL-2 "PR open", BL-3/4/5/6/8 "Overnight PR" – merged (#24, #27).
8. **TASK-LOG.md:94** BL-9 "today only the batch ZIP is offered" – a per-row download link and route exist (frontend/src/components/RowsTable.tsx:78, api/routes_batch_files.py:21, tests/frontend/unit/rows-table.test.tsx). Either the backlog item is stale or the link is hidden in the real run (`has_video`); needs a check.
9. **docs/plans/m2-real-ai.md:43-48** G3-G7 "Started/Planned" – adapters were built and merged (PR #5); G5 (Q1-Q6) and the Demucs part were never built, which the table does not say.
10. **m2-real-ai.md / m2-local-real-ai.md:15** list a Demucs adapter and a `VocalSeparator` port – neither exists in backend/vidgen.
11. **ADR-010** status "Proposed (provisional)" and decision "IndicXlit + Demucs" – the code uses Qwen3-4B for transliteration and no Demucs; ADR-010 was never updated to Accepted or amended.
12. **docs/agents/tester/COVERAGE.md:74, 88-91** "19 of 19 ✅" and "Lip sync does not exist yet / all AI is fake" – the M1 section is historical; AC17 retention is not scheduled in the running app; numbers are 2026-10/11, before BL-11/BL-14 and xdist.
13. **COVERAGE.md:270** "Open for AC9: a real second OS process worker is not exercised" – AC9 there is the render-providers AC, easy to confuse with M1 AC9.
14. **REQ-001 C2 / Q8 / AC10** still say "top, ≥ 10 % of the frame" – default is the bottom-right bubble (settings.py:72, DD-32/36). The requirement docs were never amended.
15. **REQ tree D16 / R6.1** "duration = template + name delta ±50 ms" – DD-34 adds `name_gap_s` 0.25 s (settings.py:88); the requirement text is not updated.
16. **g8-licence-gate.md / DD-31** list Demucs as a blocking weight – Demucs is not used by the app, so the real G8 scope is face-parse-bisent and S3FD/FAN.
17. **DD-34** says "the music bed continues without a jump during the gap" – no separation exists, and g8-licence-gate.md:47 says the bed is not preserved under the slot.
18. **ADR-013:15** "Kaggle is documentation only" and DD-53 "Kaggle manual trial" – consistent; but **CURRENT-PLAN.md:11-13** still describes Modal as "Cloud GPU (Modal, later)" as the second way to run, while it is parked indefinitely.

## 4. Verdict

- **Mac pilot complete? Mostly yes, as a pilot.** The full flow runs on the Admin's Mac with real models (demo run 2026-11-22). Blocking/open: retention auto-delete never scheduled (C5e); BL-4 (Docker app cannot analyse in local mode); 10-20 real-row check of the BL-14 gate; UI-AC1 sign-off; lip-sync quality only judged by eye (no LIPSYNC_LOW_QUALITY trigger).
- **Cloud-GPU path complete? No.** Modal is parked and was only tested against a fake client; lip sync on Modal is not available; no CUDA adapter path or CUDA worker image; no S3 storage for remote workers; throughput and first-preview targets never measured on any GPU; MuseTalk never measured on a GPU.
- **Production-ready? No.** Blockers: G8 licence gate (face-parse-bisent, S3FD/FAN in the lip-sync path); quality gate Q1-Q5 not built (bad lip sync or wrong name can be delivered); retention not scheduled; template analysis inside the web request (ADR-014 pending); template read whole into memory per row; sessions 480 min without revocation and no login brake on an empty DB (PR #59/#60 open); default label is not the ECI "top ≥10 %" form; no CUDA/GPU deployment.

## Status counts (all table rows in section 1, 100 rows)

DONE-TESTED 68 · DONE-CODE-ONLY 3 · PARTIAL 12 · NOT-BUILT 12 · PARKED 1 · UNVERIFIED 4 (NFR-7, NFR-8, C3w, BL-9). Several DONE-TESTED AI rows are tested with stubbed models only.
