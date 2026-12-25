# Backend developer — Changelog

Newest first. One entry per task.

## 2026-12-25 - LATE-SLOT-START ("Priya" heard as "Riya")
- The slot started about 0.1 s after the old name did, so "ra" of the old name was played before the new one. At render time the start of each slot now moves back to the end of the nearest pause of at least 40 ms, at most 0.2 s (`ffmpeg/onset.py`). Without such a pause, or when the start is already in one, nothing changes. The stored slot is not changed.
- This widens the replaced range by up to 0.2 s before the confirmed start.
- Files: `ffmpeg/onset.py`, `ffmpeg/encoder.py`, `ports/audio.py`, `services/slot_passes.py`, `services/render_row.py`. Tests: `test_name_onset.py`, `test_name_onsets.py`, `test_audio_splice.py`.
- Open: not run on the Mac. Words that run into the name without a pause are not helped. The take's own "P" is soft; not changed.

## 2026-12-24 - HIGH-QUALITY-PASTE (soft beard and skin in the higher-quality option)
- LatentSync redraws the whole lower face at 256 px. Each made frame is now the real frame with only the mouth pasted on, using the paste of the standard quality (`local_ai/mouth_paste.py`). The lips themselves stay as soft as the model draws them.
- Tests: `tests/unit/ai_local/test_mouth_paste.py`, `test_latentsync.py`, `test_paste_wiring.py` (the Mac check found the face model path wrong; fixed).

## 2026-12-24 - SHORT-NAME-LOUDNESS (found on a 0.32 s name part)
- A name part under 0.4 s gave no loudness reading for the template, so the new name got no gain and stayed quiet. Both sides are now padded to one measuring block (`graph.BLOCK_PAD`).
- Files: `graph.py`, `encoder.py`. Tests: `tests/integration/ffmpeg/test_short_name_loudness.py`.
- Open: the output check still skips loudness for stretches under 0.4 s.

## 2026-12-23 - G8: LatentSync no longer uses InsightFace
- `backend/scripts/latentsync_face.py` gives LatentSync its three alignment points from MediaPipe; InsightFace is never imported and left its requirements. The demo-only limit stays.
- Tests: `tests/unit/ai_local/test_latentsync_face.py`. Open: not run on the Mac yet; the points may need tuning.

## 2026-12-24 - LONG-NAME-LIPS (found by the picture check on a very long name)
- The lips were made on the original timeline and then slowed with the picture, so in a name that needs a longer video they fell behind the voice and went on after it. The slot is now slowed first (`slow_slots`, `FfmpegVideoEncoder.slow_slot`), then the lips are made. Names that fit are not affected.
- The last slowed picture stood still for 2 frames. It now moves towards the frame after the slot.
- The room noise is searched without the slot and without silence. The silence added for a very long name hid it, so the pause went silent again (found by the check with LatentSync).
- `AUDIO_NOISE_FLOOR_JUMP` compares the whole new part with the whole template. Before, 0.4 s of speech at a joint was taken for noise.
- Open: a very long name gets one more encode and its own face search (Mac: 56 s against 50 s before, one name). With a name gap of 0 and a name that fills its slot without any pause, the noise check can still be wrong.

## 2026-12-24 - ROOM-TONE
- The pause after a new name was complete silence, which can sound cut. The template's own steady room noise now plays under the new part (new `room_tone.py`; `graph.py`, `encoder.py`). A template without a clean quiet part keeps silence. Tests: test_ffmpeg_room_tone.py, test_room_tone_output.py. Open: templates with music or traffic keep silence.

## 2026-12-24 - SOFT-START-GAP (found by the second 20-name test on the Mac)
- "Sneha" was spoken as "Neha": the voice leaves 40 to 80 ms of silence after the "S", and the trim from NAME-SOUNDS stopped there. It now looks past a gap of up to 0.1 s, still within 0.2 s before the speech. Of 12 real recordings only the two of "Sneha" change.
- The log now prints the codes the output checks found (`issues`) and `error_type`. They were passed but dropped. Every other extra field stays out of the log, because it could be personal.
- Files: `local_ai/tts.py`, `logging.py`. Open: the complete silence after a name (`AUDIO_NOISE_FLOOR_JUMP`).

## 2026-12-24 - NAME-SOUNDS (found by the 20-name test on the Mac)
- Lost first sound ("Satish" heard as "Ratish"): the trim now reaches back up to 0.2 s over sound of at least 2 % of the loudest part; the end cut is unchanged. The joint before the name now lies in the 30 ms before the slot, so the start of the old name is no longer heard. Timing and length do not change.
- Extra "जी" after short names: when the spoken suffix directly follows the name in the template, the slot covers it too, because the voice says its own. Without a suffix, in the template or in the settings, the slot is as before.
- Templates added earlier keep their slot: upload again, or move the slot's end to after the "जी".
- Files: `local_ai/tts.py`, `ffmpeg/graph.py`, `domain/gate.py`, `domain/slot_match.py`, new `services/slot_search.py`, `services/templates.py`, `api/container.py`, Help page, README.
- Open: the pause after a short name is complete silence, while the template has faint room noise.

## 2026-12-23 - SPELLING-RULES (item 6 of the Mac test report)
- "S. K. Iyer" was suggested as "एस एक्स आयर". Initials are now read letter by letter and about 810 English spellings of common names, surnames and titles come from a hand-written list (`domain/common_names.py`). Qwen is asked only for the other words, one at a time, and is not loaded at all when there are none; the voice and lip sync models then stay loaded too.
- An answer that does not have the consonants of the name, or is not pure Devanagari, is dropped: the box stays empty instead of holding a wrong spelling. A wrong vowel in a name outside the list is not detected.
- Voice tries: the check "heard exactly right" ignored vowels, so रहूल passed for राहुल. Vowels now count, for stopping early and for choosing.
- Second Mac test: none of 45 tries reached the confidence limit of 0.8 (exact ones had 0.57 to 0.81), so no name ever stopped early. The limit is 0.6 now. The scores are in the log message, because the JSON log drops `extra` fields.
- Tests: `test_name_spelling.py`, `test_careful_spelling.py`, `test_best_of_takes.py`. No migration, no dependency, no new model.
- Mac test: 12 tries instead of 18 for six names, batch 119 s (before 160 s), worker peak 16.4 GB. Of nine made-up names that needed Qwen, five had a wrong vowel or aspirate; those and about 170 more names were added to the list, and "chh" is never written च.

## 2026-12-23 - VOICE-TAKES and LISTEN-FIRST, fixes after the Mac test
- Mac test of the first version (6 names): 3 tries took about 30 s per video against 14 s with one, worker peak 21 GB against 17 GB.
- Tries stop once one is heard exactly right (only the name, confidence at least 0.8, at most 0.5 s of sound after it). After the choice Whisper is unloaded and the graphics memory given back, before the lip sync.
- A try more than 1.5 times as long as the middle one is passed over: noise after the name made a preview fail as "too long to speak".
- The audio of a preview is kept, so the video of that row says exactly what was approved. A new preview speaks anew; a failed one keeps nothing.
- A failed preview returns `preview.message` and the wizard shows it.
- Open: the gain in time and memory is not measured yet.

## 2026-12-23 - LISTEN-FIRST (approved by the Admin: "Better voice and mouth")
- `POST /batches/{id}/voices` has the worker speak waiting rows (draft or paused batch, at most 50 at a time, `again` replaces the audio), `GET /batches/{id}/voices?row=` says which can be heard, `GET /batches/{id}/rows/{row}/voice` streams the audio (never cached by the browser). The render uses that same audio.
- Builds on the VOICES-FIRST cache: same files, same deletion rules. Whether a row can be heard is read from storage, so there is no migration. Consent is checked before anything is spoken. The preview row is left out: it is heard in the preview.
- New: `services/voice_preview.py`, `api/routes_batch_voices.py`, `worker/voice_wiring.py`, the `speak_rows` queue job. Not available in Modal mode (409 `VOICES_UNAVAILABLE`).
- Tests: `test_batch_voices.py`, `test_listen_first.py`, `test_voice_wiring.py`. No dependency.
- Open: not tried with the real voice model on the Mac. The job waits behind a batch that is running.

## 2026-12-23 - VOICE-TAKES (approved by the Admin: "Better voice and mouth")
- In local mode each name is spoken 3 times (`VIDGEN_VOICE_TAKES`, 1 to 5; 1 switches it off) and Whisper picks the clearest take: closest to the name first, then most certain. New `local_ai/takes.py` wraps the voice adapter. Failed or empty takes are skipped; a listener that fails never fails a row. Only scores are logged.
- Tests: `tests/unit/ai_local/test_best_of_takes.py`. No migration, no dependency.
- Open: time and memory are not measured on the Mac (Whisper now stays loaded beside the lip sync), and nobody has listened to the result yet.

