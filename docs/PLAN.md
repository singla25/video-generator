# PLAN: the next steps

Updated: 2026-12-23. Versions are defined in `docs/GOAL.md` and ordered in `docs/ROADMAP.md`. This is the project's one to-do list; finished steps move to `docs/PROGRESS.md`.
Model rule: decisions, audits and reviews by Opus or Fable; building and testing by Sonnet at medium effort (DD-58). On 2026-12-23 the Admin asked for the Mac test and competitor threads to use Opus 5.6 at high effort.

## Version 1: where the findings stand
From the [Mac test report](https://claude.ai/artifact/KpucU8pEDEBS9QbNhEk4zQ) (item numbers are the report's) and the [competitor report](https://claude.ai/artifact/JMGkmhnHJipn2SknVpNr1Z).
"Merged" means on `main` with GitHub checks passing. It does not mean seen working on the Mac.

| Finding | Fix | Still to do |
|---|---|---|
| 1. Good videos rejected | #90 merged; #94 (very short names) open | Mac check |
| 2. Mouth freezes during a long name | #89 merged; #96 (mouth runs past a sped-up name) open | watch on real video |
| 3. Batch looks stuck after a crash | #91 merged | repeat the crash test on the Mac |
| 4. First preview slow, too much memory | #92 merged | measure time and memory |
| 5, 7-11, 14, 15, 17 and most small items | #93 merged | open the ZIP's CSV files in Excel |
| 6. Wrong spelling suggestions | #95 open | Mac check |
| 13. Normal names refused | curly apostrophe fixed (#93) | accented names stay rejected (earlier decision) |
| 16. Blurred beards | #96 open | Mac check |
| Unclear names, and hearing them first | #88 merged: up to three tries, listen before rendering | listen; #95 makes the tries stop sooner |

## Version 1: left to do without the Admin
| # | Step | Done when |
|---|---|---|
| W1 | Run the combined `main` on the Mac: `scripts/dev_up.sh`, then `backend/scripts/setup_musetalk.py` (needed since #85) | a preview and a small batch work |
| W2 | Bring #94, #95 and #96 up to date with `main` (all three conflict) and check each on the Mac | ready for the Admin |
| W3 | Mac checks for #88, #90, #91 and #92, one render at a time | results written on each PR |
| W4 | 20-name demo batch in `enforce` mode, recording time, memory and swap (C-03, C-06) | report in `docs/reports/` |
| W5 | Weak mouth movement in the higher-quality option ("Nikhil"). Lip guidance 2.0 was tried: more jitter, no fix | better clips, or the limit written down |
| W6 | Measure the name-heard check on finished videos (#79, off by default) | turned on, or left off with the reason |
| W7 | Replace the non-commercial face models in the higher-quality option (InsightFace) | licensed finder, compared on the Mac. A new dependency needs a yes |
| W8 | Stale Overview numbers after login (BL-10), test first | PR merged |
| W9 | Small items left: "जी" switch on screen, empty folder after deleting a batch, IDs "A/14" and "A_14" counted as one | PR merged |
| W10 | From the competitor report, after the voice and mouth work: remember corrected spellings, a recording guide for templates, a quality report per batch | built, or left with the reason |
| W11 | Showable: bring the README up to date with the new screens, make a demo video from made-up data, list model licences | Admin has watched and read them |

## Version 1: needs the Admin
| # | What | Why |
|---|---|---|
| A1 | Merge #94, #95 and #96 once they are checked | merges into `main` need a yes |
| A2 | Watch the demo videos and say if the name and lips are good enough | only the Admin can accept quality |
| A3 | Say yes to backing up and updating the real app's database (migrations 0004 and 0005) | it holds real data |
| A4 | Sign off the dashboard design (C-08) | |
| A5 | Decide whether the GitHub repository stays public | visitors can read the internal notes and plans |

Claude's defaults, which stand unless the Admin says otherwise: `scripts/dev_up.sh` stays the way to run Version 1 (the Docker app fix, ADR-014, waits), and the pause after the name stays (DD-34).
Later, when convenient: approve the REQ-001 and ADR-010 wording.
Optional: try the same names in BHuman and Gan.ai free videos for a blind comparison (needs the Admin's accounts).

### Chores on the Mac (Admin)
- Apply the hardened guard: `cp docs/patches/guard.hardened.py .claude/hooks/guard.py`, then test one commit.
- Turn on branch protection for `main` (`python`, `frontend`, `e2e`).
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
