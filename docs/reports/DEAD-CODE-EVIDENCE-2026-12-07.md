# Dead-code evidence table (report only: nothing is deleted)

Date: 2026-12-07. Checked against `origin/main` 757aa95 (includes BL-14, #49). Requested by the CEO; deletions stay Admin-only.
Method: vulture (60 % confidence) over `backend/vidgen`, then for every hit a `grep -w` over `backend/`, `scripts/`, `main.py`, `tests/` (code references) and `docs/` (plans, changelogs). "App refs" means references inside `backend/` other than the definition. Coverage comes from the last full coverage run (`.coverage` of the baseline run on 2026-11-22; branch coverage, 4 workers). Coverage shows only that a test runs the line, not that production uses it: every "tests only" item below is 100 % covered, which is exactly why a coverage number alone would hide it.
FastAPI route handlers (`routes_*.py`, `create_server_app`, `health`) are not listed: vulture cannot see decorator registration.

## Resolved since round 1 (no longer dead)

| Item | What changed |
|---|---|
| `duration_within_tolerance` (`domain/timing.py`) | now used by `OutputQualityChecker` (#49) |
| `remove_stale_temp` (`infrastructure/storage/local.py`) | now called by the worker's cleanup job (#49) |
| settings `duration_tolerance_ms`, `loudness_tolerance_lu` | now read by `build_quality_checker` (#49) |

## False positives of the tool (keep)

| Item | Evidence | Verdict |
|---|---|---|
| `lifespan_context` (`api/schema_gate.py:52`) | assigned on purpose: it installs the app's own startup hook, which logs the schema warning once (`app.router.lifespan_context = lifespan`, lines 48-52) | KEEP |
| `issued_at` (`api/security.py:25`) | dataclass field of `Session`, set in `issue()`, never read | KEEP (harmless field; could be dropped with the dataclass change of the session work) |
| `tb` (`infrastructure/db/uow.py:54`) | parameter of `__exit__` | KEEP |
| `model_config` (`settings.py:20`) | pydantic-settings configuration | KEEP |

## Candidates

Columns: App refs / test refs / doc refs, coverage, risk of removing, verdict. "Remove candidate" means: safe to remove after the Admin says yes, together with the listed tests. A line or symbol inside a file is not a file deletion; moving or deleting test files is.

| # | Item | Evidence | Risk | Verdict |
|---|---|---|---|---|
| 1 | `DEVANAGARI_MATRAS` (`domain/name_sounds.py:69`) | 0 app, 0 test, 0 doc refs. Module 100 % covered (the line runs at import). | None | **Remove candidate** (one line) |
| 2 | `TEXTURE_TARGET` (`infrastructure/local_ai/fidelity.py:25`) | 0 refs anywhere. `fidelity.py` is 47 % covered (real-model code). Looks like a threshold for a texture check that was never wired. | Low | **Ask the real-model owner** (Developer session): remove or wire |
| 3 | `TextDetector` port: `detect` (`ports/interfaces.py:75`) and `render_text` (`:83`) | The port is exported in `ports/__init__.py`, but no class in `backend/` implements it and nothing calls it; `render_text` has 0 test/doc refs, `detect` 1 test ref. | Low (port change) | **Remove candidate** (whole `TextDetector` protocol) |
| 4 | `is_retryable` and `_RETRYABLE` (`domain/codes.py:76,94`) | 0 app refs; 3 test refs; the live rule is `domain/retry.py` (`_RETRYABLE_KINDS`, B8). Two sources of truth for "what is retried". Module 100 % covered. | Low | **Remove candidate** with its 3 tests (or make `retry.py` use it, one source of truth) |
| 5 | `status_after_cancel`, `status_after_retry_failed` (`domain/status.py:105,110`) | 0 app refs; 3 test refs each. `services/batch_flow.py:227-263` does the bulk row updates itself (`cancel_queued`, `requeue_failed`). Module 100 % covered. | Low to medium: the domain rule is tested but not enforced where it matters | **Ask**: remove with tests, or call them from the service |
| 6 | `validate_rows` (`domain/validation.py:148`) | 0 app refs; **11 test refs**, including `tests/integration/ingest/test_sheet_scale.py` (the 100,000-row memory test, the slowest test at about 21 s). Production validates row by row with `RowValidator.validate` in `services/batch_create.py:97-226`. Module 100 % covered. | **Medium: the scale and memory test (AC4) checks a function production does not call** | **Ask (important)**: point the AC4 test at the real path (`batch_create`), then remove `validate_rows` |
| 7 | `select_target_word`, `ensure_within_slot` (`domain/slot_match.py:47,90`) | 0 app refs; 11 and 8 test refs. `docs/plans/better-name-detection.md:15` says `TemplateService.analyse` calls `select_target_word`, but the code uses `select_name_slot` (`services/templates.py:253`). Module 100 % covered. | Low | **Remove candidate** with tests, or correct the plan text if they are meant as helpers |
| 8 | `expected_frame_count` (`domain/timing.py:123`) | 0 app refs; 6 test refs; the plans list frame-count checks; `OutputQualityChecker` (#49) checks duration, format and loudness but not frame count. | Medium: a planned check not wired | **KEEP, tracked as gap** (wire it into the quality check or drop it by decision) |
| 9 | `BatchRepository` with `add_rows`, `find_by_voter_id` (`infrastructure/db/repositories.py:177-260`, about 84 lines) | 0 app refs; 30 test refs in 6 test files (used as a fixture helper: `tests/integration/worker/world.py` and others). The app uses `BatchStore` and `RowStore`. File 98 % covered. | Medium (six test files must move to the real stores) | **Remove candidate** after porting the tests |
| 10 | `describe_mode`, `local_label_band_height` (`infrastructure/local_ai/factory.py:101,115`) | 0 app refs; 3 and 6 test refs; named in old test trees and changelogs only. Lines 92-93 and 108-109 of the file are the uncovered ones. | Low | **Remove candidate** with tests, or **ask** whether the UI (task L5) was meant to call `describe_mode` |
| 11 | `HEARTBEAT_INTERVAL_SECONDS` (`infrastructure/queue/redis_heartbeat.py:18`) | 0 app refs; 4 test refs that assert it equals 5. The worker reads `settings.heartbeat_interval_seconds` (`worker/runner.py:239`). A second copy of a setting default. | Low | **Remove candidate** (and the constant-value assertions), or use it as the setting default |
| 12 | `writable` (`services/batch_downloads.py:55`) | 0 app refs; 1 test ref; line 56 is the only uncovered line of the file besides a branch. | Low | **Ask**: remove with its test or use it in the download route |
| 13 | `REMOTE_WORKER` (`domain/providers.py:36`) | 0 app refs; 3 test refs; the render-providers plan keeps remote workers out of scope until G6, so it is a planned value. | None | **KEEP** (planned) |
| 14 | setting `modal_whisper_size` (`settings.py:43`) | read only by tests and by the GPU app through the environment; `docs/agents/backend-dev/CHANGELOG.md:311` documents it (WS-B1). | Low | **KEEP** (configuration for the Modal app) |

## Orphans (not code)

| Item | Evidence | Verdict |
|---|---|---|
| `backend/spikes/m2_mac/musetalk_mac.patch` | byte-identical to `backend/scripts/musetalk_mac.patch` (`cmp`); only `backend/scripts/setup_musetalk.py:20` reads one | File deletion: **Admin only** |
| `requirements.txt` | tracked, 0 bytes, no reference in the repository | File deletion: **Admin only** |
| `backend/spikes/m2_mac/` (11 files, about 1,536 lines) | no import anywhere; already excluded from Docker images (`.dockerignore`); still type-checked by `mypy --strict` | Keep as archive, or Admin decides |

## Summary and order I would do it in

- Totals: 14 candidate rows; 6 safe "remove candidate" rows (1, 3, 4, 7, 9, 11), 5 "ask" rows (2, 5, 6, 10, 12), 3 keep rows (8, 13, 14). Estimated removal: about 150 lines of production code and about 40 tests in the "remove" rows (ESTIMATE from line numbers and test reference counts, not measured by a change).
- Row 6 first, because it is a correctness question about the biggest test, not a clean-up: the AC4 memory bound should be checked on the path production runs.
- Then rows 1, 3, 4, 11 (smallest, no behaviour), then row 9 (needs the six test files ported), then the rest on the Admin's answers.
- Each removal would be its own small PR, tests first where behaviour is involved, full suite green; none of this is started.

Not covered: Alembic migration code and `scripts/` are outside the vulture run; frontend dead-component check was done in round 5 (all 73 files imported).
