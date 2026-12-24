# PROGRESS: what has been done so far

Updated: 2026-12-24. This is the story of the project: what was built, what was decided, and what we learned.
Add one row to the timeline after every merged PR or real run that matters. Today's status is in `docs/STATE.md`, the to-do list in `docs/PLAN.md`.

## In one minute
- The product makes one personalised video per name in a sheet, with a cloned voice and matching lips.
- It works end to end on the Admin's Mac with real AI. The first full run through the dashboard was on 2026-11-22: 4 videos, 0 errors.
- Running the AI on a cloud GPU is not built. Production with real campaign data is not allowed yet.

## What is built
| Part | State |
|---|---|
| Upload, preview, approve, render queue, output folder and ZIP with manifest | Built and tested |
| Dashboard: progress, rows, pause, resume, retry, drafts, templates, history | Built and tested; design sign-off open |
| Privacy: consent, AI label, encryption, audit log, delete on demand, auto-delete after 30 days | Built and tested |
| Real AI on the Mac: Whisper (speech to text), Qwen (name spelling), Chatterbox (voice), MuseTalk (lip sync) | Built; run for real on 4 demo rows |
| Several name slots, spoken "जी", name found by sound in Roman or Devanagari, spelling for every row | Built and tested |
| Output checks for duration, format and loudness, with a `log_only` mode | Built and tested; never checked on a larger real batch |
| Docker app and guided installer | Built; cannot analyse a template with local AI, so use `scripts/dev_up.sh` |
| "Where to render" chooser with a spend limit; Modal cloud code | Built behind a flag, never run on a real GPU, parked |
| CI on GitHub: python, frontend, e2e | Running, about 3 to 5 minutes |

## Timeline
| Date | What happened | Where |
|---|---|---|
| 2026-10-18 | Requirements confirmed | `docs/requirements/` |
| 2026-10-19 | **M1 done:** the whole flow on fake AI models | DD-12 |
| 2026-10-20 | **M3 done:** the dashboard on the real stack | DD-25 |
| 2026-10-27 | AI models tried on the Mac. Qwen3-4B spelled 45 to 55 % of names correctly, so a person must confirm spellings | `backend/spikes/m2_mac/RESULTS.md` |
| 2026-10-28 | Decision: real AI runs on the Mac. Weights without a clear commercial licence are allowed on that Mac only | DD-30, DD-31 |
| 2026-10-30 to 10-31 | **Real AI in the app**, the small AI bubble, the gap after the name, drafts, batch lists, CI | #5 to #14 |
| 2026-11-12 | Several name slots per template | #17 |
| 2026-11-16 | Docker app and installer. Rule: cloud modes take demo data only, never real voter data | #20, #23 |
| 2026-11-17 to 11-21 | Render chooser, spend limit and Modal code. The Modal GPU test never ran because Modal refused it without a payment method, and the cards were declined | #24, #25 |
| 2026-11-22 | Overnight run: name detection by sound, database version check, native worker command | #27 |
| 2026-11-22 | Budget set at Rs 100-200. Modal parked. **Kaggle trial by hand:** voice and Whisper ran on a free T4; lip sync was not tried | DD-53, DD-54, #28, #29 |
| 2026-11-22 | **First full dashboard run on the Mac:** 4 rows, 0 errors. The Admin judged the videos good | `docs/reports/FIRST-DASHBOARD-RUN-2026-11-22.md` |
| 2026-11-22 | Spelling for every row, parallel tests, output checks, security fixes, CI from 667 s to 273 s | #35 to #51 |
| 2026-12-03 | Hardened guard hook written, optimizer reports, react-router security update | #52 to #55, #63 |
| 2026-12-07 | Goal, plan, roadmap, checkpoint and state files written after an audit of 100 requirement rows. Research on GPU providers and lip-sync licences | #65, #70 |
| 2026-12-21 | Session limit of 120 minutes, login brake, template streaming, smaller dashboard download, CI retries, output-check follow-ups | #56 to #62, #64, #66, #67 |
| 2026-12-22 | Auto-delete after 30 days now runs in the worker. The 100,000-row memory test covers the real path (13.1 MB peak). Quality-gate design written | #68, #69, #70 |
| 2026-12-22 | Old chats moved into one project. The Admin asked to move the AI off the Mac, to Kaggle; after reading the proposal they chose to ask Kaggle for written permission first | DD-59, #71 |
| 2026-12-22 | Audit fixes: deleted batches, long-paused batches, spelling check, batch and row editing, log-only quality checks | #73 to #79 |
| 2026-12-23 | Faster renders, AI mark moved to file metadata, lip sync fix and higher-quality option. The Admin set the three versions | #80 to #83, DD-60 |
| 2026-12-23 | Whole-app test on the Mac and competitor comparison. Voices first, three tries per name, MediaPipe faces, fixes for rejected videos, mouth freeze, stuck batch, slow preview and dashboard problems. Not yet run together on the Mac | #84 to #93 |
| 2026-12-23 | Fixes for short names, spellings, beard, first sounds, the extra "जी", batch page status and long-name stutter. 20 of 20 made-up names passed on the Mac with the output check enforced. Demo video made. Real database backed up and updated to 0005 | #94 to #102 |
| 2026-12-24 | Room noise in the pause after a name, lips in time on very long names, MediaPipe in the higher-quality lip sync. Mac restarted on the latest `main` | #104, #105, #98 |
| 2026-12-24 | Full test round, 25 kinds: 20 of 20 names on the Mac, 14 defects listed, README rebuilt with measured numbers | `docs/reports/TEST-REPORT-2026-12-24.md` |

