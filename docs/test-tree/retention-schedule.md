Feature: Scheduled 30-day retention in the worker (P3, C-10)
Tests: tests/unit/worker/test_retention_wiring.py, tests/integration/api/test_retention_schedule.py

├── Scenario: Setting retention_interval_seconds
│   ├── ✅ Positive
│   │   ├── R-P1 default 3600, retention_days default 30 (test_retention_interval_defaults_to_one_hour_and_days_to_thirty)
│   │   └── R-P2 VIDGEN_RETENTION_INTERVAL_SECONDS is read (test_retention_interval_is_read_from_the_environment)
│   ├── ❌ Negative
│   │   └── R-N1 0, -1, -0.5 rejected (test_non_positive_retention_interval_is_rejected)
│   └── ⚠️ Edge: none
│
├── Scenario: Worker schedule (build_periodic_tasks)
│   ├── ✅ Positive
│   │   ├── R-P3 three tasks in order requeue, cleanup, retention, own intervals (test_three_tasks_in_order_with_their_intervals, test_default_intervals_are_five_minutes_then_two_hours)
│   │   ├── R-P4 missing jobs default to the real builders with the right arguments (test_missing_jobs_default_to_the_real_builders)
│   │   └── R-P5 starting the retention task calls run_retention (test_the_schedule_runs_run_retention_when_the_retention_task_starts)
│   ├── ❌ Negative: none
│   └── ⚠️ Edge
│       └── R-E1 stop() leaves no thread and no further calls (test_stopping_the_tasks_leaves_no_thread_running)
│
├── Scenario: build_retention_job with a service
│   ├── ✅ Positive
│   │   ├── R-P6 returns the count (test_job_calls_run_retention_and_returns_the_count)
│   │   └── R-P7 INFO log with count only when above zero (test_job_logs_the_count_at_info_when_batches_were_deleted)
│   ├── ❌ Negative
│   │   ├── R-N2 RuntimeError/OSError/ValueError: ERROR log with type, no name or path, returns 0 (test_job_never_raises_logs_the_error_type_and_returns_zero)
│   │   └── R-N3 task keeps ticking after failing runs (test_the_task_keeps_ticking_after_a_failing_run)
│   └── ⚠️ Edge
│       ├── R-E2 zero deleted: no INFO log (test_job_is_silent_when_nothing_was_deleted)
│       └── R-E3 KeyboardInterrupt is not swallowed (test_job_does_not_swallow_a_keyboard_interrupt)
│
├── Scenario: Real DB-backed retention via the job
│   ├── ✅ Positive
│   │   ├── R-P8 old batch: rows, files, audit actor system reason retention (test_an_old_batch_is_deleted_with_rows_files_and_a_system_audit_entry)
│   │   ├── R-P9 just inside kept, just outside deleted (test_a_batch_just_inside_the_period_is_kept_and_one_just_outside_goes)
│   │   ├── R-P10 retention_days from settings (test_the_retention_period_comes_from_settings)
│   │   └── R-P11 idempotent: second run 0, no new audit (test_running_the_job_twice_deletes_once_and_audits_once)
│   ├── ❌ Negative
│   │   ├── R-N4 one batch's storage failure does not stop the rest (test_a_storage_failure_on_one_batch_does_not_stop_the_others)
│   │   └── R-N5 service failure logged, job returns 0 (test_a_database_failure_is_logged_and_the_job_returns_zero)
│   └── ⚠️ Edge
│       ├── R-E4 batch deleted by someone else mid-run is skipped (test_a_batch_deleted_by_someone_else_between_listing_and_deleting_is_skipped)
│       ├── R-E5 zero batches (test_no_batches_at_all_returns_zero_and_audits_nothing)
│       ├── R-E6 files already gone (test_empty_storage_root_is_fine_when_the_files_are_already_gone)
│       ├── R-E7 very large retention_days keeps all (test_a_very_long_retention_period_keeps_everything)
│       └── R-E8 unicode/emoji folder names cleaned (test_unicode_folder_names_are_cleaned_from_disk)

Notes: the job uses the system clock, so the boundary uses a one-minute margin; the exact boundary is
covered with a fake clock in tests/integration/api/test_batches_delete_retention.py.
