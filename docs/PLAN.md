# PLAN: the next steps

Owner: the CEO. Created 2026-12-07. Covers roadmap steps R1 to R5 (`docs/ROADMAP.md`). Each step names who does it, the model, and how we know it is done.
Model rule (DD-58): decisions, audits and reviews by Opus or Fable; building and testing by Sonnet at medium effort.

| # | Step | Who (chat / agent, model) | Done when |
|---|---|---|---|
| P1 | Merge, one at a time with "Create a merge commit": #56, #57, #58, #59, #60, #64, #61, #62; then this PR | Admin | all merged, main CI green |
| P2 | On the Mac: `git pull`; copy `docs/patches/guard.hardened.py` to `.claude/hooks/guard.py`; one normal commit to test it | Admin | guard active, commit works |
| P3 | Schedule the 30-day auto-delete in the worker's periodic jobs (C-10); test first | Developer chat (tester, then backend-dev; Sonnet medium) | a test proves the worker calls `run_retention`; PR green |
| P4 | Real Mac run, 10-20 rows on `vidgen_demo`: count false `OUTPUT_CHECK_FAILED`, check every Qwen spelling, check the per-row download link (C-03, C-06, C-08) | Admin on the Mac; Verifier chat writes the report once the Mac is attached | report in `docs/reports/`; if false failures, set `output_check_mode=log_only` and tune |
| P5 | Doc drift clean-up (R3): `CURRENT-PLAN.md` body replaced by a pointer to `STATE.md` (file kept), TASK-LOG statuses, COVERAGE note | CEO (Sonnet or Haiku writes, CEO reviews) | drift list in the audit closed |
| P6 | Wording the Admin must approve: REQ-001 amended for the bubble label (DD-32/36) and the name gap (DD-34); ADR-010 marked "Accepted with changes" (Qwen instead of IndicXlit, no Demucs) | Admin yes, then CEO | two docs match the code |
| P7 | Design memo for the quality gate Q1, Q2, Q4, Q5 with no new dependency (R5) | Opus sub-agent, then CEO; build later by the Developer chat | memo with test tree; Admin only if a new model is needed |
| P8 | Options memo for G8 (lip-sync weights with a commercial licence) and for a GPU provider usable from India within budget | Opus sub-agent research; Admin decides | two short option tables with costs and licences |
| P9 | Opus re-audit of G1 (C-01 to C-13); update `STATE.md` | Opus sub-agent, CEO | G1 called complete or the gaps listed |

## Chats and what they do now
| Chat | Role | Next task |
|---|---|---|
| CEO (this chat) | Plans, decisions with Opus/Fable, reviews, keeps these five files true | P5 to P9 |
| Developer | Builds features test first (tester, backend-dev, frontend-dev on Sonnet) | P3 after P1 |
| Optimizer | Speed, CI, audits | apt timeout and retry PR; dead-code evidence table (report only) |
| Merger (DevOps) | Branch and PR hygiene | list of merged branches for the Admin to delete (Admin deletes) |
| Verifier | Real runs and QA on the Mac | P4, needs the Mac attached (Remote Control) |

## Not in this plan (waiting for the Admin)
ADR-014 (R6), the cloud provider (R7), G8 build (R8), backups and deployment, legal sign-off.
