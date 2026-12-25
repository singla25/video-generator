# PLAN: the next steps

Updated: 2026-12-24. Versions are defined in `docs/GOAL.md` and ordered in `docs/ROADMAP.md`. This is the project's one to-do list; finished steps move to `docs/PROGRESS.md`.
Model rule: decisions, audits and reviews by Opus or Fable; building and testing by Sonnet at medium effort (DD-58). On 2026-12-23 the Admin asked for the Mac test and competitor threads to use Opus 5.6 at high effort.

## Version 2: first step
The Admin closed Version 1 on 2026-12-24 and moved better lip sync to Version 2: test a stronger online lip sync model on an AI-made demo video (V2.0 in `docs/ROADMAP.md`), with made-up names only. No real person's data goes to an online service without a new decision by the Admin. The Kaggle work (V2.1 onwards) stays. The Version 1 lists below are kept as open items, not a to-do for now.

## Version 1: where things stand
Findings from the [Mac test report](https://claude.ai/artifact/KpucU8pEDEBS9QbNhEk4zQ) and the [competitor report](https://claude.ai/artifact/JMGkmhnHJipn2SknVpNr1Z) are fixed by #88 to #96, and later faults by #99 to #105 and #98 (all merged).
A full run of 20 made-up names on the Mac, at `main` 0d641e4 (before #102), passed with the output check enforced. It was judged by tools, not by ear. See `docs/STATE.md`.

## Fixes from the 2026-12-24 test round
Not started. Numbers are from `docs/reports/TEST-REPORT-2026-12-24.md`: 1 (row time limit), 2 (login lock), 3 (half-cut video), 4 (log out button) first, then 5 to 14. Defect 8 (`pillow` upgrade) needs the Admin's yes.

## Version 1: left to do without the Admin
| # | Step | Done when |
|---|---|---|
| W2 | Spelling: "Stuti" is suggested as "स्टूति" instead of "स्तुति" | fixed, test first |
| W3 | "Fatima" and "S. K." still start slightly wrong | fixed, or the limit written down |
| W4 | Write up the 20-name run in `docs/reports/`, with time, memory and swap (C-03, C-06) | report merged |
| W5 | Repeat the crash test on the Mac (#91); open the ZIP's CSV files in Excel (#93) | results written down |
| W6 | Weak mouth on very short names in the higher-quality option: mostly the model's limit. More surrounding speech helps but is over 3 times slower (one try) | the Admin accepts the limit, or a better way is found |
| W7 | Measure the name-heard check on finished videos (#79, off by default) | turned on, or left off with the reason |
| W8 | Stale Overview numbers after login (BL-10), test first | PR merged |
| W9 | Small items: "जी" switch on screen, empty folder after deleting a batch, IDs "A/14" and "A_14" counted as one | PR merged |
| W10 | From the competitor report: remember corrected spellings, a recording guide for templates, a quality report per batch | built, or left with the reason |
| W11 | Showable: check the README against the new screens, list model licences | Admin has read them |

## Version 1: needs the Admin
| # | What | Why |
|---|---|---|
| A1 | Watch the demo video (1 min 42 s) and listen to the result clips | only the Admin can accept quality |
| A2 | Watch one higher-quality video made after #98 (MediaPipe face finder) | only checked in still frames so far |
| A3 | Sign off the dashboard design (C-08) | |
| A4 | Turn on branch protection for `main` (`python`, `frontend`, `e2e`) | stops a red change reaching `main` |
| A5 | Decide whether the GitHub repository stays public | visitors can read the internal notes and plans |

Claude's defaults, which stand unless the Admin says otherwise: `scripts/dev_up.sh` stays the way to run Version 1 (the Docker app fix, ADR-014, waits), and the pause after the name stays (DD-34).
Templates added before #99 keep their old name slot: upload them again, or move the slot's end to after the "जी".
Later, when convenient: approve the REQ-001 and ADR-010 wording.
Optional: try the same names in BHuman and Gan.ai free videos for a blind comparison (needs the Admin's accounts).

### Chores on the Mac (Admin)
- Apply the hardened guard: `cp docs/patches/guard.hardened.py .claude/hooks/guard.py`, then test one commit.
- Revoke the Modal token pasted in an old chat, if not done.
- Move `vidgen-backup-before-0003.sql` out of the project folder, if still there.
- Delete old merged branches (commands below).

## Version 2 and 3
Not started. See `docs/ROADMAP.md`. The Kaggle proposal is `docs/plans/cloud-gpu-worker.md`.

## Small backlog
- `frontend/src/pages/PlaceholderPage.tsx` is unused since #93 (deleting it needs the Admin's yes).
- A second changing word, such as a city (competitor report): changes the project's goal, so later.
- Names in other scripts (accented Latin, Arabic, CJK, emoji) are rejected today. Keep unless the Admin wants them (was D8).
- Remove the dead code in `docs/reports/DEAD-CODE-EVIDENCE-2026-12-07.md` (was D9, needs the Admin's yes).
- The first auto-delete pass runs while the worker starts, so a very large backlog could delay a shutdown (noted in #69).
- Clean up the Docker test images `vidgen-t3test-*` in the test teardown (proposed, never started).
- Skip the heavy CI jobs for docs-only PRs. Decide after branch protection is on.
- Logging out does not revoke a copied cookie. It expires after 120 minutes. A real revoke list needs a migration.

## Clean-up commands (Admin, on the Mac)
Every branch below was checked on 2026-12-22: its PR is merged, or its work reached `main` through another PR (#27, #29, #31 or #70).
Deleting a branch cannot be undone from GitHub's branch list, so run this only when no other work is using them.

```bash
cd ~/Developer/video-generator && git fetch origin
git push origin --delete chore/bump-opentelemetry-api chore/bump-react-router chore/gitignore-sensitive-files chore/gitignore-worktrees chore/nginx-limit-and-headers ci/apt-timeout-retry ci/cache-e2e-installs ci/faster-pipeline claude/exciting-cannon-t53afd claude/planner-p5-drift claude/planner-p8-research claude/planner-setup claude/youthful-sagan-bhedtv docs/ceo/current-plan docs/ceo/dashboard-run-findings docs/ceo/dev-up-first-run docs/ceo/kaggle-results docs/ceo/park-modal-kaggle docs/ceo/plan-update-2026-12-03 docs/guard-hardening-patch docs/readme-additions docs/readme-local-mode docs/readme-performance-demo-run feat/backend/retention-schedule feat/multi-slot feat/overnight/a-name-detection feat/overnight/b-modal-mode feat/overnight/c-schema-check feat/overnight/d-docs feat/overnight/e-docker-local feat/overnight/f-gate-prefix feat/show-spoken-suffix feat/spellings-all-rows feat/whisper-size-setting fix/backend/bl14-followups fix/dockerignore-context fix/login-brake-empty-database fix/session-lifetime-120-min fix/smoke-script-matcher fix/upload-feedback integration/overnight optimizer/baseline optimizer/dead-code-evidence optimizer/report-round-1 optimizer/report-round-2 optimizer/report-round-3 optimizer/report-round-4 optimizer/report-round-5 optimizer/report-round-6 perf/fast-retry-delay-in-tests perf/lazy-chart perf/pytest-xdist perf/stream-template-fetch test/backend/ac4-real-path
git fetch --prune origin
```

`claude/determined-volta-y6fkql` is not in the list. It is an older draft of the round 1 report that differs from the one in `main`; delete it only if you do not want that draft.
The finished worktrees `bl14`, `bl14b`, `ac4`, `retention` and `pr70` were in an old cloud session, not on the Mac. For worktrees on the Mac, run `git worktree list` first.
