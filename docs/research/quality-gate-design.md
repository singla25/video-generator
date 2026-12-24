# Design memo — Quality gate Q1, Q2, Q4, Q5 (C-31, R5, P7)

**Status:** Draft for CEO review, then Admin. Design only: nothing is built. No migration. No new
dependency (only faster-whisper, ffmpeg and its filters, numpy, all already in the project).
**Out of scope:** Q3 (lip-sync score with SyncNet). It needs a new model, its weights and a
licence check (G8), so it needs the Admin's approval first. Q6/Q7 are already covered by BL-14.

## 1. Where we are today (facts from the code)
- `services/render_row.py::RowRenderer._produce_video` runs `fetch -> tts -> lipsync -> encode ->
  check`. The `check` stage calls `QualityChecker.check(template, output, expected_output(...))`
  and raises `DomainError(OUTPUT_CHECK_FAILED)` on any issue (format, duration, slot loudness).
- `worker/quality_wiring.py::build_quality_checker` wraps the real checker in
  `LogOnlyQualityChecker` when `settings.output_check_mode == "log_only"`.
- `domain/codes.py`: `LIPSYNC_LOW_QUALITY` exists, is never raised, and is not retryable (D11:
  quality failures need a manual retry). `classify_exception` maps any `DomainError` to QUALITY.
- Audio splice (`infrastructure/ffmpeg/graph.py::audio_graph`): head = template `[0, start+cf]`,
  region = new name (stretched, gain-matched, padded), tail = template from `end+absorbed-cf`,
  joined by two `acrossfade` (qsin, `cf` = `crossfade_ms`, default 30 ms).
- Video: MuseTalk replaces frames `[start_s, start_s + speech_s]` (`musetalk_support._splice_graph`);
  `compositing.composite_mouth` keeps original pixels outside a feathered mouth ellipse. The encode
  pass slows the slot by the extension, clones the last slot frame for the name gap, and draws the
  label (bubble bottom-right, or band at the bottom). The video is re-encoded twice (lip sync, then
  encode at CRF 18), so "unchanged" always means "unchanged within codec noise".
- `domain/timing.py::expected_output` already gives each slot's template and output time region.
- STT: `ports.SpeechToText.transcribe(audio, hint)` -> `list[Word]` (text, start, end, confidence);
  adapter `local_ai/stt.py::FasterWhisperSpeechToText` (language "hi", word timestamps, `hotwords`).
- Name matching: `domain/name_match.py::closeness` compares Roman and Devanagari spellings by a
  sound skeleton (0..1). `services/spoken_text.py` appends the suffix (default "जी").

## 2. Shape of the gate
New port `QualityGate` (in `ports/interfaces.py`):
`assess(template: Path, output: Path, expectation: GateExpectation) -> list[str]` (issue codes).

New pure dataclass `GateExpectation` in `domain/quality.py` (no I/O), built by a pure function
`gate_expectation(slots, plans, speech_s, crossfade_s, spoken_name, suffix, label_box)` in
`domain/timing.py` (or a new `domain/gate_plan.py` to keep files under 300 lines):
- `regions` — reuse `SlotRegion` from `expected_output`.
- `mouth_windows` — template time `[start, start + speech_s]` per slot (what lip sync may touch).
- `seams` — output time of every audio joint: `[out_start, out_start + cf]` and
  `[out_end - cf, out_end]` per slot (skipped when the slot touches the file start or end).
- `spoken_name`, `suffix` — kept in memory only; never logged (C5).
- `label_box` — pixel rectangle of the label (bubble or band) to exclude from Q4.

New `QualityIssue` codes: `NAME_NOT_HEARD`, `SUFFIX_NOT_HEARD`, `SPEECH_CHANGED_OUTSIDE_SLOT`,
`PICTURE_CHANGED_OUTSIDE_SLOT`, `PICTURE_CHANGED_OUTSIDE_MOUTH`, `AUDIO_CLICK`,
`AUDIO_LEVEL_JUMP`, `AUDIO_NOISE_FLOOR_JUMP`. Logs carry codes and numbers only.

Adapters (each file well under 300 lines):
| File | Checks | Uses |
|---|---|---|
| `infrastructure/ffmpeg/gate_audio.py` | Q2 (audio compare), Q5 | ffmpeg decode to f32 PCM pipe, numpy |
| `infrastructure/ffmpeg/gate_picture.py` | Q4 | ffmpeg `ssim` filter, rawvideo pipe, numpy |
| `infrastructure/local_ai/gate_speech.py` | Q1 | ffmpeg clip extract + `SpeechToText` port + `name_match` |
| `services/quality_gate.py` | runs the checks in order, collects codes | ports only |

