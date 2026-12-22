# Edit template names, batch rows and batch names

```
Template dropdown name
├── Positive: stored trimmed; shown on card and dropdown; renamed; suggestions when taken
├── Negative: taken (any case, or an unnamed template's word) → 409; empty, long, control chars → 422
└── Edge: own name on rename; 60-character name still gets suggestions; no name → word is shown
Row edit
├── Positive: draft row changed; skipped row fixed; made video deleted and made again; paused queues
├── Negative: running/cancelled batch, row being made, duplicate ID, bad values, unknown row, no CSRF
└── Edge: no change keeps the video; preview row needs a new preview; over-limit row stays left out
Batch name
├── Positive: set, listed, cleared
├── Negative: too long, control characters, unknown batch
└── Edge: none set → sheet or folder name is shown
```
