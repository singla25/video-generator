# STATE: where the project is today

Updated: 2026-12-07 by the CEO. Update after every merged PR and every real run. Evidence: `docs/reports/REQUIREMENTS-AUDIT-2026-12-07.md`.

## Is the project complete?
| Finish line (`docs/GOAL.md`) | Answer | Blocking |
|---|---|---|
| **G1 Mac pilot** | **Almost.** The whole flow ran on the Mac with real AI (2026-11-22, 4 rows, 0 errors) | auto-delete never scheduled (C-10); real check of output checks and Qwen spellings (C-03, C-06); design sign-off (C-08); Docker app cannot analyse templates in local mode, `dev_up.sh` works (C-13); PRs #59, #60, #64 not merged |
| **G2 Cloud render** | **No, parked.** Modal code exists behind a flag, tested only with a fake client. Kaggle was a manual timing tool for voice and speech, not a render worker. Lip sync never ran on a GPU | provider choice (budget, works from India), CUDA path, shared storage, measurements (C-20 to C-25) |
| **G3 Production** | **No** | licence gate G8 (C-30), quality gate Q1-Q5 (C-31), ADR-014 (C-32), deployment and backups (C-35), legal sign-off (C-37) |

Audit counts (100 requirement rows): 68 proven by tests, 3 code only, 12 partly, 12 not built, 1 parked, 4 unverified. Several "proven" AI rows are tested with fake models only.

## Main branch
`main` at 757aa95 (#63, react-router fix). CI green. Whole CI run about 4 min (was 11 min before the parallel tests).

## Open pull requests (all CI green when last checked, none merged)
#56 plan update · #57 ignore `.worktrees/` · #58 stream the template per row · #59 session 120 min · #60 login brake · #61 lazy chart · #62 e2e install cache · #64 BL-14 follow-ups (log-only mode, ffprobe error, temp age 24 h) · this PR (control files and audit).

## Chats (checked 2026-12-07)
| Chat | State |
|---|---|
| Developer | Idle. #64 green, waits for merge |
| Optimizer | Asked for: apt timeout and retry PR (yes), dead-code table (report only, yes). Held: CI path filters, ADR-014, deletions |
| Merger | Idle. 12 merged branches safe to delete, 4 unmerged branches to review (the Admin deletes) |
| Verifier | Blocked: needs the Mac attached for real runs |

## Waiting for the Admin
1. Merge the green PRs (PLAN P1) and apply the guard (P2).
2. The Mac run of 10-20 demo rows (P4).
3. Yes or no: REQ-001 and ADR-010 wording to match the code (P6).
4. Later decisions: G8 option, GPU provider, ADR-014, legal sign-off.
5. Security: revoke the Modal token that was pasted in an earlier chat, if not done.