## 3. Q1 — the new name is heard in the slot
**Checks:** Whisper hears the spoken name inside each slot's output region.
**Algorithm:**
1. Per slot, cut `[out_start - pad, out_end + pad]` (pad `gate_window_pad_s`, 0.30 s) from the
   output to a 16 kHz mono WAV in the row temp folder (`ffmpeg -ss -t -ac 1 -ar 16000`).
2. `transcribe(clip, hint=None)`. **No hotword hint**: a hint biases Whisper towards the name and
   would let a bad render pass. (Template analysis uses the hint because it is searching.)
3. Target = `effective_spoken_name(name, spoken_name)` with a trailing suffix removed
   (word-wise, same rule as `spoken_text`). Candidates = every run of 1..3 consecutive heard
   words joined without spaces (Whisper splits "हरप्रीत" or joins "आशाजी"). From each candidate,
   drop a trailing part whose `sound_key` equals `sound_key(suffix)`.
4. Score = max `closeness(target_joined, candidate)`. Pass if score >= `gate_name_closeness`.
   `closeness` already maps Roman and Devanagari (Suresh / सुरेश, Geeta / Gita) to one skeleton.
5. Suffix: pass if any heard word in the last 0.8 s of the region has `sound_key` equal to the
   suffix's ("j"). Reported as `SUFFIX_NOT_HEARD`, **always log-only** (Whisper often drops a short
   honorific, and the fallback suffix may be empty: then the check is skipped).
**Defaults:** `gate_name_closeness = 0.75` (a little below the 0.8 template threshold because TTS +
atempo + Whisper small add noise); pad 0.30 s; spans up to 3 words; no confidence floor.
**Tuning:** run 10-20 real rows in log-only, log the score (number only) per slot; set the
threshold just below the lowest score of rows the Admin judges good by ear.
**Cost:** one Whisper run on ~2-4 s of audio per slot: about 1-2 s CPU int8 (small), 3-5 s
(medium), plus model load once per worker if not warm. Whisper (~0.5 GB) loads after MuseTalk is
released (`LazyModel.release`) so the 24 GB Mac does not peak higher.
**False positives (good row failed):** rare names Whisper (small, `language="hi"`) cannot spell;
English-only names spoken in Hindi phonetics; very short names (skeleton < 3 needs an exact
match in `select_name_slot` — the gate uses the plain score instead, but 2-letter names stay
noisy); names that run into the suffix. **False negatives:** a new name that sounds like the old
one. Optional later check "old name not heard" needs `original_name` in `TemplateInfo`
(open question 4).

## 4. Q2 — the rest of the speech is unchanged
**Checks:** audio outside the slot regions equals the template audio (shifted by the earlier deltas).
**Algorithm (primary, audio compare):**
1. Decode template and output to mono 16 kHz float32 via ffmpeg pipes (streamed per segment,
   never the whole file for long videos: segments of at most 30 s).
2. Kept segments = template outside `[start - guard, template_end + guard]` per slot, guard =
   `cf + 0.05 s`; each maps to output time by the cumulative `duration_delta_s` before it.
3. Refine the lag once per segment: cross-correlate the first 1 s, search ±20 ms (AAC priming
   and frame rounding shift samples).
4. In 1 s windows: skip if the template RMS < -50 dBFS (then require output RMS < -45 dBFS);
   else compute normalised correlation `r` and residual SNR = `10·log10(Σref² / Σ(ref-out)²)`.
5. Fail `SPEECH_CHANGED_OUTSIDE_SLOT` if any window has `r < gate_audio_min_corr` or SNR <
   `gate_audio_min_snr_db`.
**Defaults:** `r >= 0.95`, SNR >= 12 dB (two AAC generations at 128k, band-limited to 8 kHz,
normally stay well above this; calibrate). Window 1 s; lag search ±20 ms.
**Secondary (optional, off by default):** transcript compare — transcribe output outside the
slots and the template once per batch, compare word `sound_key` sequences (edit distance <= 10 %).
It doubles Whisper cost and the template transcript is not stored today (`services/templates.py`
discards it), so it is only worth it if the audio compare turns out noisy.
**Cost:** decode both audio tracks once: ~0.5 s per minute of video; numpy is negligible.
**False positives:** templates with VBR/odd sample rates (resampling drift over long tails —
the per-segment lag refinement handles it); music beds with phase-heavy stereo collapsed to mono;
a slot that ends mid-word (guard too small).

