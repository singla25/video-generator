# STATE: where the project is today

Updated: 2026-12-24, from GitHub (`main` at f384338, #98) and the Mac test work. Update after every merged PR and every real run.
The story so far is in `docs/PROGRESS.md`. Proof for each line is in `docs/CHECKPOINTS.md`. What is left is in `docs/PLAN.md`.

## Is Version 1 complete?
**Not yet.** It runs a full batch on the Mac, but nobody has watched or listened to the results.

| "Version 1 is done when" (`docs/GOAL.md`) | Today |
|---|---|
| 1. 20 made-up names finish with no errors | Done once: 20 of 20 at 0d641e4 |
| 2. The Admin accepts name and lips | Waiting for the Admin |
| 3. Output checks pass in `enforce` mode | Done in the same run |
| 4. The Mac stays usable | About 16 GB worker peak, 28 s a video, first preview 57 s. Swap not written down yet |
| 5. Real app backed up and database up to date | Database backed up and updated to 0005. Media files were not part of the backup |
| 6. Dashboard signed off | Waiting for the Admin |
| 7. Someone new can see it | Demo video made (1 min 42 s), not yet watched. Licence list not written |
| 8. Findings fixed or listed | Most fixed; the rest are in `docs/PLAN.md` |

## Known faults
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
