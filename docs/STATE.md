# STATE: where the project is today

Updated: 2026-12-24, after the Admin closed Version 1. From GitHub (`main` at f384338, #98), PR #110 and the Mac test work. Update after every merged PR and every real run.
The story so far is in `docs/PROGRESS.md`. Proof for each line is in `docs/CHECKPOINTS.md`. What is left is in `docs/PLAN.md`.

## Is Version 1 complete?
**Closed by the Admin on 2026-12-24, with lip sync quality as a known limit.** The table below is what was and was not proven at that point; closing does not mark the open points as done.

| "Version 1 is done when" (`docs/GOAL.md`) | Today |
|---|---|
| 1. 20 made-up names finish with no errors | Done once: 20 of 20 at 0d641e4 |
| 2. The Admin accepts name and lips | Not accepted: the Admin finds the redrawn lips look like AI |
| 3. Output checks pass in `enforce` mode | Done in the same run |
| 4. The Mac stays usable | About 16 GB worker peak, 28 s a video, first preview 57 s. Swap not written down yet |
| 5. Real app backed up and database up to date | Database backed up and updated to 0005. Media files were not part of the backup |
| 6. Dashboard signed off | Waiting for the Admin |
| 7. Someone new can see it | Demo video made (1 min 42 s), not yet watched. Licence list not written |
| 8. Findings fixed or listed | Most fixed; the rest are in `docs/PLAN.md` |

## Known limit: lip sync looks like AI
Judged by the Admin on the shopkeeper template (AI-made, so its own lips are AI too). Tried on the Mac (M4 Pro, 24 GB):
- Both lip sync options, the version of 7 December (worse on the same template) and a smaller, beardless demo face.
- More speech around the name, higher guidance and a sharper mouth: the mouth opens more and is sharper, still soft. Not built.
- LatentSync 1.6 (512 px): stopped on critical memory pressure; no video.
- A picture over the name instead of lips: sample made, rejected.
PR #110 helps but does not remove the limit: it keeps the real beard and skin in the higher-quality option and stops very short names being quiet.

## Known faults
- Full test round on 2026-12-24 (`docs/reports/TEST-REPORT-2026-12-24.md`): 14 defects. The first four: the row time limit does nothing, the login lock can be bypassed with a header, a half-cut video is accepted, there is no log out button.
- "Stuti" is suggested as "स्टूति" instead of "स्तुति". "Fatima" and "S. K." start slightly wrong.
- The mouth stays weak on very short names, also in the higher-quality option.
- The higher-quality option finds faces with MediaPipe since #98. Nobody has watched a video made with it in the app; it stays limited to demo and learning batches (ADR-015).

## Main branch
- `main` is at f384338 (#98). The full Mac run was on 0d641e4, before #102; later fixes were tried with a few names each.
- #104 plays the template's room noise in the pause after a name; #105 keeps lips with the voice in very long names.
- On 2026-12-24 the Mac was updated to f384338 and restarted with the demo database; one higher-quality render completed (about 19.6 GB memory peak).
- Branch protection on `main` is **off** (checked 2026-12-23).

## Other versions
- **V2 (Kaggle):** not built. Voice and speech-to-text ran by hand on a Kaggle GPU; lip sync never ran on any GPU.
- **V3 (paid):** not planned in detail. Nothing is rented.
- **Real campaign or client use:** not allowed yet (licences, legal sign-off, backups).
