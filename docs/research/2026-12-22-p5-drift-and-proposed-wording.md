# P5 doc drift clean-up: result and wording for the Admin

Date: 2026-12-22. By: Planner. Source list: `docs/reports/REQUIREMENTS-AUDIT-2026-12-07.md`, section 3 (items 1-18).

## Done in this PR (no Admin approval needed)
| Audit item | Action |
|-----------|--------|
| 1-4, 18 | `docs/plans/CURRENT-PLAN.md` body replaced by a pointer to `docs/STATE.md` and the other control files. File kept. Old text is in git history |
| 5, 6, 7 | `TASK-LOG.md`: BL-2, BL-3, BL-4, BL-5, BL-6, BL-8 "Merged" column now says merged (PR #24 / #25 / #27); BL-11 (PR #39) and BL-12 (PR #38) marked merged; BL-14 was already marked merged |
| 8 | BL-9 row: kept as backlog but notes the per-row link exists; real-run check decides (PLAN P4) |
| 12, 13 | `COVERAGE.md`: note at the top says it is historical, AC17 is not scheduled, and "AC9" in the last section is the providers AC |

## Not done: needs a decision or belongs to another owner
| Audit item | Why left |
|-----------|----------|
| 9, 10 | `m2-real-ai.md` and `m2-local-real-ai.md` (Demucs wording, G3-G7 table). Plan documents; the CEO decides whether to amend |
| 11 | ADR-010: Admin yes needed (below) |
| 14, 15 | REQ-001: Admin yes needed (below) |
| 16 | `g8-licence-gate.md` and DD-31 still list Demucs. Amended when the Admin decides G8 (C-30) |
| 17 | DD-34 sentence about the music bed. DD-text belongs to the CEO |

## Proposed wording: waiting for the Admin's yes (nothing changed)

**REQ-001, C2 (line 69).** Now: `C2 "AI-Generated / एआई-जनित" label, top ≥10 %, every frame [M1];`
Proposed: `C2 "AI-Generated / एआई-जनित" label on every frame. Style is the Admin's choice (DD-32, DD-36): default is a see-through bubble in the bottom-right corner; the optional band style (label_style = band) covers at least 10 % of the frame height [M1];`
(The same change applies to the matching Q8 and AC10 text, wherever it says "top, at least 10 % of the frame".)

**REQ-001, D16 (line 24) and R6.1 (line 55).** Now: `Duration rule = template + delta ±50 ms.`
Proposed: `Duration rule = template + name delta + name gap (name_gap_s, default 0.25 s, DD-34), ±50 ms.`

**ADR-010, Status (line 4).** Now: `Proposed (provisional), drafted by the CEO ... Final acceptance needs a full component-licence audit (M2 task G1) and a quality spike on a GPU ...`
Proposed: `Accepted with changes (Admin, <date>). Licence audit G1 done 2026-10-28 (see audit section). Changes against the original decision: transliteration uses Qwen3-4B instead of AI4Bharat IndicXlit; source separation (Demucs) is not built or used. Three weights are pilot-only (DD-31) until G8.`

**ADR-010, Decision (line 32).** Now: `faster-whisper + IndicXlit + Chatterbox-Multilingual (Hindi) + MuseTalk + Demucs, each behind its existing port.`
Proposed: `faster-whisper + Qwen3-4B (spelling) + Chatterbox-Multilingual (Hindi) + MuseTalk, each behind its existing port. IndicXlit and Demucs were dropped (see Status).`

Open question for the Admin: should Demucs stay on the "not built" list as a future option for keeping a music bed under the name slot (CHECKPOINTS C-04), or be struck out?
