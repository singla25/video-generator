# GOAL: VidGen Studio

Owner: the Admin. Written by the CEO on 2026-12-07 from `docs/requirements/REQ-001-requirement-tree.md` (confirmed 2026-10-18).
Updated 2026-12-23: the three versions, and no visible AI label (DD-60).
This file says WHAT "finished" means. `docs/STATE.md` says where we are, `docs/ROADMAP.md` the order, `docs/PLAN.md` the next steps, `docs/CHECKPOINTS.md` the proof for each goal,
`docs/PROGRESS.md` what has been done so far.

## The product in one paragraph
One template video plus a sheet of names becomes one personalised video per row. Only the spoken name changes: the voice is cloned,
the lips match, the file is marked AI-generated in its metadata (no visible label, DD-60), and the names are encrypted. An admin uploads, previews one row, approves,
renders, and downloads a folder of MP4s with a manifest. Rendering never runs inside a web request.

## Three versions (set by the Admin on 2026-12-23)
| Version | Meaning | Done when |
|---|---|---|
| **V1: Mac** (focus now) | The project works really well on the Admin's Mac and is good enough to show to other people | Every item in "Version 1 is done when" below |
| **V2: Kaggle** | The same project runs on Kaggle, for demo and learning use with made-up data only. Kaggle's terms allow personal, non-commercial use, and a Kaggle run ends after some hours, so this is a demo, not an always-on service | C-20 to C-26 in `docs/CHECKPOINTS.md` |
| **V3: Paid, only if needed** | Rent or buy a machine when the Mac and Kaggle are not enough | The Admin decides to spend; C-24, C-25, C-35 |

**Real campaign or client work is a separate gate, whatever the version:** licences for every model (C-30), legal sign-off including the AI label (C-37), backups and monitoring (C-35). Real voter data never leaves the Admin's own machines.

### Version 1 is done when
1. A batch of 20 made-up names (the Admin's usual size) finishes in the app on the Mac with no errors and no manual restart.
2. The Admin watches the videos and accepts them: the name is clear and the lips look right.
3. The output checks pass in `enforce` mode on that batch.
4. The Mac stays usable during the run (memory and swap recorded).
5. The real app is backed up and its database is up to date.
6. The Admin signs off the dashboard.
7. Someone new can see it: a current README, a short demo video, one command to start, and an honest list of model licences.
8. Findings from the Mac test and the competitor comparison are fixed or listed as "later" with the Admin's yes.

## What must always stay true (never traded for speed)
- C1 consent gate, C2 AI mark (in the file metadata; a visible label is optional and off, DD-60), C4 audit log, C5 encryption and no personal data in logs or the cloud, C6 only the name slot changes.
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
