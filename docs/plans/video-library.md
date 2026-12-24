# Plan — Videos page, and templates that can be deleted

Status: Approved by the Admin on 2026-12-24. Decision: `docs/decisions/ADR-016-video-library-soft-delete.md`.

## Acceptance criteria
1. A template can be deleted unless a RUNNING or PAUSED batch uses it; videos made from it stay.
2. The Videos page has a Current and a Deleted list of finished videos.
3. Deleting a video moves it to Deleted; it can be restored for 30 days, then it is removed for good.
4. Deleting a batch moves its videos to Deleted.
5. Finished videos are never removed by age.

## Test cases
`tests/integration/api/test_video_library.py`, `tests/frontend/unit/videos.test.tsx` and the last
case of `tests/frontend/e2e/full-flow.spec.ts`.

## Migration (needs its own approval to run)
0006, three new nullable columns and a changed unique index on template names. Back up first.
