# STATE: where the project is today

Updated: 2026-12-23, late evening UTC, from GitHub (`main` at 3e796b9, #102) and the Mac test work. Update after every merged PR and every real run.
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
- The pause after a name is complete silence, while the template has faint room noise (being worked on).
- "Stuti" is suggested as "स्टूति" instead of "स्तुति". "Fatima" and "S. K." start slightly wrong.
- The mouth stays weak on very short names, also in the higher-quality option.
- Until #98 is merged, the higher-quality option uses face models for non-commercial research only.

## Main branch
- `main` is at 3e796b9 (#102). The full Mac run was on 0d641e4, before #102; #102 was tried with five names, all with the right first sound.
- Open: #98, waiting for the Admin.
- Branch protection on `main` is **off** (checked 2026-12-23).

## Other versions
- **V2 (Kaggle):** not built. Voice and speech-to-text ran by hand on a Kaggle GPU; lip sync never ran on any GPU.
- **V3 (paid):** not planned in detail. Nothing is rented.
- **Real campaign or client use:** not allowed yet (licences, legal sign-off, backups).
