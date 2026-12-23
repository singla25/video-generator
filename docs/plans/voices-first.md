# All voices first, then all lip sync

Approved by the Admin on 2026-12-23.

1. When a batch starts, the app makes every name's audio first, then unloads the voice model.
2. It then lip syncs and saves the videos one by one. A missing audio file (retry, restart) is made again.
3. Each audio file is deleted when its video is done, or with its batch.

Expected: about 4 to 5 GB less memory with MuseTalk (estimate), not necessarily faster.
Test: the same 15 names, plus a new template.

As built: the audio is prepared in groups of 25 rows, because one row job has a time limit.

Result on the Mac (15 names, MuseTalk): wall time 4m07s against 4m18s, first video 100 s against 40 s, worker memory peak 20 GB against 17 GB. The expected memory saving did not appear, so it is off by default.
