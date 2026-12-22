# PLAN: the next steps

Updated: 2026-12-22. Covers roadmap steps R2 to R7 (`docs/ROADMAP.md`). This is the project's one to-do list; finished steps move to `docs/PROGRESS.md`.
Model rule (DD-58): decisions, audits and reviews by Opus or Fable; building and testing by Sonnet at medium effort.

## Now: finish the Mac pilot (G1)
| # | Step | Who | Done when |
|---|---|---|---|
| N1 | On the Mac: `git pull`, apply the guard, move the old database backup out of the project folder | Admin | guard active, one normal commit works |
| N2 | Real run of 10-20 **demo** rows on `vidgen_demo` with `scripts/dev_up.sh` (steps below) | Admin, or a thread connected to the Mac | report in `docs/reports/`; C-03 and C-06 updated |
| N3 | Fix the stale numbers on the Overview page after login (BL-10), test first | tester, then frontend-dev | PR merged |
| N4 | Look at the dashboard during N2: design sign-off (C-08), and check that each finished row shows its download link (BL-9) | Admin | yes or a list of changes |
| N5 | Approve the REQ-001 and ADR-010 wording (D5), then edit both files | Admin yes, then a docs PR | documents match the code |
| N6 | Re-audit C-01 to C-13 with a strong model | audit thread | G1 called complete, or the gaps listed |

### How to do the real run (N2)
1. Close other apps. The local AI needs up to about 20 GB and the last run used 15 GB of swap.
2. `docker compose up -d` (PostgreSQL and Redis only).
3. `ENV_FILE=.env.demo DB_NAME=vidgen_demo VIDGEN_AI_MODE=local scripts/dev_up.sh`. Never use the `vidgen` database for a test: it holds real data.
4. Upload the demo template and a sheet of 10-20 made-up names, preview, approve, run.
5. Write down: false `OUTPUT_CHECK_FAILED` rows, wrong Qwen spellings, time per row, peak memory and swap.
6. `scripts/dev_down.sh`. If good videos were rejected, set `VIDGEN_OUTPUT_CHECK_MODE=log_only` and tune the limits.

## Next: move the AI off the Mac (G2, demo data only)
On 2026-12-22 the Admin asked to run the models on Kaggle instead of the Mac and to reach a deployment stage. Kaggle's quoted terms
allow only personal, non-commercial use, so the Admin chose to **ask Kaggle for written permission first** (DD-59). Nothing is built or
rented until then. Details: `docs/plans/cloud-gpu-worker.md` ([#71](https://github.com/singla25/video-generator/pull/71)).
| # | Step | Who | Done when |
|---|---|---|---|
| K0 | Send the question to Kaggle. The text is drafted for the Admin in the project thread "Plan Kaggle deployment" | Admin | Kaggle's written answer is recorded as a DD entry |
| K0b | Decide what to do about the lip-sync weights (D2) | Admin | recorded as a DD entry |
| After a yes | Steps for the Kaggle route | planning thread | the Admin approves them |
| After a no | Go back to the options in the plan, including renting a GPU | Admin | a new choice is recorded |

## Later (each needs a decision first)
| # | Step | Needs |
|---|---|---|
| L1 | Build the quality gate (5-6 days estimated, plus a calibration run) | D6 |
| L2 | Swap the lip-sync parts for licensed ones (G8) | D3 |
| L3 | Move template analysis into the worker (ADR-014) | D7 |
| L4 | Production: deployment, backups, monitoring, 1,000-row run, legal sign-off | G1 and G2 done, Admin |

## Small backlog
- **BL-13:** a screen to review and edit the spoken spellings before a batch starts. Design idea in `docs/plans/bl11-spellings-for-all-rows.md`.
- A per-template switch for the spoken "जी" (needs a migration).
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
