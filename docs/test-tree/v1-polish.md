# Feature: V1 polish (problems found by testing the whole app on the Mac)

```
Feature: V1 polish
├── Scenario: names in the sheet
│   ├── ✅ Positive: "Om", "S. K. Iyer", O'Brien; a curly apostrophe is stored as a plain one
│   ├── ❌ Negative: "---", ".", a lone vowel sign: skipped as empty, the other rows still work
│   └── ⚠️ Edge: digits and emoji keep "characters not allowed"; a spoken name needs a letter too
├── Scenario: a refused file says why
│   ├── ❌ Negative: video without sound, without picture, wrong length, too large
│   ├── ❌ Negative: sheet with only titles, one column, empty first row
│   └── ⚠️ Edge: UTF-16 and Windows-1252 CSV say how to save it; codes do not change
├── Scenario: downloads
│   ├── ✅ Positive: the ZIP has the batch's title, else its folder; both CSV files start with the UTF-8 mark
│   └── ⚠️ Edge: Hindi and a slash in the title
├── Scenario: long word to replace
│   └── ❌ Negative: 201 characters is 422 (was 500); database errors hide their values
├── Scenario: dashboard
│   ├── ✅ Positive: Settings, Help, History status, phone menu
│   ├── ❌ Negative: Settings without an answer from the server; WebM and MKV refused before the upload
│   └── ⚠️ Edge: older server without limits; unknown batch state; no "Retry failed" with 0 failures
└── Scenario: a sheet without column titles
    ├── ✅ Positive: an ID-like title above IDs of the same shape gives a warning
    └── ⚠️ Edge: "Phone 1" above numbers, no rows, short rows: no warning
```

Tests: `tests/unit/domain/test_nothing_to_say.py`, `tests/integration/ingest/test_clear_refusals.py`,
`tests/integration/api/test_v1_polish.py`, `tests/frontend/unit/v1-polish.test.tsx`.