## Measured numbers
| What | Result | Source |
|---|---|---|
| First preview on the Mac, 10.5 s demo template | 109 s cold, 45 s warm | first dashboard run |
| One row on the Mac | 15 to 17 s; one row took 85 s when memory ran out | first dashboard run |
| Memory on the Mac | worker 7.5 GB resident, swap up to 15.3 GB | first dashboard run |
| 20-name batch on the Mac, output check enforced | about 28 s a video, first preview 57 s, worker peak about 16 GB | run at 0d641e4, 2026-12-23 |
| Voice on a Kaggle T4 | 4.24 s for 3.84 s of audio, 3.2 GB | `docs/kaggle/KAGGLE-T4-TRIAL.md` |
| Whisper medium on a Kaggle T4 | 0.71 s, 2 GB, more confident than small | same |
| Lip sync on any GPU | **never measured** | C-23 |
| Largest real AI batch | 4 rows | C-36 |

## What we learned
- **Paying for GPUs from India is the hard part, not the code.** Modal needs a card and declined them. RunPod and Vast.ai need deposits above the budget. E2E Networks takes UPI and lists an L4 at about Rs 49 an hour, but the prices came from search results and were never confirmed on the live pages.
- **Lip sync is the open risk for any cloud.** It is the slowest step on the Mac, it has never run on a GPU, and two of its helper weights may only be used on the Mac.
- **Kaggle runs Python 3.13.** Old exact version pins fail there, and faster-whisper needed its audio loaded with `librosa`. The working notebook is in `docs/kaggle/`.
- **Memory decides speed on the Mac.** Close other apps before a run.
- **Names in Roman letters are spoken badly.** "Kabir" was heard as "आबिर". Every row now gets a Devanagari suggestion, but it has not been checked in a larger real run.
- **Whisper size:** small on the Mac, medium on a GPU. This is a setting now. Whether both sizes found the name on Kaggle was never confirmed.
- **Never push to a branch whose PR is merged** (DD-56). It once created a duplicate PR (#34).
- **Tests with fake models are not proof that the real AI works.** `docs/CHECKPOINTS.md` marks the difference.

## Where to find more
| Looking for | File |
|---|---|
| Every decision with its reason and how to undo it | `docs/agents/ceo/DELEGATED-DECISIONS.md` |
| Architecture decisions | `docs/decisions/` |
| Every task and its result | `docs/agents/ceo/TASK-LOG.md` |
| Audits, runs and optimizer reports | `docs/reports/` |
| Provider, licence and quality research | `docs/research/` |