## 2026-12-23 - STUCK-BATCH: a crashed worker no longer stalls a batch for 15 minutes
- A worker now keeps a 30 s lease in Redis on each row it renders. A row without one is taken over after 30 s, not after the row timeout plus a minute (11 min).
- The queue hands a dead worker's waiting jobs back far more often (measured here: 276 s before, 66 s after).
- Tests: `test_abandoned_row.py`, `test_row_leases.py`. No migration. Open: not yet repeated on the Mac.

## 2026-12-23 - G8 step 2: MediaPipe finds the face for MuseTalk (approved by the Admin)
- `local_ai/face_points.py` replaces MuseTalk's `preprocessing` (S3FD/FAN) with MediaPipe's face landmarker, mapped to the same 68 points. `face-alignment` removed, `mediapipe` added (contrib OpenCV never installed). Cached boxes are recomputed (`CACHE_VERSION` v2). Run `backend/scripts/setup_musetalk.py` again to fetch the model.
- Not tried with MuseTalk on the Mac. LatentSync still uses its non-commercial InsightFace models.

## 2026-12-23 - OUTPUT-CHECK: good videos were rejected
- Length: a long name in a short slot, on a 24 fps template, made the picture longer than the sound (up to 138 ms here), because the slow-down multiplied the slot's frame rounding. The slot segment is now cut to an exact frame count (`graph.py`). The check itself is unchanged.
- Loudness: speech under 400 ms had no measurable loudness, so it got no gain and was rejected. The gain is now measured on the audio padded to the slot, as the check measures it.
- Found by the Mac run: the template was measured over the slot alone, so a 0.32 s slot gave no gain. It is now measured over the stretch the check reads (slot plus absorbed pause).
- Tests: `tests/integration/ffmpeg/test_output_length.py`. One assertion in `test_ffmpeg_graph_gap.py` now counts the gap's hold rather than every `tpad`.
- Open: not yet run on the Mac with real speech, so the two short-name rejections (Om, Kabir) are not confirmed fixed.

## 2026-12-23 - V1-POLISH (problems found by the Mac test)
- Names without a letter ("---", ".") are skipped as empty; curly apostrophes are stored as plain ones, in sheets and in row edits.
- Refused videos and sheets keep their codes but say the real reason (no sound, no picture, length, size, codec; no rows, one column, empty first row, wrong text encoding, too many rows). A bad manual slot says what is wrong with it.
- A word to replace over 200 characters is a 422, not a 500. SQLAlchemy errors no longer carry values (`hide_parameters`).
- The ZIP is named after the batch (its title, else its folder). `manifest.csv` and `failures.csv` start with the UTF-8 mark, so Excel can read Hindi names.
- `GET /system/status` has `limits` for the new Settings page.
- Tests: `test_nothing_to_say.py`, `test_clear_refusals.py`, `test_v1_polish.py`. No migration, no new dependency.

## 2026-12-23 - PREVIEW-MEMORY (from the Version 1 test on the Mac)
- The web server loaded the spelling model while answering a poll, beside the worker's voice and lip sync models. The worker now spells the preview row before rendering it, after unloading the other models; the web server uses that stored spelling.
- The batch spelling job also unloads the voice and lip sync models before it loads the spelling model.
- The web server can still load the model if the worker's spelling failed, or when a row is edited. Not yet measured on the Mac.
- Tests: `tests/unit/services/test_preview_spelling.py`, `tests/integration/api/test_preview_suggestion_no_model.py`.
## 2026-12-23 - VOICES-FIRST (approved by the Admin)
- Local mode: the first row that needs speech also speaks up to 25 waiting rows, then the voice model is unloaded before the lip sync. Off by default; `VIDGEN_VOICES_FIRST=true` turns it on. The preview is unchanged.
- The audio is a cache under `speech/<batch>/` in app storage. It is deleted with its row or batch (finish, cancel, delete); a missing file is spoken again. No migration, no queue change.
- The first row of each group includes the preparation in its `render_seconds`. Measured on the Mac (15 names): wall 4m07s (before 4m18s), first video 100 s (before 40 s), worker peak 20 GB (before 17). So it is off by default.
- Tests: `tests/unit/services/test_speech_cache.py`, `tests/integration/worker/test_voices_first.py`.

## 2026-12-22 - G8 step 1: the face parser is no longer used
- Real renders already blend with `composite_mouth`; MuseTalk's face parser (BiSeNet, not cleared for commercial use) was loaded but never used on real frames. It is no longer imported, loaded or downloaded. The S3FD/FAN face detector is still to be replaced.

## 2026-12-22 - QUALITY-GATE step 2: picture, log-only
- Frames away from the name are compared with the template (top 70 % of the frame, so the label never counts). Codes are logged only. Mouth-area check (Q4b) and name-heard check (Q1) are not built yet.

## 2026-12-22 - LOUDNESS-SHORT (approved by the Admin)
- Name stretches under 3 s may differ by up to 6 LU (`VIDGEN_LOUDNESS_TOLERANCE_SHORT_LU`); longer ones keep 1 LU. Silence is still rejected. Older loudness tests now switch the allowance off explicitly.

## 2026-12-22 - QUALITY-GATE step 3: name heard, log-only
- Whisper listens to each name slot and logs `NAME_NOT_HEARD` with a score; it never fails a row. Off by default (`VIDGEN_QUALITY_GATE_NAME_CHECK=true` turns it on, local AI only) until its memory cost is measured on the Mac.

## 2026-12-22 - EDIT-NAMES (template dropdown name, row editing, batch rename)
- `templates.display_name` (unique ignoring case) and `batches.title`: migration 0004, additive. Not run on any real database yet.
- `GET /templates/display-name`, `PUT /templates/{id}/display-name`, `PATCH /batches/{id}`, `PUT /batches/{id}/rows/{row}` (draft, paused or completed; a made video is deleted and made again).
- Tests: `test_template_display_name.py`, `test_row_edit.py`, `test_batch_rename.py`, `test_migration_0004_names.py`. `docs/html` regenerated after merging PR 75.

## 2026-12-22 - QUALITY-GATE step 1: audio, log-only (approved by the Admin)
- After a passing output check the worker compares speech outside the name slot and looks at the joints (click, level jump, noise floor). It only logs codes; it cannot fail a row. `VIDGEN_QUALITY_GATE_MODE=off` switches it off.
- Thresholds are the memo's starting values, not yet measured on real videos. Picture (Q4) and name-heard (Q1) checks are not built yet. Standard library only, no new dependency.

## 2026-12-22 - PAUSED-EXPIRY (approved by the Admin)
- The retention job deletes a batch left paused for longer than `retention_days` (30). `paused_at` lives in the batch's JSON document (no migration). Pauses with no recorded time (provider rules, or older batches) start counting at the first retention pass.
- The dashboard says so on a paused batch. Tests: `tests/integration/api/test_paused_expiry.py`.

## 2026-12-22 - BL-13 (check and correct spoken spellings)
- `PUT /batches/{id}/rows/{row}/spoken-name` (draft or paused batch, waiting rows, same character rules as the sheet; audit holds the row number only). Dashboard: "Check spoken spellings" on the last wizard step (`pages/wizard/SpellingReview.tsx`).
- The preview row is refused (409 `PREVIEW_ROW_SPELLING`): it is rendered with the preview's confirmed spelling. No migration, no new dependency.

## 2026-12-22 - QUEUE-PAUSE (paused and long batches)
- A paused batch's row jobs are dropped instead of being re-sent every 5 s; resume queues the waiting rows (`services/batch_resume.py`) and completes a batch whose last row finished while paused.
- The job marker lives 6 h plus 120 s per message ahead, so long batches are not queued twice.
- Changed test: `test_paused_batch_holds_its_rows_until_it_is_resumed` described the old holding behaviour and is replaced. New: `test_resume_requeues.py`, `test_job_marker_lifetime.py` (needs Redis). No migration, no new dependency.

## 2026-12-22 - AUDIT-FIX (deleted batches leave no video; slot locked while a batch can render)
- A row or preview that finishes after its batch was deleted now has its file removed (`RowGoneError`).
- Manual slot changes and re-analysis return 409 `TEMPLATE_BUSY` while a batch on the template is running or paused. Retrying failed rows returns 409 `TEMPLATE_CHANGED` if the slot no longer matches the approved preview.
- Files: `services/{batch_flow,batch_support,render_row,render_support,templates,errors}.py`, `infrastructure/db/{row_store,repositories}.py`, `ports/{rows,interfaces}.py`, `api/errors.py`. No migration, no new dependency.
- Tests: `tests/integration/api/test_template_edit_while_batch_active.py`, `tests/integration/worker/test_deleted_batch_output.py`. Open: none. `docs/html` not regenerated here (other open PRs regenerate it).

