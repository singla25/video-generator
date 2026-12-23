# Test tree: the sounds around a name (NAME-SOUNDS)

Found by the 20-name test on the Mac: "Satish" was heard as "Ratish", and after "Om", "Kabir",
"Meera" and "Raj" a piece of the template's own "जी" was heard.

```
Feature: only the new name is heard, and all of it
├── Scenario: the voice recording is trimmed  (tests/unit/ai_local/test_tts_trim_and_release.py)
│   ├── ✅ Positive: a soft first consonant (5 % of the loudest part) is kept
│   ├── ✅ Positive: a first consonant with a gap of 40 or 80 ms after it is kept ("Sneha")
│   ├── ❌ Negative: a soft sound 140 ms before the name is removed
│   ├── ❌ Negative: faint noise (1 %) before the name is still removed; babble after it too
│   └── ⚠️ Edge: a long soft noise is kept for 0.2 s at most
├── Scenario: the joint before the name  (test_ffmpeg_graph.py, test_audio_splice.py, test_gate_audio.py)
│   ├── ✅ Positive: the template fades out before the old name begins; the new name starts at the slot
│   ├── ❌ Negative: the old name's tone is not heard after the slot's start
│   └── ⚠️ Edge: a slot within 30 ms of the video's start keeps the joint inside the slot
├── Scenario: the suffix in the template  (test_suffix_in_slot.py, test_template_profile.py, test_name_candidates.py)
│   ├── ✅ Positive: "जी", "जी,", "जि", "ji" right after the name belong to the slot, also for the closest words
│   ├── ❌ Negative: no suffix set, no suffix heard, or another word ("जा", "जो"): the slot is the name only
│   └── ⚠️ Edge: a suffix of two words needs both; one after a pause of over 0.3 s is left alone
└── Scenario: the pause after the name  (test_ffmpeg_room_tone.py, test_room_tone_output.py)
    ├── ✅ Positive: the pause has the template's own room noise, within 3 dB, all the way through
    ├── ✅ Positive: the longest steady stretch is used, without 40 ms at each end
    ├── ❌ Negative: a breath, speech, or a quiet moment inside the old name is never used
    └── ⚠️ Edge: silent pauses, loud pauses or under 0.3 s of steady noise: the pause stays silent
```

## Names far longer than their slot (LONG-NAME-LIPS)

```
Feature: the mouth follows the voice, also when the picture is slowed for a long name
├── Scenario: the picture is slowed before the lips are made  (test_slow_slots.py, test_long_name_lips.py)
│   ├── ✅ Positive: the mouth moves from the start of the name to its end, plus the held gap
│   ├── ✅ Positive: two slots: the last is slowed first, and later slots move along
│   ├── ❌ Negative: a name that fits is not slowed; the steps are the same as before
│   └── ⚠️ Edge: a slot at the very start of the video
├── Scenario: the pause after the longest name keeps the room noise  (test_ffmpeg_room_tone.py, test_long_name_lips.py)
├── Scenario: no still picture at the end of the slowed part  (test_long_name_motion.py)
└── Scenario: the noise check  (test_gate_audio.py)
    ├── ❌ Negative: speech right up to a joint is not taken for noise
    └── ✅ Positive: a silent pause in a room, and noise of the new voice, are still noticed
```
