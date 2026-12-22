# STATE: where the project is today

Updated: 2026-12-22, from GitHub (`main` at bfad05d, #70) and the full history of the old chats. Update after every merged PR and every real run.
The story so far is in `docs/PROGRESS.md`. Proof for each line is in `docs/CHECKPOINTS.md`.

## Is the project complete?
| Finish line (`docs/GOAL.md`) | Answer | What is left |
|---|---|---|
| **G1 Mac pilot** | **Almost.** The whole flow ran on the Mac with real AI on 2026-11-22 (4 rows, 0 errors). All planned pilot code is merged | One real run of 10-20 rows (C-03, C-06), the dashboard sign-off and the stale Overview numbers (C-08), the guard hook (C-12), and a yes to `dev_up.sh` as the pilot route (C-13) |
| **G2 Cloud render** | **Not built.** Speech-to-text and voice ran by hand on a Kaggle GPU. Lip sync never ran on any GPU. On 2026-12-22 the Admin asked to move the models off the Mac, to Kaggle; a proposal waits for a decision | D1 and D2 below, a GPU (CUDA) path, measurements (C-20 to C-25) |
| **G3 Production** | **No** | licence gate G8 (C-30), quality gate (C-31), ADR-014 (C-32), deployment and backups (C-35), 1,000-row run (C-36), legal sign-off (C-37) |

The audit of 2026-12-07 counted 100 requirement rows: 68 proven by tests, 3 code only, 12 partly, 12 not built, 1 parked, 4 unverified.
Several "proven" AI rows are tested with fake models only. The count has not been redone since; the auto-delete, login and streaming gaps it listed are now closed.

## Main branch
- `main` is at bfad05d (#70). CI is green: python, frontend and e2e. A run takes about 3 to 5 minutes.
- Open: #71 (cloud GPU proposal, docs only) and the PR with this update. #56 to #62 and #64 to #67 merged on 2026-12-21; #68, #69 and #70 on 2026-12-22.
- Branch protection on `main` is **off** (checked through the GitHub API on 2026-12-22).

## Waiting for the Admin
Decisions:
| # | Decision | Recommendation |
|---|---|---|
| D1 | Where should the AI models run instead of the Mac: Kaggle or one rented GPU machine? | The proposal `docs/plans/cloud-gpu-worker.md` ([#71](https://github.com/singla25/video-generator/pull/71)) recommends a rented machine |
| D2 | May the two lip-sync helper weights (face parsing, face detection) leave the Mac for a demo test? DD-31 and ADR-012 allow them only there | Choose (a) or (b) in the same proposal. It blocks lip sync on Kaggle and on a rented machine alike |
| D3 | G8: replace those two parts with YuNet and MediaPipe? This adds the `mediapipe` dependency | Yes. Production needs it anyway (`docs/research/2026-12-07-g8-licence-options.md`) |
| D4 | Accept `scripts/dev_up.sh` as the pilot route? The Docker app cannot analyse a template with local AI | Yes for the pilot, and fix it properly with ADR-014 later |
| D5 | Approve the new wording for REQ-001 and ADR-010 so they match the code | Yes. The exact text is in `docs/research/2026-12-22-p5-drift-and-proposed-wording.md` |
| D6 | Build the quality gate? The memo has 7 open questions | Yes, starting in `log_only` mode (`docs/research/quality-gate-design.md`) |
| D7 | ADR-014: move template analysis out of the web request into the worker | Yes, after the pilot run |
| D8 | Accept names in other scripts? Today only ASCII and Devanagari letters pass, so accented Latin, Arabic, CJK and emoji names are rejected | Keep as it is for Hindi campaigns |
| D9 | Remove the dead code listed in `docs/reports/DEAD-CODE-EVIDENCE-2026-12-07.md` | Yes for the "remove candidate" rows. Row 6 (`validate_rows`) no longer protects the memory test, since #68 moved it |

Chores only the Admin can do:
1. **Revoke the Modal token** that was pasted in an old chat, if that is not done yet. Nothing in the history confirms it.
2. On the Mac: `git pull`, then `cp docs/patches/guard.hardened.py .claude/hooks/guard.py`, then test with one normal commit. The copy in the repository is still the old guard.
3. On the Mac: move `vidgen-backup-before-0003.sql` out of the project folder, if it is still there. It holds data.
4. Turn on branch protection for `main` with `python`, `frontend` and `e2e` required.
5. Delete the old merged branches. The commands are at the end of `docs/PLAN.md`.
6. Watch the dashboard once and sign off the design (C-08).
