# GOAL: VidGen Studio

Owner: the Admin. Written by the CEO on 2026-12-07 from `docs/requirements/REQ-001-requirement-tree.md` (confirmed 2026-10-18).
Updated 2026-12-22: cloud request (G2) and how we work.
This file says WHAT "finished" means. `docs/STATE.md` says where we are, `docs/ROADMAP.md` the order, `docs/PLAN.md` the next steps, `docs/CHECKPOINTS.md` the proof for each goal,
`docs/PROGRESS.md` what has been done so far.

## The product in one paragraph
One template video plus a sheet of names becomes one personalised video per row. Only the spoken name changes: the voice is cloned,
the lips match, the video carries an "AI-generated" label, and the names are encrypted. An admin uploads, previews one row, approves,
renders, and downloads a folder of MP4s with a manifest. Rendering never runs inside a web request.

## Three finish lines
"Complete" is not one thing. We track three, because the answer is different for each.

| Level | Meaning | Done when |
|-------|---------|-----------|
| **G1: Mac pilot** | The Admin can run real batches on the Admin's own Mac (local AI) | Every pilot criterion in `docs/CHECKPOINTS.md` (C-01 to C-13) is PROVEN |
| **G2: Cloud render** | The same batches can run on a rented or free GPU, with the demo-data-only rule (C5) | Every cloud criterion (C-20 to C-26) is PROVEN. On 2026-12-22 the Admin asked to move the AI models off the Mac, to Kaggle. They chose to ask Kaggle for written permission first (DD-59), so nothing is built until Kaggle says yes |
| **G3: Production** | Real campaign data may be processed | G1 and G2 done, plus the licence gate G8 (no weight without a commercial licence), backups, monitoring, and a legal sign-off by the Admin (C-30 to C-37) |

## What must always stay true (never traded for speed)
- C1 consent gate, C2 AI label (style is the Admin's choice, DD-32/36), C4 audit log, C5 encryption and no personal data in logs or the cloud, C6 only the name slot changes.
- Voter data never goes to a third party. Cloud runs use made-up demo data only.
- Models are self-hosted. No weight without a licence line in ADR-012. Pilot-only weights stay on the Admin's Mac (DD-31).
- Nothing is called "done" without a named test or a recorded real run (see `docs/CHECKPOINTS.md`).

## Targets that are NOT yet measured (do not claim them)
- 100 or more videos per hour per GPU (REQ NFR). The Mac does about 15 to 17 s per row warm and 45 to 109 s for a preview (FIRST-DASHBOARD-RUN). MuseTalk was never timed on a GPU.
- First preview under 2 minutes on a GPU. Measured only on the Mac (109 s cold, 45 s warm).

## Out of scope
WhatsApp or SMS delivery, payments, a mobile app, other languages, editing any word other than the name, multi-user roles.

## How we work (short)
The Admin decides what the product is, anything that spends money or touches real data, merges into `main`, migrations, dependency changes, architecture and ADR changes, deleting files, and the constitution (`CLAUDE.md`).
Work happens in the project's threads: the main chat hands out tasks and answers in a few lines, and each thread does one piece of work.
Claude decides the rest, using the strongest model for decisions and reviews and Sonnet (medium) for building and testing (DD-58).
