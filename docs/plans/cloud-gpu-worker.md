# Plan: move the AI models from the Mac to a cloud GPU (Kaggle or rented)

**Status:** The Admin chose on 2026-12-22 to ask Kaggle for permission first. The Kaggle work waits for a written yes; steps K1 to K6 are not approved. Nothing is built, bought or run. **Date:** 2026-12-22
**Request (Admin, 2026-12-22):** run the local AI models on Kaggle instead of the Mac, and take the project to a deployment stage.
**Checkpoints:** C-20 to C-26 and C-35 in `docs/CHECKPOINTS.md`.

## Recommendation

**Do not build the app on Kaggle. Run the whole app on one rented GPU machine that is switched on only while a batch renders.**

1. **Kaggle's terms do not fit this product.** Three independent pages quote the Terms of Use (effective 2025-06-22): use is
   for "your own internal, personal, non-commercial use, and not on behalf of or for the benefit of any third party"
   ([1](https://github.com/ayobamy/hackbrief/issues/47), [2](https://www.maborak.com/blog/kaggle-free-gpu-ai-server),
   [3](https://agentdeals.dev/vendor/kaggle)). REQ-001 describes videos for a candidate's election campaign, which looks
   like a benefit to a third party. Breaking the terms can end the account. I could not open
   [Kaggle's own page](https://www.kaggle.com/terms), so read that clause there. This is a plain reading, not legal advice.
2. **Kaggle has no server.** A run starts, works for up to 12 hours and ends. It cannot host the dashboard or the database.
3. **A rented GPU is cheap at this size.** E2E Networks lists a T4 at Rs 30 an hour and an L4 at Rs 49 an hour, before tax
   ([price page](https://www.e2enetworks.com/pricing), copy of 2026-12-21).
4. **The GPU code is the same work either way.** The CUDA changes below are needed for any provider, so none are wasted.

## The options

| | Kaggle | One rented GPU machine (recommended) | Mac (today) |
|---|---|---|---|
| Cost | Free, about 30 GPU hours a week | Rs 49 an hour (L4) plus tax while on | Free |
| Allowed for campaign work | No, on the quoted terms | Yes, subject to the provider's terms | Yes |
| Dashboard and database on it | No | Yes | Yes |
| Real voter data | No (C5) | Not until the Admin changes C5 | Yes |
| GPU memory | 2 x 15 GB | 24 GB | 24 GB shared with the system |
| New code | GPU support, plus a batch packer and importer | GPU support, plus setup and backups | None |

**Cost example, not a measurement:** at the Mac's warm speed of about 16 s a row, 1,000 rows take about 4.5 hours, or
about Rs 220 on an L4 before tax. The real speed is unknown because lip sync has never run on a GPU. An L4 left on all
month would cost about Rs 35,000, so the machine must be switched off between batches.

## Target setup

```
Your browser -- SSH tunnel --> one GPU machine (L4, Ubuntu)
                                 dashboard + API + worker (native, as scripts/dev_up.sh does)
                                 Postgres + Redis (Docker, loopback only)
                                 media and model weights on its disk
                                 encrypted backup before switch-off
```

Why one machine instead of "dashboard on the Mac, worker in the cloud":
- `Storage` has only a local-disk adapter. A split setup needs S3 storage, a private network to Redis and Postgres, and the
  encryption keys on both sides (ADR-013, amendment A1, item 7).
- Template analysis runs inside the API process (ADR-014), so the API needs the speech model too.
- `offline_only()` blocks every non-loopback connection while a model loads, which would also hit a remote Redis or Postgres.

Split it later, when one machine is too slow or the dashboard must stay online all day.

## What must change in the code

| # | Where | Today | Needed |
|---|---|---|---|
| 1 | `local_ai/loaders.py`, `pick_device` | Apple GPU or CPU | Also CUDA |
| 2 | `local_ai/loaders.py`, `load_whisper` | CPU, int8 | CUDA, float16; medium size |
| 3 | `local_ai/loaders.py`, `_QwenModel` | bfloat16 | float16 on a T4, which has no fast bfloat16 |
| 4 | `local_ai/loaders.py`, `_MuseTalkModel` | float32; 16 to 18 GB peak measured on the Mac | Half precision, or it may not fit a 15 GB T4 |
| 5 | `_release_memory` and `LazyModel.release` | Free Apple GPU memory only | Free CUDA memory too, so the four models can share one card |
| 6 | `backend/scripts/musetalk_mac.patch` | Face landmarks forced to CPU | Make the device a setting |
| 7 | CUDA libraries | Not installed | CUDA 12 cuBLAS and cuDNN 9 for Whisper (seen in the Kaggle trial). New dependencies |
| 8 | Provider registry | With no providers file, any machine in `local` mode is "This computer" and **accepts real data** | A providers file with `data_rule = "demo_only"` on the rented machine |

Item 8 is a safety gap: without that file, a rented machine would not enforce rule C5.

## Steps

| ID | Step | Who | Needs the Admin's yes |
|---|---|---|---|
| K0 | Choose the provider path and the lip-sync weights route (below) | Admin | Yes |
| K1 | GPU support, items 1 to 6, tests first with fake models; the Mac path stays unchanged | tester, then backend-dev (sonnet) | Plan and assignment |
| K2 | Setup script for a fresh GPU machine, with the `demo_only` providers file and a test that real data is refused | tester, then backend-dev (sonnet) | New dependencies (item 7) |
| K3 | Two-hour paid test on one L4: made-up names only, 10 rows; record time per row, first preview time and memory | Admin rents, agent supplies the commands | Money, about Rs 116 with 18 % GST |
| K4 | Compare with the targets: preview under 2 minutes, 100 videos an hour. Pick T4 or L4 | CEO | No |
| K5 | Backup and restore, start and stop routine, HTTPS login if it leaves the SSH tunnel | tester, then backend-dev (sonnet) | Plan |
| K6 | Real campaign data | Admin | C5 change, licence gate G8, legal sign-off |

**Stop point:** if K3 shows a row is not clearly faster than on the Mac, stop and fix speed before K5.

## Decisions for the Admin

1. **Where the models run.** Recommended: one rented L4. An Indian provider takes UPI and prepaid rupees; the account needs
   PAN and Aadhaar checks, and the minimum top-up is not stated (`docs/research/2026-12-07-gpu-provider-india.md`).
2. **Lip-sync weights.** DD-31 and ADR-012 allow the face-parsing and face-detection weights only on the Admin's Mac. This
   blocks lip sync on Kaggle and on a rented machine alike.
   - (a) Allow them on the Admin's own rented machine for the demo test only. Fast; production stays blocked. Recommended for K3.
   - (b) Replace them first (option A in `docs/research/2026-12-07-g8-licence-options.md`). Needed before K6 in any case.
   - The face-parsing weights come from non-commercial research data, so (a) must stay an internal test.
3. **Rule C5, later.** A rented machine still belongs to someone else. Real voter data there needs a written change to C5.

## If Kaggle is still wanted

Only if Kaggle confirms in writing that this use is allowed, or for the Admin's own learning with made-up data:
- Pack the template and made-up names into a private Kaggle dataset, start a run with `kaggle kernels push --accelerator NvidiaTeslaT4`
  ([official CLI docs](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md)), then download and import the videos.
- The present worker cannot be used as it is: a run cannot reach the Mac's Redis and Postgres. A file-based batch runner is extra
  code that a rented machine does not need.
- Kaggle runs Python 3.13 and this project needs 3.11, so the run would create its own 3.11 environment each time.

## Not checked

- MuseTalk speed and memory on any NVIDIA card; whether the locked torch 2.14.1 runs our models on an L4 or T4.
- E2E Networks' minimum top-up, L4 stock, charges for a stopped machine, and terms on synthetic voice and election content.

## One learning test on Kaggle (2026-12-22)

The Admin said the Kaggle use is educational, not commercial, and allowed one lip-sync test there without asking Kaggle first:
made-up data only, including the two weights that ADR-012 otherwise keeps on the Admin's Mac. It does not cover campaign or
client work, and it approves none of the steps K1 to K6. Notebook: `docs/kaggle/musetalk-t4-test.ipynb`. No result yet.

## Admin approval
- [x] Provider path chosen: ask Kaggle for written permission first (Admin, 2026-12-22)
- [ ] Lip-sync weights route chosen
- [ ] Task assignment approved
- [ ] Spend for K3 approved
