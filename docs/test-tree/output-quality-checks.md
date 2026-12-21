# Test tree: output quality checks (BL-14)

```
Feature: Real output quality checks
├── Scenario: QualityIssue codes and expected timeline (unit)
│   ├── ✅ Positive  — 9 codes, value = name; one slot and two slots give shifted regions and delta
│   ├── ❌ Negative  — slots/plans of different length -> ValueError; dataclasses are frozen
│   └── ⚠️ Edge      — zero delta keeps regions; absorbed pause moves template/output regions, not delta
├── Scenario: Checker format checks, no expectation (integration, real ffmpeg)
│   ├── ✅ Positive  — output equals template -> []; unicode/emoji file name
│   ├── ❌ Negative  — resolution, fps, codec, sample rate, channels, silent track, no audio, several at once
│   └── ⚠️ Edge      — duration/loudness ignored without expectation; logs hold no file names
├── Scenario: Checker with expectation (duration, loudness)
│   ├── ✅ Positive  — same length; longer by known delta; multi-slot; 0.5 LU off passes
│   ├── ❌ Negative  — 200 ms off; 2 LU louder/quieter; silent output; 2nd region off
│   └── ⚠️ Edge      — tolerance boundaries (ms and LU), defaults, loudness outside slot ignored, no regions
├── Scenario: Broken media and tools
│   ├── ✅ Positive  — wrong extension but real content judged by content
│   ├── ❌ Negative  — 0 byte -> EMPTY_OUTPUT; garbage, truncated, missing -> UNREADABLE_OUTPUT; no ffprobe/ffmpeg binary, no crash
│   └── ⚠️ Edge      — audio-only file, unreadable template, no path in logs
├── Scenario: Render check stage (unit, fakes)
│   ├── ✅ Positive  — check gets expected_output(slots, plans)
│   ├── ❌ Negative  — any issue -> OUTPUT_CHECK_FAILED; Latin and Devanagari names absent from logs
│   └── ⚠️ Edge      — success path also logs no name
└── Scenario: Wiring and temp cleanup (unit)
    ├── ✅ Positive  — fake mode -> fake checker; else real with settings; job removes old .tmp-* only; defaults 3600 interval, 86400 max age
    ├── ❌ Negative  — interval/max-age 0 or negative rejected
    └── ⚠️ Edge      — nothing stale -> 0, repeatable; custom max age; PeriodicTask start in main is a manual check
```

## BL-14 follow-ups

```
Feature: Output check hardening
├── Scenario: Missing or unrunnable tool (integration + unit)
│   ├── ✅ Positive  — corrupt media with a working ffprobe -> UNREADABLE_OUTPUT
│   ├── ❌ Negative  — missing ffprobe, non-executable ffprobe (skipped as root), missing ffmpeg for loudness
│   │                  -> DomainError(INTERNAL_ERROR); no path or file name in str(exc) or logs
│   │                  render row/preview with such a checker -> INTERNAL_ERROR, not OUTPUT_CHECK_FAILED
│   └── ⚠️ Edge      — zero-byte and missing output still give EMPTY_OUTPUT / UNREADABLE_OUTPUT with a broken tool
├── Scenario: output_check_mode (VIDGEN_OUTPUT_CHECK_MODE)
│   ├── ✅ Positive  — default enforce; log_only accepted; enforce returns the real checker; fake ai mode -> fake in both
│   ├── ❌ Negative  — other values and other casing rejected; log_only + missing tool still raises INTERNAL_ERROR
│   └── ⚠️ Edge      — log_only: bad clip -> [] plus WARNING with codes only (no names/paths); good clip -> no WARNING
├── Scenario: Temp file max age
│   ├── ✅ Positive  — default 86400; 25 h old .tmp-* removed
│   ├── ❌ Negative  — 0 or negative rejected (unchanged)
│   └── ⚠️ Edge      — 2 h old .tmp-* kept with defaults; cleanup interval stays 3600
└── Scenario: Silent template
    ├── ✅ Positive  — silent template + silent output -> no AUDIO_SILENT (no expectation, empty regions)
    ├── ❌ Negative  — audible template + silent output -> AUDIO_SILENT (with and without regions)
    └── ⚠️ Edge      — no audio stream in either -> no issue (regression)
```

Reversed expectations: broken.py missing ffprobe/ffmpeg tests (moved to test_output_quality_tools.py and
now expect DomainError); wiring test default max age 3600 -> 86400.