## 2026-11-12 - DEMO-2NAMES (spike: marketing template with the name spoken twice, DD-40)
- `backend/spikes/m2_mac/make_marketing_template.py --two-names`: the script adds `SECOND_NAME_SENTENCE` at the end (the name again, same voice); default run and outputs unchanged (`ONE_NAME` = old constants and paths). Writes `marketing_template_2names.mp4` and `README_2names.txt`; `marketing_template.mp4` untouched; `names_marketing.csv` reused. Frames `frame_name1.png` and `frame_name2.png`.
- Slot finder: `name_candidates`, `best_name_spans` (two best matches of the misspelt name), `slot_for_span` (silencedetect run holding the Whisper span, floor start and ceil end to one decimal, end capped at the video length), `check_two_slots` (slot 1 in the first half, slot 2 in the last third, gap >= 1.0 s).
- `--slot-only --two-names` works (same code path as the single slot).
- Result (18.07 s video): slot 1 4.5-5.5 s (Whisper 4.48-5.24), slot 2 14.5-15.4 s (Whisper 14.50-15.34), gap 9.0 s. Whisper heard the misspelt name twice (सल्मान खान). Video ffprobe: 1080x1300, h264, yuv420p, 60/1 fps, AAC 16 kHz mono, 18.066667 s. Peak RSS printed 4.1 GB (lipsync stage 390.7 s).
- Frames: frame_name1 (5.0 s) and frame_name2 (14.95 s) both show the mouth open mid-word.
- Files: `backend/spikes/m2_mac/make_marketing_template.py`; outputs in the git-ignored `backend/spikes/m2_mac/work/marketing_demo/`. No product code, no tests, no dependency.
- Open: the Whisper transcript is weak on Hindi (`तीविएस`, `बाएक`); slot times come from silencedetect, not the transcript text. Not pushed.

## 2026-10-31 - DD-38 green (confirmed spelling kept, drafts view)
- `BatchFlow.request_preview` keeps the confirmed `spoken_name` on the new PENDING preview record (nothing else is carried over); the approval gate passes after a regenerate. `GET /batches?view=drafts` lists only DRAFT batches, newest first (`BatchListView.DRAFTS`, `batch_list_filter.view_condition`); other views unchanged.
- Files: `services/batch_flow.py`, `domain/status.py`, `infrastructure/db/batch_list_filter.py`, `api/routes_batches.py` (docstring). No migration, no new dependency.
- Tests: target 66 pass; `tests/unit` + `tests/integration` 2419 pass, 1 skipped. mypy strict errors only in `infrastructure/local_ai/loaders.py`. Open: none.

## 2026-10-20 - dev_up.sh asks before migrating
- `scripts/dev_setup.py pending` lists unapplied migrations (read-only); `dev_up.sh` shows them and asks y/N, and never applies without an answer (no terminal = refuse). Tests: `tests/unit/meta/test_dev_setup.py` (3). Open: none.

## 2026-10-20 - W-4 fixes (progress, rows snapshot)
- `progress_percent` now counts renderable rows only (skipped excluded; nothing renderable = 0). `GET /batches/{id}/rows` also returns `counts` and `progress_percent` from the same transaction as the rows.
- Files: `services/batch_rules.py`, `batch_queries.py`, `batch_views.py`, `api/schemas_batches.py`. Tests: 1744 Python pass. Open: none.

## 2026-10-20 — T14 round 2 (DD-10 layering)
- `RowRenderer` takes `row_store_factory` (new `RowStore`/`PreviewSink` exports in `vidgen.ports`); the label band comes from `RenderConfig.label_band_share` (setting `label_band_share`, default 0.10, minimum 0.10). No `vidgen.infrastructure` import remains in `vidgen/services` (test_layering).
- `worker/runner.py` builds the store factory; only `run()` is marked `# pragma: no cover`. Open: `render_config`/`build_renderer` need a unit test (module shows 0 % until then).

## 2026-10-20 — T14 (render pipeline, worker, queue adapter)
- Pipeline: `services/render_row.py` (RowRenderer: claim, tts -> lipsync -> encode -> check -> publish, retry classification, previews, manifest), `claim_rules.py` and `manifest.py` (pure), `infrastructure/db/row_store.py` (claim with `FOR UPDATE SKIP LOCKED`, batch completion under a batch row lock), ports `rows.py`, domain `outcomes.py`.
- Queue and worker: `infrastructure/queue/dramatiq_queue.py` (ids only in messages, `depth()`), `worker/actors.py` (retries and busy/paused rows are re-sent with a delay; a busy row is re-checked until its worker finishes or the row goes stale), `worker/runner.py` (`python -m vidgen.worker`).
- Defaults: `infrastructure/fakes` (STT, tone voice, pass-through lip sync, accept-all checker) wired when `ai_backend=fake`; `DramatiqJobQueue` on Redis is the default queue.
- Privacy: `StripQueryFilter` on `uvicorn.access` removes query strings (DD-9); batch deletion now also removes `manifest.csv`.
- Domain: `plan_timing` snaps float noise below 1e-9 s to zero padding (needed for exact plan equality in tests).
- Layering note: `RowRenderer` takes a `session_factory` (the T13 contract) and builds `SqlRowStore` itself, so `services/render_row.py` imports one infrastructure class.
- Tests: 1186 fast + 6 slow pass; 6 fast and 2 slow fail because of test defects (reported).
- Open: tests for `infrastructure/fakes` and `worker/runner.py`; a transactional outbox for queue sends (M2).

## 2026-10-20 — T12 (batch services + endpoints)
- Ports: `JobQueue`, `BatchStore` and batch records (`ports/batches.py`), `Storage.folder_exists`, `UnitOfWork.batches`. Domain: `BatchAction.RETRY`, `DRAFT -> CANCEL` transitions (D-19).
- Infrastructure: `SqlBatchStore` (Core bulk inserts, row locks, grouped counts), `LocalStorage.folder_exists` and `remove_stale_temp`.
- Services (no FastAPI): `batch_create`, `batch_flow`, `batch_queries`, `batch_downloads` (streamed ZIP + manifest), `batch_retention`, pure `batch_rules`, facade `batches.BatchService`.
- API: `/batches/*`, `/batches/{id}/download.zip`, `failures.csv`, `/stats/daily`; sheet uploads streamed with size limit (413); missing job queue fails loudly (`_NotConfiguredQueue`) until T14.
- No migration 0002: preview state, mapping and sheet name live in the JSON `batches.column_mapping`.
- Choices: jobs are queued after the commit (an outbox would be safer, M2); resume does not re-queue (worker must defer jobs while paused); `httpx` logger is set to WARNING because URLs can hold search text.
- Tests: 1064 pass; 7 fail because of test defects (session TTL 8 h vs clock advances of days). Verified green with VIDGEN_SESSION_TTL_MINUTES=999999.

## 2026-10-19 — T10 round 2 (D-17)
- Login protection state moved to Postgres: new table `login_attempts` (campaign_id, client_key [resolved IP or `*` for the global row], window_started_at, failure_count, locked_until, last_allowed_at; PK campaign_id + client_key). `services/login_guard.py` is now pure decision functions plus a thin `LoginGuard` over a `LoginStateStore`; `infrastructure/db/login_state.py` implements it. Every attempt locks the global row (`SELECT ... FOR UPDATE`), so instances never lose updates; stale client rows are pruned on each write.
- Partial unique index `uq_batch_rows_batch_id_voter_id_index_live` (status <> 'SKIPPED') and `ix_batches_finished_at`. Migration 0001 amended in place (create-only upgrade, reverse downgrade, no data); migration tests (schema diff empty, round trip) pass.
- The repository does NOT map IntegrityError to DUPLICATE_ID: the T10b tests expect the raw IntegrityError. Window counting is now a fixed window from the first failure.
- Open: `test_models::test_all_expected_tables_are_defined` expects exactly six tables; it needs `login_attempts` added (tester).

## 2026-10-19 — T10 (persistence, migration 0001, auth, templates, audit)
- DB: `infrastructure/db/{models,repositories,uow}.py` (SQLAlchemy 2 typed models, naming convention, PII only as ciphertext + blind index). Ports gained `TemplateRepository`, `AuditRepository`, `UnitOfWork`, `TemplateRecord`, `AuditEntry`.
- Migration `0001_initial` (hand-written, create-only; downgrade drops the six tables in reverse). `env.py` needs only a DB URL (`-x db_url`, `sqlalchemy.url`, or `VIDGEN_DATABASE_URL`), no Settings. Checked offline (`--sql`) against the models' DDL: same statements, only constraint order differs. Never run against a database.
- API: `create_app(settings, deps=AppDeps(...))`, signed session cookie + CSRF header, login guard (D-15), client-address resolution, streaming uploads with size limits (413 before storing), consent type by content, template/slot/audit endpoints, uniform `{code, message}` errors.
- Services: `login_guard`, `templates`, `audit` (no FastAPI imports). Settings gained cookie/session/login/trusted_proxies/encryption_key_id and hex key helpers.
- Choices: routers are mounted flat (FastAPI 0.146 `include_router` hides routes from `app.routes`); login-guard state is in-process (a multi-instance deployment needs Redis); sessions are stateless signed cookies (logout clears cookies, no server-side revocation; bump `session_version` to revoke all); `batch_rows.voter_id_index` index is NOT unique (duplicate IDs are stored as skipped rows); no `unique` on campaign names (tests create several), default campaign has a fixed id; default speech-to-text is a placeholder that fails with STT_FAILED until T14.
- Tests: 837 pass, 1 fails (see report: `test_crossing_the_global_cap_writes_exactly_one_alert_per_window` conflicts with D-15 item 2); slow 4 pass.
- Open: that one test; the migration round-trip test is for the tester.

