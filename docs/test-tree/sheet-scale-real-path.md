# Feature: Sheet scale on the real ingest path (AC4)

Drives `SheetIngest.rows()` (services/batch_create.py) with a real `FileSheetReader` and a minimal
`BatchContext` (no database), consumed lazily. File: `tests/integration/ingest/test_sheet_scale.py`.

```
Feature: Sheet ingest at scale
├── Scenario: ingest 1,000 rows
│   ├── ✅ P1/P2 csv and xlsx: 1,000 valid rows in < 3 s
│   └── ⚠️ E3 all 1,000 IDs identical: 1 valid, still < 3 s
├── Scenario: ingest 100,000 rows
│   ├── ✅ P3/P4 csv and xlsx (slow): 100,000 valid rows, tracemalloc peak < 200 MB
│   └── ⚠️ P3 10k vs 100k csv: peak <= 300 B/row (+1 MB); a leak retaining rows fails
├── Scenario: sheet exceeds max_sheet_rows
│   ├── ❌ N2 UNSUPPORTED_SHEET raised right after the limit (5 rows seen of 50,000)
│   └── ⚠️ E6 exactly max_sheet_rows is accepted
├── Scenario: bad content
│   ├── ❌ N3 duplicate ID of a valid row -> SKIPPED / DUPLICATE_ID
│   ├── ❌ N4 header-only sheet -> UNSUPPORTED_SHEET
│   └── ⚠️ E7 Devanagari valid; CJK, Arabic, emoji skipped, text preserved, no crash
└── Scenario: reader only (unchanged)
    └── ⚠️ E1 zero data rows, E4 first row lazy, E5 no files written next to upload
```