## 5. Q4 — the picture outside the mouth and slot is unchanged
**Checks:** (a) frames outside the mouth windows equal the template; (b) inside a mouth window,
only a compact mouth area changed.
**(a) Algorithm:** for each kept time segment (same mapping as Q2 but on mouth windows, video
frames), run one ffmpeg graph: both inputs `trim` + `setpts`, `scale=640:-2`, `drawbox` fills the
`label_box` black on **both** sides (so the label cancels out), then `ssim=stats_file=-`. Parse
per-frame `Y` SSIM. Fail `PICTURE_CHANGED_OUTSIDE_SLOT` if min frame SSIM <
`gate_picture_min_ssim` or mean < `gate_picture_mean_ssim`. Held frames (name gap) and the slowed
slot are excluded here; they are checked in (b).
**(b) Algorithm:** sample `gate_sample_frames` output frames evenly in each slot region; map each
back to template time (`start + (t - out_start) / slow`; held frames map to the last slot frame);
pull both as 640-wide gray rawvideo through an ffmpeg pipe into numpy. Per frame:
`changed = |a - b| > gate_picture_pixel_delta`, label box masked out. Take the rectangle spanned
by the 1st-99th percentile of changed x and y, grown by 10 %. Fail
`PICTURE_CHANGED_OUTSIDE_MOUTH` if the rectangle area > `gate_picture_max_change_share` of the
frame, or changed pixels outside it > `gate_picture_stray_share`, or mean |a-b| outside it > 3
levels (a global colour/brightness shift stays under the pixel delta otherwise). This needs no
face boxes. With box-based masks (`fidelity.lower_face_mask`) the check could be stricter, but
that couples the gate to MuseTalk's cache (open question 3).
**Defaults:** min SSIM 0.95, mean SSIM 0.98, pixel delta 16/255, max change share 0.20 (a close-up
face's mouth ellipse plus feather), stray share 0.005, 10 frames per slot.
**Cost:** (a) is one decode of both videos at 640 px: ~0.1-0.2x real time on the Mac (6-12 s
for a 60 s 1080p video) — the biggest cost of the gate. (b) ~1 s per slot.
**False positives:** dark/noisy footage where CRF noise passes 16 levels (use a 3x3 mean in
numpy before thresholding); frame-rate rounding putting one frame off at a splice (ignore one
frame either side of every splice); variable-frame-rate templates; head movement large enough
that the mouth rectangle exceeds 20 % (close-ups — calibrate per template if needed).

## 6. Q5 — no audible seam at the splice points
**Checks:** clicks, level jumps and a change of background noise at each audio joint (`seams`).
**Algorithm** (output decoded mono at the template rate, ±0.4 s around each seam):
1. **Click:** `d = |diff(x)|` after a numpy first-order high-pass. Zone = seam ±5 ms; context =
   the rest of the ±0.2 s. Fail `AUDIO_CLICK` if `max(d_zone) > gate_seam_click_ratio ×
   p99.5(d_context)` and `max(d_zone) > 0.05` FS.
2. **Level jump:** 20 ms RMS just before the zone vs just after. Fail `AUDIO_LEVEL_JUMP` if both
   sides are above -45 dBFS (a silent side is a pause, which is fine) and |Δ| >
   `gate_seam_level_jump_db`. Note `LOUDNESS_MISMATCH` (BL-14) compares whole-slot integrated
   loudness; this catches a short jump that integrated loudness hides.
3. **Noise floor** (changed 2026-12-24: 0.4 s on each side of a joint often holds only speech,
   which was taken for noise): the background is the 10th percentile of 20 ms RMS frames of the
   whole template. The new part has a hole if 0.1 s of it lies more than 10 dB below that, and
   noise of its own if all of it lies more than 10 dB above. The first version was: report
   `AUDIO_NOISE_FLOOR_JUMP` if they differ by > `gate_seam_noise_floor_db` (clean TTS inside a
   noisy room recording is audible as a "hole"). **Log-only by default** even in enforce mode until
   measured: it will be common on noisy templates and the fix (adding room tone) is a feature.
**Defaults:** click ratio 6.0, level jump 15 dB, noise floor 10 dB.
**Cost:** < 0.3 s per row (a few short decodes).
**False positives:** plosives ("प", "ब") at the name start look like clicks (the absolute 0.05
floor and the ±5 ms zone limit this); a natural word onset right at the joint; music beats.

## 7. Hooking it in
- `RowRenderer.__init__` gets `gate: QualityGate | None = None` (like `provider_guard`: `None`
  keeps today's behaviour and every existing test unchanged).
- In `_produce_video`, inside the existing `run.stage("check")` (no new stage name, so the preview
  progress UI is unchanged), **after** the BL-14 check passes:
  `issues = gate.assess(template, output, gate_expectation(...))`; if any enforced issue, log
  codes and raise `DomainError(FailureCode.LIPSYNC_LOW_QUALITY)`.
- Order: BL-14 first (format errors make Q1-Q5 meaningless, and its `OUTPUT_CHECK_FAILED` stays
  as it is), then Q5 (cheapest), Q2, Q4, Q1 (Whisper last). In enforce mode stop at the first
  failing check (saves Whisper); in log-only run all of them so calibration sees every number.
- Failure code: one code, `LIPSYNC_LOW_QUALITY` (R5 says so; not retried automatically, D11). Its
  message ("The lip movement ... did not look good enough") fits Q4 only; proposed wording:
  "The new name or the joins in this video did not pass the quality check." (open question 1).
- Same gate for previews (`render_preview` uses `_produce_video`), so the Admin sees a failure
  before the batch runs.
- Wiring: `worker/quality_wiring.py::build_quality_gate(settings, stt)` -> `None` in fake mode or
  when the mode is `off`; `LogOnlyQualityGate` wrapper (same pattern as `LogOnlyQualityChecker`,
  tool errors still raise `INTERNAL_ERROR`) when `log_only`.
- Whisper in the worker: reuse `local_ai/factory.py` to build `FasterWhisperSpeechToText` with
  `whisper_size`; in modal mode Q1 runs locally on CPU too (audio clips only) unless the GPU app
  gets an STT entry point (open question 5).

## 8. Settings to add (`settings.py`, env `VIDGEN_*`)
| Setting | Default | Range |
|---|---|---|
| `quality_gate_mode` | `"log_only"` | `off`, `log_only`, `enforce` |
| `quality_gate_checks` | `["name","speech","picture","seam"]` | subset |
| `gate_name_closeness` | 0.75 | 0..1 |
| `gate_window_pad_s` | 0.30 | 0..1 |
| `gate_audio_min_corr` | 0.95 | 0..1 |
| `gate_audio_min_snr_db` | 12.0 | > 0 |
| `gate_picture_min_ssim` / `gate_picture_mean_ssim` | 0.95 / 0.98 | 0..1 |
| `gate_picture_pixel_delta` | 16 | 1..255 |
| `gate_picture_max_change_share` / `gate_picture_stray_share` | 0.20 / 0.005 | 0..1 |
| `gate_sample_frames` | 10 | 1..100 |
| `gate_seam_click_ratio` / `gate_seam_level_jump_db` / `gate_seam_noise_floor_db` | 6.0 / 15.0 / 10.0 | > 0 |

Defaults start in `log_only` because none of these numbers is measured on real rows yet (C-06
has the same open point for BL-14). Magic numbers not worth a setting (±5 ms zone, 1 s window,
±20 ms lag, 3-level mean shift) become module constants.

## 9. Test tree (to be copied to `docs/test-tree/quality-gate.md` by the tester)
Fixtures are synthetic, made with ffmpeg lavfi in `conftest.py` (`testsrc2`, `sine`,
`anoisesrc`), with a moving white ellipse as the "mouth". Whisper tests use a fake `SpeechToText`;
one real-Whisper test is `@pytest.mark.slow` and skipped when weights are missing.
```
Feature: Quality gate (C-31)
├── Scenario: Gate expectation (unit, pure)
│   ├── ✅ Positive  — 1 and 2 slots: mouth windows, seams and regions shifted by earlier deltas
│   ├── ❌ Negative  — slots/plans length differ -> ValueError; negative speech length rejected
│   └── ⚠️ Edge      — slot at 0 s (no head seam); slot at file end (no tail seam); gap 0 and 1 s
├── Scenario: Q1 name heard (unit with fake STT, one slow real test)
│   ├── ✅ Positive  — "Suresh" heard as "सुरेश"; "Geeta" as "गीता"; split "हर प्रीत"; joined "आशाजी"
│   ├── ❌ Negative  — other name heard -> NAME_NOT_HEARD; silence -> NAME_NOT_HEARD; no hint passed
│   └── ⚠️ Edge      — threshold boundary 0.75; empty suffix skips suffix check; suffix missing ->
│                      SUFFIX_NOT_HEARD never fails the row; 3-word name; emoji in name; name never in logs
├── Scenario: Q2 speech unchanged (integration, real ffmpeg)
│   ├── ✅ Positive  — re-encoded copy passes; extension and gap shift the tail and still pass
│   ├── ❌ Negative  — tail replaced by other speech; tail 6 dB quieter; 300 ms dropped -> SPEECH_CHANGED
│   └── ⚠️ Edge      — silent template parts; 15 ms AAC offset found by lag search; slot covers all;
│                      300 s template streamed in segments (memory bounded); mono vs stereo
├── Scenario: Q4 picture unchanged (integration)
│   ├── ✅ Positive  — only the ellipse changes; bubble and band labels ignored; slowed slot + held frame
│   ├── ❌ Negative  — whole frame brightened +5 levels; a box changed in the top corner; frames
│   │                  outside the window altered -> PICTURE_CHANGED_OUTSIDE_SLOT / _MOUTH
│   └── ⚠️ Edge      — 1-frame offset at a splice tolerated; portrait 1080x1920 and 7x5 px; dark noisy
│                      clip; close-up mouth near the 0.20 share; 1-frame slot
├── Scenario: Q5 seams (integration)
│   ├── ✅ Positive  — qsin crossfade between two voices passes; joint next to a pause passes
│   ├── ❌ Negative  — hard cut with a DC step -> AUDIO_CLICK; +20 dB region -> AUDIO_LEVEL_JUMP
│   └── ⚠️ Edge      — plosive at the name start; seam at 0 s/end skipped; clean TTS in noise ->
│                      AUDIO_NOISE_FLOOR_JUMP logged, row not failed; 8 kHz and 48 kHz templates
├── Scenario: Render integration (unit, fakes)
│   ├── ✅ Positive  — gate None -> today's behaviour; passing gate -> COMPLETED; preview gated too
│   ├── ❌ Negative  — enforced issue -> LIPSYNC_LOW_QUALITY, not retried, no output stored;
│   │                  BL-14 issue -> OUTPUT_CHECK_FAILED and the gate is not called
│   └── ⚠️ Edge      — enforce stops after the first failing check (Whisper not called); log_only runs
│                      all and returns []; tool missing -> INTERNAL_ERROR; temp clips removed after failure
└── Scenario: Settings and wiring (unit)
    ├── ✅ Positive  — defaults as in §8; fake mode -> no gate; off -> None; log_only -> wrapper
    ├── ❌ Negative  — out-of-range values and unknown check names rejected
    └── ⚠️ Edge      — empty check list = gate off; values read from env with VIDGEN_ prefix
```
Checklist N/A: path-traversal names (no file names from users reach the gate); idempotency and
queue down (the gate runs inside an already claimed job); RTL scripts (names are Roman/Devanagari
only by validation).

## 10. Implementation order and effort
1. `GateExpectation` + pure builder + `QualityIssue` codes + settings (0.5 day).
2. Q5 seams (0.5 day) — cheapest, catches the most audible defect.
3. Q2 audio compare (1 day).
4. Q4 picture (1.5 days) — the ffmpeg `ssim` graph and the frame-time mapping are the fiddly part.
5. Q1 name heard (1 day) — needs Whisper in the worker and memory release order checked on the Mac.
6. Wiring, log-only wrapper, render integration (0.5 day).
7. Calibration on the Mac: 10-20 real rows in log-only, Admin listens and watches, thresholds set
   from the logged numbers (0.5 day plus Admin time). Then the Admin decides on `enforce`.

Total about **5-6 developer days** on Sonnet (TDD: tester first per step), plus the calibration
run. Gate cost per row: roughly 10-20 s for a 60 s 1080p template on the Mac, about 5-10 % of a
MuseTalk render; Q4(a) is most of it and can be run at 320 px if it is too slow.

## 11. Open questions for the Admin
1. One code `LIPSYNC_LOW_QUALITY` for all gate failures with the new wording in §7, or new codes
   per check (`NAME_NOT_HEARD` etc. as failure codes; more precise, more UI text)?
2. Start in `log_only` for the pilot, and move to `enforce` only after the calibration run?
3. Q4 without face boxes (box-free, as designed), or reuse MuseTalk's face-box cache for a
   stricter mask (couples the gate to the lip-sync adapter)?
4. Add the template's original name to the row job so Q1 can also check "old name not heard"?
   (It is personal data of the template; it would stay in memory only.)
5. In modal mode, run Whisper for Q1 on the Mac CPU (simple) or add it to the GPU app (faster,
   more cost)?
6. Should the noise-floor seam check ever fail a row, or stay a warning until room tone is added?
7. Q3 (SyncNet): keep parked, or open a G8-style licence check for a lip-sync scoring model?