## 2026-10-18 — T8 (FFmpeg engine + label)
- Added `infrastructure/ffmpeg/{encoder,graph,facts,loudness,runner,label}.py`. `graph.py` and `loudness.py` are pure builders (TimingPlan to filter graph). The engine executes the plan only.
- Speech stretch uses `atempo` (this ffmpeg build has no `rubberband`). Crossfade uses `acrossfade` (qsin, configured ms) at both joints. Loudness: ebur128 on template slot and new audio, then `volume` gain (clamped to 24 dB).
- Extension (D-11): the slot's video frames are slowed with `setpts`, then constant fps; label PNG overlaid on every frame; template metadata dropped, our keys written with `use_metadata_tags`.
- Safety: argument lists, no pipes (temp files) so a killed tool cannot hang us, timeout gives RENDER_TIMEOUT, temp output beside the target then `os.link` (never overwrites).
- Label: Latin and Devanagari runs use their own fonts. **Pillow here has no Raqm**, so Devanagari is NOT correctly shaped (conjuncts and vowel-sign order). Needs a Pillow build with libraqm before M2 or production use.
- Ports: `VideoEncoder.render` follows the T7 contract. Adapter-to-port checks now live in `if TYPE_CHECKING` blocks in each adapter; `conformance.py` removed.
- Tests: 596 pass, 4 fail (test problems, reported to CEO); slow 4 pass. Pure-helper gaps (need tester unit tests): graph.py lines 142 and branches 92, 110, 115; loudness.py lines 16, 24; facts.py error paths.
- Open: the 4 failing tests; Raqm.

## 2026-10-18 — T6 (ingest adapters)
- Added `infrastructure/sheets/reader.py` (FileSheetReader), `ffmpeg/probe.py` (FfprobeVideoProbe), `storage/local.py` (LocalStorage), `crypto/aesgcm.py` (AesGcmCipher), `conformance.py` (mypy port checks).
- Ports: new `VideoProbe`; `probe` removed from `VideoEncoder`; `SheetReader` gained `numbered_rows` and `sheet_name`; data types `SheetRow`, `VideoInfo`, `VideoLimits` live in `ports/models.py` (adapters re-export them).
- Tests: 478 not-slow + 3 slow pass; infrastructure coverage 93 % (each module 93-98 %).
- Choices: xlsx uses the first *visible* sheet and pads rows to header width; mp4 vs mov told apart by the `major_brand` tag; storage publishes with hard-link (`os.link`) so a name clash can never overwrite; cipher blob = key-id length byte + key id + nonce + ciphertext, key id authenticated.
- Open: none.

## 2026-10-18 — T4 (domain)
- Implemented `vidgen.domain.{codes,headers,validation,naming,status,timing,retry,stats,slot_match}` (pure: stdlib + `regex`).
- 334 tests in tests/unit/domain pass; domain coverage 100 % line + branch. ruff, ruff format, mypy strict clean.
- Choices: ZWJ/ZWNJ allowed only between Devanagari characters; Devanagari digits and dandas are not name characters; only valid rows register their ID for duplicate detection; header/mapping errors other than a missing column use `UNSUPPORTED_SHEET` / `COLUMN_NOT_FOUND`; `SlotTooShortError` uses `SLOT_NOT_FOUND`.
- Open: none.

## 2026-10-18 — T2 (tooling + skeleton)
- Python 3.11 + uv, hatchling build, approved runtime/dev deps (incl. `regex`, `types-regex`), tool config (ruff, mypy strict, pytest, coverage).
- `backend/vidgen` skeleton per ADR-008, Protocols in `ports/interfaces.py`, `settings.py`, `logging.py` (closed non-PII context).
- Alembic initialised in `backend/migrations` (`backend/alembic.ini`), no revisions.
- `docker-compose.yml` (postgres:16, redis:7, localhost-only). Ruff excludes `scripts/`, `.claude/`, `main.py`.
- Files: `pyproject.toml`, `uv.lock`, `.python-version`, `docker-compose.yml`, `backend/**`, this doc folder.
- Tests added: none (skeleton). Open: `docker compose` plugin missing on this Mac; compose file only YAML-parsed.

## 2026-10-18 — SETUP
- Agent created.

## 2026-10-28 — FIX-UPLOAD-2
- `vidgen/api/errors.py`: SQLAlchemy OperationalError/InterfaceError -> 503 `DB_UNAVAILABLE`; redis errors and ConnectionRefusedError -> 503 `QUEUE_UNAVAILABLE`. Fixed plain messages, logged at error level (exception type only, no DSN). Other errors stay 500.
- Tests: tests/unit/api/test_dependency_outage.py (written by tester). Open: none.

## 2026-10-28 — FIX-WORKER-2
- Added WorkerHeartbeat port, RedisWorkerHeartbeat and HeartbeatLoop (redis_heartbeat.py), AppDeps.worker_heartbeat, the system status route (routes_system.py), heartbeat settings (key, ttl, interval); the worker process beats every 5 s and stops the loop on shutdown.
- Files: ports/interfaces.py, ports/__init__.py, settings.py, api/container.py, api/app.py, api/routes_system.py, infrastructure/queue/redis_heartbeat.py, worker/runner.py.
- Tests: test_worker_heartbeat.py and test_system_status.py (25) pass; full suite 1794 passed.
- Open: plain mypy also checks backend/spikes/m2_mac (988 pre-existing errors, none in vidgen).

## 2026-10-28 — L2+L3 (local real AI adapters)
- New package `vidgen/infrastructure/local_ai/`: errors, guard (SingleRenderGuard), offline (offline_only), name_slot, stt (faster-whisper), transliterate (Qwen), tts (Chatterbox), lipsync (MuseTalk, runtime loader is a stub until L4), loaders (heavy imports only here), factory (build_ai_adapters, effective_worker_threads, describe_mode, log_startup_warning, local_label_band_height). Weights live in `<local_ai_weights_dir>/{whisper,qwen,chatterbox,musetalk}`.
- Settings: `ai_mode` (fake|local), `local_ai_weights_dir`. Legacy `ai_backend` kept because tests/unit/worker/test_runner.py still pins it. `FakeTransliterator` added. Runner and container use the factory; worker threads forced to 1 in local mode; local mode logs the ADR-012 unverified-weights warning and sets HF_HUB_OFFLINE / TRANSFORMERS_OFFLINE.
- Tests: tests/unit/ai_local (80 pass, smoke skipped). Open: status route does not return ai_mode (test_system_status pins exact keys); MuseTalk runtime (L4); Chatterbox `from_local` call unverified without weights.

## 2026-10-28 - L4a
- System status response now returns `ai_mode`.
- Spoken-name confirmation: POST on the batch preview path `confirm-spelling` with `{spoken_name}`. The preview JSON gains `suggested_spoken_name`, `spoken_name`, `spoken_name_confirmed` (local mode only). Approve is refused with 409 `SPELLING_NOT_CONFIRMED` in local mode until confirmed. Stored AES-GCM encrypted (base64) in the existing batch JSON document; no migration.
- Open: the confirmed name is not yet fed into the render of the preview or rows.

