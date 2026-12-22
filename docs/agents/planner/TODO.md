# Planner TODO

> **Closed on 2026-12-22.** The to-do list is now `docs/PLAN.md` and open decisions are in `docs/STATE.md`. The Planner chat has ended.
> The table below is kept as history. P1, P3, P5, P7 and P8 are done; P2, P4, P6 and P9 moved to `docs/PLAN.md`.

Owner: Planner chat. Source: `docs/PLAN.md` (P1-P9) and `docs/STATE.md` ("Waiting for the Admin"). Created 2026-12-07.
Status: open · doing · blocked · done.

## From the plan (`docs/PLAN.md`)
| ID | Task | Owner | Status | Blocked by |
|----|------|-------|--------|------------|
| P1 | Merge #56, #57, #58, #59, #60, #64, #61, #62, then PR #65 (merge commit, one at a time) | Admin | open | Admin |
| P2 | On the Mac: pull, copy `docs/patches/guard.hardened.py` to `.claude/hooks/guard.py`, test with one commit | Admin | open | P1 |
| P3 | Schedule the 30-day auto-delete in worker periodic jobs (C-10), test first | Developer chat | open | P1 |
| P4 | Real Mac run, 10-20 rows on `vidgen_demo` (C-03, C-06, C-08); Verifier writes report | Admin + Verifier | blocked | Mac attached |
| P5 | Doc drift clean-up (CURRENT-PLAN pointer, TASK-LOG, COVERAGE) | Planner for CEO | done on branch claude/planner-p5-drift; REQ-001/ADR-010 wording waits for Admin (P6) | PR review |
| P6 | REQ-001 and ADR-010 wording (bubble label, name gap, Qwen, no Demucs) | Admin yes, then CEO | open | Admin yes |
| P7 | Design memo for quality gate Q1, Q2, Q4, Q5 (no new dependency) | Opus sub-agent, CEO | memo written (docs/research/quality-gate-design.md); 7 open Admin questions; build later by Developer chat | |
| P8 | Options memos: G8 licensed lip-sync weights; GPU provider usable from India within budget | Opus research, Admin decides | memos written (branch claude/planner-p8-research); Admin decision open | Admin |
| P9 | Opus re-audit of G1 (C-01 to C-13), update STATE | Opus sub-agent, CEO | open | P3, P4, P5 |

## Waiting for the Admin (`docs/STATE.md`)
| # | Item | Status |
|---|------|--------|
| A1 | Merge the green PRs and apply the guard (P1, P2) | open |
| A2 | Mac run of 10-20 demo rows (P4) | open |
| A3 | Yes/no on REQ-001 and ADR-010 wording (P6) | open |
| A4 | Later decisions: G8 option, GPU provider, ADR-014, legal sign-off | open |
| A5 | Security: revoke the Modal token pasted in an earlier chat, if not done | open |

## Planner's own queue
Empty. Tasks arrive only from the CEO session. Likely first: P7 and P8 research memos in `docs/research/`.
