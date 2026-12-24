# ADR-016 — Finished videos are kept until deleted

## Status
Accepted (Admin, 2026-12-24). Replaces the 30-day removal of finished batches (A8, B12) and the
rule that a template in use by any batch cannot be deleted (DD-37).

## Context
Finished videos disappeared 30 days after their batch ended, and a template could not be deleted
without first deleting its batches and therefore their videos.

## Options
| Option | Pros | Cons |
|--------|------|------|
| Keep videos until the user deletes them (soft delete, 30 days in Deleted) | Matches how the videos are used | Names and IDs, and disk use, stay longer |
| Keep the 30-day auto-removal, via Deleted | Less data held | Old videos still vanish |

## Decision
The first. `templates`, `batches` and `batch_rows` gain a nullable deletion time (migration 0006).

- A deleted template is hidden. Its files stay while a batch refers to it, so rows can still be
  corrected and remade; they go with the last such batch.
- A deleted batch with videos is hidden and its videos move to Deleted. It goes for good with the
  last of them.
- A video left in Deleted for `retention_days` (30) loses its file for good.
- Drafts and finished batches without videos still expire. An overdue paused batch with videos is
  cancelled, not deleted.

## Consequences
Personal data is held as long as the videos are. Disk use grows until the user deletes videos.
