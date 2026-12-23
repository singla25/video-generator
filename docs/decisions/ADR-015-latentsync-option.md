# ADR-015: LatentSync 1.5 as an optional, per-batch lip sync

Date: 2026-12-23. Status: accepted by the Admin ("Add as a quality option").

## Context
MuseTalk's mouth is blurry and barely opens. A trial of LatentSync 1.5 on the Admin's Mac looked
clearly better, at about 1 minute and 19 GB per name (MuseTalk: seconds, about 16 GB).

## Decision
- A batch is created with `lipsync_quality` `standard` (MuseTalk, default) or `high` (LatentSync).
  Its preview and rows use the same one. Migration 0005 adds the column.
- LatentSync runs as a child process in its own virtualenv: its libraries clash with the app's, so
  no app dependency changes. The child gets none of the app's environment.
- The app's models are released before it starts; they load again on the next use.
- Offered only when `VIDGEN_LATENTSYNC_DIR` is set in local mode.

## Consequences
InsightFace face models are non-commercial research only: this option is for learning use until
they are replaced or licensed. A batch asking for `high` where it is not set up fails with
`LIPSYNC_UNAVAILABLE`, never with a silently lower quality.

Undo: unset the setting. Stored `high` batches that still have rows to render then fail.

## Added 2026-12-23 (face finder)
InsightFace is replaced by MediaPipe (`backend/scripts/latentsync_face.py`), so the consequence
above about its face models no longer applies. The demo and learning limit below stays until the
Admin lifts it.

## Added 2026-12-23
- The higher quality option is accepted only for demo or learning batches, because the face
  models are licensed for non-commercial research only.
- Time estimates use only finished rows rendered with the same lip sync quality.
