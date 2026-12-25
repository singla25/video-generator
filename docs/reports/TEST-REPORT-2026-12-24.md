# Test report, 2026-12-24 (Version 1)

Code tested: `main` at a546b74 (includes #110). All names are made up. No real person's data was used.

Two places were used:
- **Cloud:** Linux, 4 CPU cores, no GPU, fake AI, throwaway databases.
- **Mac:** Apple M4 Pro, 24 GB, macOS 27.3.1, FFmpeg 9.0.2, Python 3.11, real local AI, a throwaway database, through the API (not the dashboard screens). Template: an AI-made presenter, 768x1344, 10.1 s.

## Verdict
The main flow works with real AI: 20 of 20 made-up names passed the output checks. Nothing lost data in the recovery tests. **14 defects are listed below; fix 1 to 4 before other people rely on the app.** Nobody listened to the names or judged the lips in this round, and no outside user has tried it.

## The 25 types of testing
| # | Type | Result | What was done |
|---|---|---|---|
| 1 | Unit | Passed | 3,504 backend and 753 dashboard tests |
| 2 | Integration | Passed | 1,515 tests with real Postgres, Redis and FFmpeg |
| 3 | System | Passed | Whole app in fake mode (cloud) and with real AI (Mac) |
| 4 | End-to-end | Passed | 50 Playwright tests (28 skipped by design: the main flow runs on desktop only), 5 Python tests (2 Docker tests skipped), one real-AI flow |
| 5 | User acceptance | **Not done** | Needs you or a client. Checklist below |
| 6 | Smoke | Passed | Mac: analysis 2.5 s, first preview 38.6 s, one video in 13.3 s |
| 7 | Sanity | Passed | Short names and higher-quality lip sync (the last change, #110) ran on the Mac |
| 8 | Regression | Passed | Every existing test suite re-run |
| 9 | Performance | Measured | See the numbers below |
| 10 | Load | Passed for a few users | Up to 20 at once stay under 0.5 s (P95) |
| 11 | Stress | Passed | Slows from 100 users at once, does not crash |
| 12 | Security | Passed with findings | Defects 2, 6, 8, 9, 10 |
| 13 | Usability | **Partly** | A review by Claude, not a study with users |
| 14 | Accessibility | One minor finding | axe scan of the pages, keyboard login and tabbing. No screen reader |
| 15 | Compatibility | **Partly** | Chromium at 1440, 768, 390 and 320 px; macOS and Linux. Not Safari, Firefox, Windows or a real phone |
| 16 | Localization | Passed with limits | Hindi and Marathi names, several CSV forms. The screens are English only |
| 17 | Alpha | This round | Done by Claude; your own use of the app counts too |
| 18 | Beta | **Not done** | Needs outside users and a deployment |
| 19 | Manual | Partly | Screens checked from screenshots, failure cases driven by hand-written steps |
| 20 | Automated | Passed | All suites above; lint and type checks clean |
| 21 | Exploratory | Done | Found defects 1, 2, 3, 4 and 6 |
| 22 | Black-box | Passed with findings | Only through the API and the screens |
| 23 | White-box | Measured | Backend coverage 96.1 %, dashboard 95.6 % of lines |
| 24 | Grey-box | Done | Database, queue and logs inspected while testing |
| 25 | API | Passed with findings | 51 routes, status codes, bad input, repeated and parallel calls |

## Automated tests
| Suite | Result |
|---|---|
| Backend (`pytest`) | 5,019 passed, 9 skipped. Two failed in the full run and passed when re-run properly: a timing test under load, and a file-permission test run as root |
| Dashboard (`vitest`) | 753 passed. Up to 2 timed out while the backend suite ran beside it; all passed alone |
| Browser end-to-end | 50 passed, 28 skipped |
| `ruff`, `mypy --strict` (196 files), `tsc`, `eslint`, `prettier` | Clean |

Backend coverage: 96.7 % of lines, 92.3 % of branches. Domain layer: 100 % of lines. The lowest files are the real-model ones, which do not run without models: `mouth_paste.py` 21 %, `compositing.py` 26 %, `lips.py` 43 %, `fidelity.py` 47 %. The project target of 100 % for the core video pipeline is not met there.

## Performance with real AI (Mac)
| Measure | Standard lip sync | Higher quality |
|---|---|---|
| Names | 20 (20 passed) | 2 (2 passed) |
| Seconds per video | mean 28.6, median 27.4, P95 47.4, min 11.2, max 51.3 | 86.7 and 124.1 |
| First preview | 23.5 s (38.6 s with a new worker) | 99.8 s |
| Whole batch | 9 min 45 s | not timed |
| Peak worker memory | 16.0 GB (API 0.6 to 1.0 GB) | 21.1 GB |
| Swap | 7.6 GB at start, 7.8 GB peak | 6.8 to 11.3 GB |

Outputs: 20 of 20 decode cleanly; H.264 High, yuv420p, 24 fps, AAC 32 kHz stereo, 10.4 to 11.4 s, 2.8 to 3.1 MB, audio and video within 32 ms, AI mark in metadata. They were not opened in QuickTime.

## Load, stress and recovery (cloud, fake AI)
| Sheet rows | 20 | 1,000 | 10,000 | 100,000 | 100,001 |
|---|---|---|---|---|---|
| Time to check | 0.02 s | 0.09 s | 0.94 s | 9.1 s | refused |

Reading pages, with a 100,000-row batch stored, 15 s per level:

| Users at once | 1 | 5 | 20 | 100 | 300 | 1,000 |
|---|---|---|---|---|---|---|
| Requests per second | 39 | 87 | 95 | 70 | 78 | 89 |
| P95 response | 78 ms | 0.17 s | 0.49 s | 4.2 s | 8.1 s | 15.0 s |
| Dropped connections | 0 | 0 | 0 | 1 | 4 | 1 |

The server stayed healthy afterwards (about 200 MB).

| Failure | Result |
|---|---|
| Worker force-killed mid-batch | Cloud: 200 of 200 finished, ZIP had 200 videos, no duplicates. Mac: 6 of 6 |
| Pause, resume, cancel, retry failed | Worked |
| Eight Start calls at once | No rows doubled |
| Redis or Postgres stopped | Clear "not reachable" message, recovered on restart |
| Empty, random, or wrong-type files | Refused with a clear message (except defect 3) |

## Security
Passed: all 51 routes (except login) refuse a visitor without a session; every changing route needs the CSRF token; a tampered cookie is refused; unsafe folder names are refused; unsafe IDs stay inside the media folder; `npm audit` 0 findings; `bandit` no high-severity finding (3 medium: model downloads without a pinned revision); no key or token pattern in git history.

`pip-audit`: `pillow` 13.0.0 has CVE-2026-137940 (a crash through `ImageMath`, which the app does not use). The optional local-AI packages `filelock`, `setuptools` and `transformers` also have advisories.

## Defects
Defects 1 to 4 were fixed after this round, with tests; the fixes have not been run on the Mac.

| # | Severity | Defect | How to repeat |
|---|---|---|---|
| 1 | High | The time limit per row does nothing, so a stuck model can block the queue | Set `VIDGEN_ROW_TIMEOUT_SECONDS=5`; rows of 18 to 35 s still complete. The worker never starts Dramatiq's time-limit timer |
| 2 | Medium | The 5-wrong-passwords lock can be bypassed (the global limit of 50 still applies). Only reachable from the machine itself unless the app is exposed | After a 429, send `X-Forwarded-For` with a new address each time |
| 3 | Medium | A half-cut video is accepted; the preview then fails with a wrong message about the voice | Cut a faststart MP4 to half its bytes and upload it |
| 4 | Medium | No log out button in the dashboard (the API has logout) | Look at the header: the account icon does nothing |
| 5 | Low | `scripts/bench_stats.py --json` crashes | Run it after any finished batch |
| 6 | Low | A spreadsheet formula survives in the `file_name` column of `manifest.csv` | Use the ID `=1+1` |
| 7 | Low | "Christopher" is suggested as च्रिस्टोफर, not क्रिस्टोफर | Correct it in the spoken-name column |
| 8 | Low | `pillow` advisory above | Upgrading needs your yes |
| 9 | Low | The API description (`/api/openapi.json`) is readable without login | Open it logged out |
| 10 | Low | No security headers outside the Docker setup | Read the response headers |
| 11 | Low | The "Deleted" tab on Videos has contrast 4.41, below 4.5 | axe scan |
| 12 | Low | On a phone, the History and Security tables are cut off at the right | 390 px width |
| 13 | Low | Dates are written three ways ("24 Dec 2026", "24/12/2026", "Dec 18") | Compare History, Security and the chart |
| 14 | Low | The ID `CON` makes `CON.mp4`, which Windows cannot save | Use the ID `CON` |

Limits that are by design: names with accents (José), digits, emoji or other scripts (Tamil, Bengali, Gujarati, Urdu) are skipped; CSV files in UTF-16 or Windows-1252 are refused.

## Not tested
Listening to the names and judging the lips; the dashboard screens on the Mac with real AI; Safari, Firefox, Windows and real phones; the Docker stack; a run of many hours; disk full; a screen reader.

## User acceptance: what you need to do
Run one batch of your own with made-up names and answer yes or no to each:
1. Could you do it without help?
2. Is every name said correctly?
3. Would you send these videos to someone, knowing they are AI-made?
4. Are the lips good enough for that?
5. Is the wait acceptable (about 10 minutes for 20 names)?

For a beta test, give the same five questions to two or three people who have not seen the app, with you sitting beside them.