## 2026-10-28 - L4 real MuseTalk lip-sync (AI_MODE=local, Mac MPS)
- `loaders.py`: real `load_musetalk` (in-process, models loaded once, float32 MPS, heavy imports only here).
- `musetalk_support.py` (new, no heavy imports): ffmpeg frame extract/assemble, template fingerprint, `LandmarkCache` (face boxes per template, JSON on disk).
- `backend/scripts/setup_musetalk.py` + `musetalk_mac.patch`: one-time clone (pinned 0a89dec), patch, weights, face-detector warm-up. Never run by the app.
- `SqlRowStore._job`: preview row speaks the confirmed spoken name (preview.spoken_name_enc), else the row's own, else the name.
- Peak memory 16-18 GB, one render at a time (SingleRenderGuard). Lip-sync window starts at 0 s of the template (port has no slot argument).
- Tests: none added (tester's job). Open: real-weights run not verified here.

## 2026-10-28 - L7 local AI smoke run (partial: blocked at lip sync)
- Added `backend/scripts/local_ai_smoke.py` (2 rows through the factory adapters, stage by stage, with timings/memory).
- `release()` on the four local adapters (LazyModel.release) so models can run one stage at a time in 24 GB.
- `tts.trim_to_first_utterance`: Chatterbox babbled ~4 s after a 1 s name; clip is cut after the first utterance.
- Weights dir `work/local_ai_weights` built with symlinks; MuseTalk clone patch re-applied on 3 files.
- Open: 2DFAN4 face-landmark weights are not inside the project (spike cached them in the home folder); lip sync cannot run offline until they are in `work/torch/hub/checkpoints/`. No tests added (tester to cover trim and release).

## 2026-10-29 - L8 lip sync keeps the face (mouth-only compositing)
- Problem: MuseTalk's blend replaced the whole lower face; beard came out smooth and lighter.
- New `local_ai/compositing.py` (`composite_mouth`): generated pixels only inside a feathered mouth ellipse; around the lips the original's high-frequency texture is re-added to the colour-matched generated low-pass; the inner core (lips/teeth) stays generated. Outside the ellipse the frame equals the original.
- `loaders._MuseTalkModel._paste`: uses `composite_mouth` for real image arrays, MuseTalk's own blend for non-arrays (keeps the existing fake-based unit tests green).
- New `local_ai/fidelity.py` (SSIM, mean abs diff, Laplacian-variance retention, lower face minus mouth); smoke script prints it per row.
- Measured row 0 (28 frames): SSIM 0.81 -> 0.96, mean abs diff 6.08 -> 3.42, texture retention 0.52 -> 0.89. Row 1: 0.96 / 3.73 / 0.92. Duration 26.2 s, 1080x1300, band 10 %.
- Tests added: none (tester). Suggested: `mouth_masks` (shape, range, core inside outer), `composite_mouth` (pixels outside ellipse unchanged, identical face -> identical frame, colour shift clamped), `lower_face_mask` (excludes mouth rect), `frame_fidelity` (identical -> SSIM 1, ratio 1; blurred -> ratio < 1), `mean_fidelity`; update model fakes so `_paste` can drop the fallback.
- Open: lips look slightly low-contrast; ellipse geometry is fixed fractions of the face box (tuned on this template).

## 2026-10-29 - LB-GREEN (DD-32)
- Added AI label style `bubble` (default) | `band`: `Settings.label_style` (`VIDGEN_LABEL_STYLE`), `RenderConfig.label_style` (validated), `PillowBubbleRenderer`, `bubble_diameter`, `bubble_box`, `build_label_renderer` in `infrastructure/ffmpeg/label.py`.
- `RowRenderer` requests a full-frame label for bubble; `local_label_band_height` returns 0 for bubble; runner picks the renderer by style. Band behaviour unchanged.
- Files: backend/vidgen/{settings.py, services/render_support.py, services/render_row.py, worker/runner.py, infrastructure/ffmpeg/label.py, infrastructure/local_ai/factory.py}.

## 2026-10-29 - L10
- mean_fidelity([]) returns the neutral Fidelity(1.0, 0.0, 1.0).
- Lost-queue recovery without a migration: StuckRow, BatchStore.stuck_candidates, JobQueue.has_live_job (Redis marker key per row, 6 h TTL), services/requeue.py, Settings.stuck_after_seconds/requeue_interval_seconds, worker/periodic.PeriodicTask wired into the worker.
- Open: the Redis marker can outlive a finished job (harmless, row is no longer QUEUED).

## 2026-10-30 - Task TV (timing variants, DD-33)
- Added `backend/spikes/m2_mac/timing_variants.py`: re-splices the already lip-synced row row-1 (re-uses speech0.wav, synced0.mp4, label.png) with the app's `plan_timing` + `FfmpegVideoEncoder`, pause/crossfade from `VIDGEN_PAUSE_SECONDS` / `VIDGEN_CROSSFADE_MS`.
- Outputs (git-ignored) in `backend/spikes/m2_mac/work/local_out/timing/`: row-1_A/B/C.mp4. All 26.2 s, 1080x1300, 60 fps.
- Finding: the new name (0.90 s) fits the 1.0 s slot, so `pause_seconds` is never absorbed (pause_absorbed_s=0, extension_s=0). The next template word stays at 1.00 s in A, B and C; only the crossfade differs.
- Tests added: none. Open: a longer gap needs a product change (e.g. always delay the tail).

## 2026-10-30 - NG-GREEN (DD-34 name gap)
- `domain/timing.py`: `MAX_GAP_S = 1.0`; `TimingPlan.gap_s` (last field, default 0.0); `duration_delta_s` = extension + gap; `plan_timing(..., gap_s=0.0)` rejects gaps outside 0-1 s. Gap does not change stretch, absorbed pause, extension or padding.
- `infrastructure/ffmpeg/graph.py`: region length includes the gap; slot segment gets `tpad=stop_mode=clone` for the gap; graph unchanged when gap and extension are zero.
- `settings.py`: `name_gap_s` (`VIDGEN_NAME_GAP_S`, default 0.25, 0-1.0). `services/render_support.py`: `RenderConfig.name_gap_s`. `worker/runner.py` and `services/render_row.py` pass it through.
- Tests: 52 DD-34 tests in the five name-gap files. The held-frame check is relaxed by the tester (0d3ec1e): lossy H.264 keeps the clones luma-identical but not bit-identical.
- Open: no per-template gap tuning; `timing_variants.py` lint is fixed separately.

## 2026-10-30 - BB-GREEN (DD-36 see-through AI bubble)
- `infrastructure/ffmpeg/label.py`: bubble is 48/1080 of the frame width, 12/1080 from the right and bottom edges, faint black tint (alpha 40), white ring (about 4 % of the diameter, alpha 230), white "AI" text with a soft shadow (alpha 120, 1 px at 48 px). Drawn at 4x and downscaled with LANCZOS, clipped to the circle, text centred by its ink box.
- Band style and every public name are unchanged. The font error stays a typed DomainError with no file written.
- Tests: the 64 DD-36 bubble tests pass (test_bubble_look, test_bubble_renderer, test_label_bubble_overlay). Full unit and integration run: 2192 passed, 2 skipped.
- Open: the Admin still has to judge the look on the re-rendered sample row.
- 2026-10-30 B-FIX-depth: JobQueue.depth() checks the Redis client first (llen), so the real RedisBroker no longer crashes the status endpoint.
- 2026-10-31 B-PROG: preview stage progress (StageReporter port, Redis adapter, render reporting, batch JSON `preview.stage`) and opt-in warm-up (`VIDGEN_WARM_UP_ON_START`, `warm_up_if_enabled`, adapter `warm_up()`); the exact-shape preview tests conflict with the new `stage` key, pending Admin/tester decision.
- 2026-10-31 B-PROG-FIX: warm-up holds one model at a time (warm_up then release per model); the preview POST returns the same stage as the GET (describe_preview, preparing); httpx2 logger silenced alongside httpx (HTTP_CLIENT_LOGGERS). Tests: 2312 passed, 1 skipped, 21 deselected.

## 2026-10-31 - BE-GREEN (DD-37 batch views, start limit, template delete)
- `GET /batches?view=all|running|completed|failed`: filter in SQL (`infrastructure/db/batch_list_filter.py`, EXISTS on FAILED rows) inside `BatchStore.list_page`; total and pages follow the view; unknown view is 422. `view=all` is unfiltered.
- `POST /batches/{id}/start` takes optional `limit` (`StrictInt`, >= 1, else 422). `BatchStore.skip_unselected` (`infrastructure/db/batch_limit_store.py`) marks QUEUED rows after the first N as SKIPPED / NOT_SELECTED in the same transaction; folder name counts the selected rows; `BATCH_STARTED` audit has `limit` (null when absent) and `skipped_rows`.
- `FailureCode.NOT_SELECTED` with message "Not selected: outside the number of videos requested."; no DB check constraint blocks it (failure_code is String(64)).
- `DELETE /templates/{id}`: 204; 404 unknown; 409 `TEMPLATE_IN_USE` with the counted message when any batch of any status uses the template. Lock, in-use check and delete in one transaction; stored video and consent files removed after commit; audit `TEMPLATE_DELETED` (template id only). `TemplateRepository.batch_count`, `consent_file_keys`, `delete`; `get(lock=)`.
- `services/storage_cleanup.py`: best-effort `delete_stored`, extracted from batch retention and shared with template delete.
- Files: backend/vidgen/{api/errors.py, api/routes_batches.py, api/routes_templates.py, api/schemas_batches.py, domain/codes.py, domain/status.py, infrastructure/db/batch_store.py, infrastructure/db/repositories.py, infrastructure/db/batch_limit_store.py (new), infrastructure/db/batch_list_filter.py (new), ports/batches.py, ports/interfaces.py, services/batch_flow.py, services/batch_queries.py, services/batch_retention.py, services/batches.py, services/errors.py, services/storage_cleanup.py (new), services/templates.py}.
- No migration, no dependency. Target tests: 57 passed (test_batch_views, test_batch_start_limit, test_template_delete).
- Open: two existing tests conflict with DD-37 and were left unchanged (tests/ is not backend-dev's): tests/unit/domain/test_codes.py::test_failure_code_set_matches_requirements_exactly (exact code set, now + NOT_SELECTED) and tests/integration/api/test_template_profile.py::test_the_slot_cannot_be_changed_through_the_template_resource[DELETE] (expects 404/405, now 204).
- Open: plan AC1 says `all` excludes DRAFT and CANCELLED, but test_view_all_lists_every_batch_in_every_state expects them; implemented per the test (unfiltered).

## 2026-10-31 - DEMO-TEMPLATE (DD-39 synthetic marketing template, spike)
- `backend/spikes/m2_mac/make_marketing_template.py`: builds a synthetic Hindi marketing template with the name spoken in the middle (Lekha audio, MuseTalk lip sync of `sun.mp4`, Pillow headline, app Whisper for the name span). Spike only: no product code, no dependency, no migration. Outputs go to the git-ignored `work/marketing_demo/` folder.
- Result: 12.8 s, 1080x1300, 60 fps, H.264 yuv420p, AAC. Whisper misspelt the name (`सल्मान`), so the slot came from the synthesized parts: 4.7-5.9 s (method noted in the README). Whisper's own word times put the name at 4.5-5.3 s; the Admin should check the slot in the form before use.
- Open: the parts-based span and the Whisper span differ by 0.3-0.6 s; the frame check is the tie-breaker.

## 2026-10-31 - SUF-GREEN (DD-39 spoken suffix after the name)
- `services/spoken_text.py` (new): pure `spoken_text(name, suffix)`. Strips the ends, returns the name alone for an empty suffix or an empty name's "", and skips the suffix when the last words of the name equal it (casefold, word-wise, so multi-word suffixes work).
- `settings.py`: `spoken_suffix` (env `VIDGEN_SPOKEN_SUFFIX`, default "जी", max 20 characters, "" allowed).
- `services/render_support.py`: `RenderConfig.spoken_suffix` (default "", speaks the name only).
- `worker/runner.py`: `render_config` copies the setting.
- `services/render_row.py`: `_produce_video` hands `spoken_text(effective_spoken_name(...), config.spoken_suffix)` to the voice; batch rows and previews both go through it.
- Tests: 64 passed (test_spoken_text, test_spoken_suffix_setting, test_render_row_spoken_suffix). Full unit and integration run (excluding test_worker.py): 2487 passed, 1 skipped.
- Mypy strict: errors only in `infrastructure/local_ai/loaders.py` (pre-existing).
- No migration, no dependency. `.env.example` (not in backend-dev's domain) should gain `VIDGEN_SPOKEN_SUFFIX` for the CEO to assign.

## 2026-10-31 - DEMO-TEMPLATE fix (DD-39 slot from the real word span)
- The slot is no longer the parts sum (4.7-5.9 s, wrong). The script now matches the misspelt first name by similarity (difflib >= 0.6), takes Whisper's span, cross-checks ffmpeg silencedetect (noise -32 dB, 0.06 s), and uses the silence-bounded speech run rounded to one decimal: slot 4.5-5.4 s. The literal rule (Whisper span widened 0.05 s = 4.4-5.3 s) is printed but not used: it ends before the speech does. `--slot-only` re-times the existing template. Parts method removed.

## 2026-10-31 - MID-GREEN (DD-39 part B lip sync starts at the slot)
- `ports/interfaces.py`: `LipSyncer.sync(video, audio, out, start_s=0.0)`. `infrastructure/fakes/adapters.py`: `FakeLipSyncer.sync` accepts `start_s` and still copies the video.
- `services/render_row.py`: the lip sync gets `start_s=slot[0]` (the name's start, not the end or the length).
- `infrastructure/local_ai/lipsync.py`: `MuseTalkLipSyncer.sync` rejects a negative or non-finite `start_s` with `ValueError` before the model loads or any output is written; forwards `start_s` as the 4th positional argument of `run`.
- `infrastructure/local_ai/loaders.py`: `_MuseTalkModel.run(video, audio, out, start_s=0.0)` extracts frames from `start_s`, keys the face-box cache with `landmark_key`, and assembles with `start_s`. `_blend` and `_boxes_and_frames` take the cache key instead of the video.
- `infrastructure/local_ai/musetalk_support.py`: `landmark_key(fingerprint, start_s)` (0.0 keeps the fingerprint; else `-s<ms>`); `extract_frames(..., *, start_s=0.0)` seeks with `-ss` before `-i`; `assemble_video(..., *, start_s=0.0)` keeps the old filter graph for 0.0, otherwise splices original 0..start_s, blended frames, original from start_s + frames/25, with `-t` set to the original duration (the tail is left out when the blended part reaches the end); new `video_duration(video)` via ffprobe.
- Tests: 32 passed (test_mid_slot_support, test_mid_slot_adapter, test_render_row_mid_slot). Full unit and integration run (excluding test_worker.py): 2519 passed, 1 skipped.
- Mypy strict: 8 errors, all in `infrastructure/local_ai/loaders.py` (same count as before). Layering grep (services, domain importing infrastructure): nothing.
- Callers that pass three arguments (`backend/scripts/local_ai_smoke.py`) keep working through the default 0.0. `backend/spikes/` not touched.
- No migration, no dependency.

## 2026-10-31 - SMOKE-MID (DD-39 smoke script on the mid-video name slot)
- `backend/scripts/local_ai_smoke.py`: new optional `--template PATH`, `--slot START END` (manual slot; the transcript still gives the pause after the name), `--sheet PATH.csv` (header `Name,VID`, read with `csv`; blank lines skipped; errors give line numbers only), `--out-name NAME` (sub-folder of `local_out/`). Defaults unchanged when omitted.
- Lip sync now gets `start_s=slot.start_s`; `plan_timing` gets `gap_s=settings.name_gap_s`; the honorific goes through `spoken_text`; the duration check uses `plan.duration_delta_s` (extension plus gap). The fidelity report reads the face-box cache with `landmark_key(fingerprint, start_s)`, the key the product writes (found when the first run failed on the plain key).
- Run (manual slot 4.5-5.4 s, csv sheet, 2 rows, `--out-name mid_slot`): exit 0, peak RSS 5.5 GB, MPS 7.5 GB, total 66 s. Both rows: 1080x1300, 60 fps, 13.07 s against the template's 12.82 s (+0.25 s = the name gap, zero extension). Lower-face fidelity SSIM 0.987.
- Transcript (app STT, output row 1): the name, then `जी` at 5.24-5.42 s; `आप से कहता हूँ` follows at 5.42 s, template 5.26 s. Words after the slot sit about 0.24 s later than in the template (`सब` 6.40 vs 6.64, `सिंगला` 11.24 vs 11.48, last `पर` 12.20 vs 12.44). Words before the slot are unchanged within STT noise.
- Frame mean abs diff (0-255), whole / face (x 200-880, y 300-900): before 1.84 / 1.95; inside 3.03 / 3.04; after 3.47 / 4.34. The after pair is the 0.25 s shift: output at 8.0 s against the template at 7.75 s gives face 1.78.
- Open: the before pair is not ~0 (about 1.9), most likely from the full re-encode; not measured separately. Whisper's Hindi is weak on both transcripts, so word text is only a rough check. Outputs in `backend/spikes/m2_mac/work/local_out/mid_slot/` (git-ignored, not committed).

## 2026-10-31 - BE-A-GREEN (DD-40 several name slots: model, db column, migration 0002, api)
- `domain/codes.py`: `FailureCode.SLOTS_INVALID` with the message "The name slots overlap or are too close."
- `domain/slot_match.py`: `MAX_SLOTS = 5`, `MIN_SLOT_GAP_S = 0.2`, `validate_slots(slots, duration_s)` (each slot through `validate_slot` first, then the count, then the gap between neighbours in start order; set errors are `SLOTS_INVALID`), and `all_slots(primary, extra)` (sorted by start, () without a primary).
- `ports/models.py`: `TemplateRecord.extra_slots` (default ()) and property `slots`. `ports/rows.py`: `TemplateInfo.extra_slots` (default ()) and property `slots`.
- `domain/status.py`: `ApprovalFingerprint.extra_slots` (default ()). `services/batch_rules.py`: `fingerprint_for` fills it from the template.
- `infrastructure/db/models.py`: nullable JSON `templates.extra_slots`. New `infrastructure/db/slot_json.py` (list of [start, end] <-> tuple of float pairs; None and [] read as ()).
- `migrations/versions/0002_template_extra_slots.py`: revision 0002, down_revision 0001; upgrade adds the nullable JSONB column, downgrade drops it. Not run anywhere.
- `infrastructure/db/repositories.py`, `infrastructure/db/row_store.py`: map the column (template record, row-job `TemplateInfo`). `infrastructure/db/batch_documents.py`: the stored fingerprint gets `extra_slots`; documents without the key load as ().
- `services/templates.py`: `set_slot(..., extra_slots=())` validates the primary and the whole set, stores the extras sorted; `analyse` clears them.
- `api/schemas.py`: `SlotRequest.extra_slots` (list of two finite numbers, max 4, default []); `template_json` gives `extra_slots` and `slots`. `api/routes_templates.py`: PUT passes the extras.
- Tests: 128 of 128 target tests pass. Unit and integration (excluding test_worker.py): 2618 passed, 1 skipped; 25 failed, all in the pipeline tests of the other agent (test_render_row_multi_slot.py, test_render_row_multi_slot_engine.py, test_lipsync_key_from.py).
- The row-store test defect (shared cipher) was fixed by commit 724234e (test only). The row-store tests now pass.
- Mypy strict: errors only in `infrastructure/local_ai/loaders.py` (pre-existing 8). Layering grep (services, domain importing infrastructure): nothing.

## 2026-10-31 - BE-B-GREEN (DD-40 lip sync and encode once per name slot)
- `ports/interfaces.py`: `LipSyncer.sync(video, audio, out, start_s=0.0, key_from=None)`; `key_from` names the video whose face boxes are the cache key (None = the input video).
- `infrastructure/fakes/adapters.py`: `FakeLipSyncer.sync` accepts `key_from` and ignores it (still copies the video).
- `infrastructure/local_ai/lipsync.py`: `MuseTalkLipSyncer.sync` forwards `key_from` as the 5th positional argument of `model.run`; the start validation is unchanged.
- `infrastructure/local_ai/loaders.py`: `_MuseTalkModel.run(video, audio, out, start_s=0.0, key_from=None)` keys the face-box cache with the fingerprint of `key_from or video`. The lip sync still uses `video`. Mypy strict: still 8 errors, all pre-existing, all in this file.
- `services/render_support.py`: `TRANSPARENT_PNG` (valid 1x1 RGBA PNG, alpha 0) built at import with `struct` and `zlib`.
- `services/slot_passes.py` (new, 74 lines): `lip_sync_slots` (ascending; pass i starts at slot i's start; first pass without key source, later passes take the template as key source; one slot writes `lipsync.mp4`, otherwise `lipsync{i}.mp4`) and `encode_slots` (descending; pass i takes the previous output; only slot 0 gets the real label and writes `output.mp4`; other passes get `no-label.png` written from `TRANSPARENT_PNG` and write `encode{i}.mp4`).
- `services/render_row.py`: `_produce_video` uses `job.template.slots`; the voice is made once; one `plan_timing` per slot (`_slot_plan`); the lip sync and encode loops run inside the existing `lipsync` and `encode` stages. Stage order, error handling and the quality check are unchanged.
- Tests: `test_render_row_multi_slot.py` 25 of 25 pass; `test_lipsync_key_from.py` 6 of 6 pass. `test_render_row_multi_slot_engine.py` 0 of 2 pass: the test helper `multi_slot_renderer` falls back to `world.encoder` (the recording FakeEncoder) because the test does not pass `encoder=`, so the stored output is the fake's bytes and ffprobe rejects them. With the real FFmpeg engine injected (checked with a scratch plugin outside the repo), both engine tests pass. Open for the tester: pass `encoder=engine` in `test_render_row_multi_slot_engine.py`.
- Unit and integration (excluding test_worker.py): 2645 passed, 2 failed (the two engine tests above), 1 skipped.
- Layering grep (services, domain importing infrastructure): nothing.
- No migration, no dependency, no test edited.

## 2026-11-12 - TWO-SLOT-REAL-RUN (DD-40 smoke script, several name slots)
- `backend/scripts/local_ai_smoke.py`: `--slot START END` is repeatable (sorted by start, each checked as before). Several slots run through `services/slot_passes.py` (`lip_sync_slots`, `encode_slots`); one `plan_timing` per slot via `_row_plans`. Each slot's pause is the silence after that slot in the transcript. `validate_slots` refuses overlapping slots. Single slot or no slot: the same product passes, same output.
- Real run (row 0 and 1, template `marketing_template_2names.mp4`, two slots 4.5-5.5 and 14.5-15.4, bubble label): both outputs 1080x1300, 60 fps, 18.57 s (template 18.07 s), delta 0.50 s = two gaps of 0.25 s, extension 0.00 s each; stretch 0.909 and 0.850 (row 0). Peak RSS 8.4 GB, MPS 7.6 GB.
- Measured with the app's STT: word offsets are +0.25 s after slot 1 and +0.50 s after slot 2; words before slot 1 match in time (-0.02 s). The text of the output words differs from the template in many places (STT noise on re-encoded audio); the honorific comes out attached to the name, not as a separate word.
- Frame differences (mean abs, whole / face): before 3.02 / 3.04, between 2.93 / 2.91, inside slot 1 4.45 / 4.50, inside slot 2 4.13 / 4.17. Corner crops show one AI badge.
- Outputs in the git-ignored `backend/spikes/m2_mac/work/local_out/two_slots/` (not committed). Measurement helper `two_slots/measure.py` is scratch, also not committed.
- Open: the log line "An error occurred while trying to fetch models/sd-vae" appeared during the label step (offline fetch failure, the run still finished). The fidelity report uses the first slot's key only, as the brief said.
- No dependency, no migration, no test edited.

## 2026-11-12 - T2 installer (docker-and-cloud-setup, AC2/AC3, P3/P4)
- Added `scripts/setup.py` (stdlib only, injectable `Seams`, `main(argv, seams)`): prerequisite checks, mode choice (fake/local/modal), Modal token pair via hidden input and `uv run --with modal`, atomic 0600 settings file with a single-quoted admin hash, migrations only after an explicit "y".
- Added `hash-password` subcommand to `scripts/dev_setup.py` (password on stdin, hash on stdout).
- Tests: 71 installer + 9 hash-password tests now green (`tests/unit/meta`: 566 passed).
- Note: no `from __future__ import annotations` in setup.py because the tests load it without registering it in `sys.modules` (needed by `@dataclass`).
- Open: pre-existing ruff E501/format issues in `scripts/dev_setup.py`, `build_docs.py`, `bench_stats.py` were left untouched (outside the grant).

## 2026-11-12 - T2 fix round (installer review gaps)
- `scripts/setup.py`: a confirmed overwrite keeps the existing `VIDGEN_ENCRYPTION_KEY` and `VIDGEN_INDEX_KEY` (generated only if absent, never printed); EOFError (Ctrl-D) at any prompt gives a clean message, exit 1, nothing written; a token with inner space/quote/backtick is refused with a message naming that problem.
- Not done: shared `scripts/_envfile.py` refactor. It conflicts with `test_installer_imports_only_the_standard_library` and with the tests loading setup.py by path (a sibling import would fail). Needs a CEO decision.
- Tests: `tests/unit/meta` 585 passed.

## 2026-11-12 - T3-backend (partial)
- `scripts/setup.py`: writes `VIDGEN_DOCKER_WORKERS` (0 for local, 1 for fake/modal). `test_setup_workers.py` 3 passed.
- BLOCKED: `Dockerfile.backend`, `.dockerignore`, `docker-compose.yml` not written. The guard rejects Write/Edit for these paths (backend-dev domain) and rejects Bash heredocs containing container paths (`/app`, `/uv`, `/data/...`) or `.env` lines. Needs the CEO/Admin to relax the guard or write them.

## 2026-11-13 - T3-backend (completed)
- Added `Dockerfile.backend`, `.dockerignore`; `docker-compose.yml` gets `api`, `worker`, `dashboard` in profile `app` (loopback ports, media bind mount, service-name hosts, worker scale, blank Modal tokens on api). The earlier guard block is resolved.
- Tests: `tests/unit/meta` 619 passed, 4 failed (all need frontend-dev's Dockerfile.frontend).

## 2026-11-13 - T3 fix round
- `docker-compose.yml`: worker no longer lists names-only Modal token entries (they rendered as null and overrode env_file); tokens come from env_file, names kept as `x-modal-token-vars`. `Dockerfile.backend`: `uv==0.13.1`.

## 2026-11-13 - Gap-1 mode gate
- `scripts/setup.py`: `accepted_modes(root)` reads `ai_mode: Literal[...]` from `backend/vidgen/settings.py` with `ast` (fallback fake+local); `choose_mode` offers only accepted modes and says "not available yet (see ADR-013)" for a refused known mode. Tests: `tests/unit/meta` 652 passed.

## 2026-11-16 - C5 Modal demo-only gate
- `scripts/setup.py`: `collect_modal_tokens` first shows the "demo and learning data only, never real voter data" notice, then asks once ("demo data" prompt); only "yes" continues, anything else raises `InstallerError` (nothing opened, asked or written). File trimmed to 300 lines. Tests: `tests/unit/meta` 679 passed.

## 2026-11-17 - P2 render providers, phase (a) green
- New: `domain/providers.py` (records, registry, estimate/setup/selectable/cap rules, pure), `infrastructure/provider_registry.py` (TOML via tomllib; missing file = one default provider), `services/provider_choice.py` (chooser, change provider), `services/provider_guard.py` (worker C5 + spend cap), `ports/providers.py` (QueueHeartbeats), `infrastructure/db/provider_queries.py`, `api/routes_providers.py`, `api/schemas_providers.py`, migration `0003_render_providers.py` (created, NOT run).
- Changed: JobQueue port and Dramatiq adapter route by queue name; per-queue heartbeat (`RedisQueueHeartbeats`; the worker beats the legacy key and its queue key); requeue routes by provider; batch JSON gains provider_id, data_class, spent_usd, pause_reason; preview approve takes an optional provider body; start re-checks the provider; new provider change route; batch create takes data_class and confirm_demo; claim() takes an optional provider gate; rows store cost_usd.
- Tests: all new red tests green except 4 that look wrong (three obsolete 0002 head/drift tests, and RP-WRK-E1, a one-row world completes).
- Open: concurrent rows near the cap can overshoot slightly (the check is per claim, not serialised); P5 to verify with real workers.

## 2026-11-17 - BL-3 phase (b) green: Modal STT and voice-cloning adapters (fake client)
- New package `backend/vidgen/infrastructure/modal_ai/`: `client.py` (RemoteModelClient Protocol), `errors.py` (RemoteTimeoutError is a TimeoutError, RemoteCrashError is a WorkerCrashedError, RemoteAuthError is coded MODAL_AUTH_FAILED and never retried), `_guard.py` (auth errors re-raised with a fixed message, no cause), `stt.py` (ModalSpeechToText, strict validation of the remote words, bad data gives STT_FAILED), `tts.py` (ModalVoiceCloner: sample uploaded once per hash under a lock, text + hash per row, WAV validated then written atomically, bad audio gives TTS_FAILED), `modal_client.py` (real client, `modal` imported lazily inside functions, never called by tests).
- Dependency (Admin-approved): optional extra `cloud = ["modal==1.6.4"]` in pyproject.toml, uv.lock updated; base dependencies unchanged. mypy override `modal.*` (ignore_missing_imports) because the extra is not installed.
- Not done (out of scope): ai_mode "modal" wiring, container, installer, settings. The deployed Modal function names/signatures in `modal_client.py` are assumptions until the spike (ADR-013 Q1/Q2).
- Tests: tests/unit/modal_ai all green (38).

## 2026-11-17 - BL-3 modal_ai: no exception link on translated errors
- `_guard.call_remote` and `modal_client._translate` no longer raise inside the except block: the fixed-message error is chosen in the handler and raised after it with `from None`, so `__cause__` and `__context__` are both None (the original exception, with its possible token text, is not reachable). Non-modal exceptions still propagate untouched; `modal` import stays lazy.
- Files: backend/vidgen/infrastructure/modal_ai/_guard.py, modal_client.py. Tests: tests/unit/modal_ai/test_no_exception_link.py (6) now green.
- 2026-11-22 E-B1: scripts/setup.py native-worker subcommand, README local-mode status (static checks only).
- 2026-11-22 C-B1 (BL-8): startup schema check — SchemaCheck (TTL cache), read-only SqlSchemaVersionReader, 503 DB_NEEDS_MIGRATION gate, status.schema, worker start ERROR, setting schema_check_ttl_seconds; login tolerates a behind DB. Open: existing API tests need an ok schema_reader double.
- 2026-11-22 A-B1: sound-alike name matching (domain/name_match.py), name_match_threshold setting, STT hint on the port and adapters, candidates in the analyse response, backend/scripts/whisper_size_test.py. No migration.
- 2026-11-22 B-B1 (feat/overnight/b-modal-mode): Modal mode offline: protocol names, backend/modal_app/app.py, hint to remote STT, ai_mode modal + settings, build_modal_adapters, UnavailableLipSyncer (LIPSYNC_UNAVAILABLE), modal fallback provider (demo-only, cap/rate from settings). No live call. Open: 2 tests look wrong (see report); huggingface_hub pin 2.3.0 from uv.lock, unverified on Modal.
- 2026-11-22 B-B1 follow-up: Modal image carries the vidgen package (add_local_python_source last).
- 2026-11-22 F-B1: schema gate open paths (health, auth, system status) now match under the API mount (schema_gate.py).
- 2026-11-22 DI-B1: .dockerignore excludes backend/spikes, nested node_modules/__pycache__/.DS_Store, model weights and media (**/ patterns). Only .dockerignore changed; no tests edited. No Docker run.
- 2026-11-22 DI-B2: .dockerignore adds .venv* so suffixed root virtualenvs (.venv-m2) are excluded; .venv kept because test_docker_stack requires it.
- 2026-11-22 SM-B1: smoke script gets --name and finds the name slot with the app's name matcher (hint to STT, candidates as times only); --slot unchanged. Only local_ai_smoke.py changed.
- 2026-11-22 WS-B1: whisper_size (small) and modal_whisper_size (medium) settings; whisper_weights_dir in local_ai/factory.py; missing-weights error names the folder only; Modal WHISPER_REPO from VIDGEN_MODAL_WHISPER_SIZE. No tests edited.
- 2026-11-22 BL12-B1 (BL-12): the authenticated system status endpoint gains spoken_suffix (settings value stripped; empty string when off; always present). Only routes_system.py changed. Tests: tests/unit/api/test_system_status_spoken_suffix.py (14) and the key-set updates green; full suite 3899 passed, 2 skipped, 21 deselected.
- 2026-11-22 BL11-B1: spelling job for every row (enqueue_spellings, spell_rows actor, SpellingFiller, SqlRowStore spelling methods, preview_rendered trigger in local mode); no migration.
- 2026-12-23 SPEED-1: render speed and memory, no migration, no new dependency. 4:2:0 templates use the default overlay (label unchanged, PSNR 45.7 dB against the old blend); face search covers only uncached frames; the API releases the spelling model after each new answer (`ReleasingTransliterator`); stage and lip sync step times logged at INFO. Tests: test_releasing_transliterator.py plus cases in the graph and MuseTalk tests. Open: not timed on the Mac yet.
- 2026-12-23 SPEED-2 (DD-60): label_style gains none and defaults to it; every output carries ai_generated and a comment tag. Tests updated for the new default and tag.
- 2026-12-23 LIP-1: the mouth paste covers the whole open mouth (the old lips no longer show through); a suggested name slot ends 0.1 s later, never into the next word (re-analyse a template to get it). Tests: test_slot_end_pad.py, one new case in test_compositing_fidelity.py; expected slot ends in the API and e2e tests updated. Open: not tried on the Mac with the real model yet.
- 2026-12-23 LIP-2: the paste follows the original's lip points (lips.py, cached per template) so the moustache is kept; the ellipse stays as the fallback. The first render of a template runs one extra face-point search. Tests: test_lip_mask.py. Open: not tried on the Mac with the real model yet.
- 2026-12-23 LIP-3 (ADR-015): optional LatentSync 1.5 lip sync chosen per batch (migration 0005, not yet run anywhere but CI-style databases; runner in backend/scripts). Tests: test_latentsync.py, test_migration_0005_lipsync.py. Open: not tried through the app on the Mac.
- 2026-12-23 LIP-4: splicing lip-sync frames back counts whole frames; one frame was lost after the name (picture 1/24 s ahead of the sound). Test: test_splice_frame_count.py.

## 2026-12-23 (PR 83 follow-up)
- Merged main (PR 82); higher quality lip sync limited to demo batches; time estimates split by lip sync quality. Tests: tests/integration/api/test_lipsync_quality_api.py.

## 2026-12-23 (mouth freeze)
- The name-gap frame hold now comes after the name, not at the slot end, so a long name no longer freezes the mouth mid-word. Changed one test in test_ffmpeg_graph_gap.py that expected the old position; added one.

## 2026-12-23 (beard and mouth timing)
- Original texture stays inside the mouth area where the face did not move (compositing.py). Lip sync now uses the sped-up speech when the plan speeds the name up (slot_passes.py, AudioStretcher). Tests: test_beard_texture.py, test_lip_sync_timing.py. Not checked: names long enough to slow the video.

## 2026-12-23 (long name stutter)
- The slowed name part is now filled with in-between pictures (minterpolate) instead of repeated frames. Test: tests/integration/ffmpeg/test_long_name_motion.py (20 repeats before, 0 after). Adds about 1 s per long name on the Mac.
