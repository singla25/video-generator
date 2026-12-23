# Test tree: listen to every name before the videos are made

```
Listen first
├── API (tests/integration/api/test_batch_voices.py)
│   ├── Positive  queued then heard; ready names are not spoken twice; "again" replaces the audio
│   ├── Negative  running batch, Modal mode, unknown batch, no CSRF token, 0 or 51 rows
│   └── Edge      corrected spelling, preview row, finished row, unknown row, batch deleted
├── Worker (tests/integration/worker/test_listen_first.py, tests/unit/worker/test_voice_wiring.py)
│   ├── Positive  the render uses the audio that was heard; the queue message reaches the job
│   ├── Negative  one failing name does not stop the others
│   └── Edge      asked twice, finished row, nothing asked, models unloaded around the work
└── Screen (tests/frontend/unit/name-voices.test.tsx, e2e full-flow.spec.ts)
    ├── Positive  progress, play, say it again
    ├── Negative  refused by the API, audio cannot be played
    └── Edge      corrected spelling, preview row, nothing becomes ready
```
