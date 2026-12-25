<div align="center">

<img src="docs/design/brand/logo.svg" alt="VidGen Studio" height="72">

# VidGen Studio

**One template video. Thousands of personalised videos.**

Upload a video and a sheet of names. VidGen Studio replaces the spoken name, re-syncs the lips, marks every file as AI-generated in its metadata and hands you a folder of ready-to-send MP4s.

[![CI](https://github.com/singla25/video-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/singla25/video-generator/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/dashboard-React_19-61DAFB?logo=react&logoColor=black)
![PostgreSQL 16](https://img.shields.io/badge/database-PostgreSQL_16-4169E1?logo=postgresql&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-Apple_silicon_%7C_Intel-000000?logo=apple&logoColor=white)

[Features](#features) · [Demo](#demo) · [How it works](#how-it-works) · [Performance](#performance) · [Testing](#testing) · [Known limits](#known-limits) · [Install on macOS](#install-on-macos) · [Troubleshooting](#troubleshooting)

</div>

---

## Features

| | |
|---|---|
| **Batch personalisation** | Upload a template (MP4/MOV) and a `.xlsx`/`.csv` sheet. Only the name slot changes; the rest of the audio and video is untouched. |
| **Hindi and Latin names** | Devanagari support with transliteration and a per-row *spoken name* override. You can play every name before rendering. |
| **Safe by design** | Consent file required before a template can be used. The file metadata marks every video as AI-generated and records the creator, date and batch. A visible label is off by default (`VIDGEN_LABEL_STYLE=bubble` or `band` turns it on). |
| **Preview gate** | Row 1 is rendered first; the batch starts only after you approve it. |
| **Reliable queue** | Each row is an independent job with one automatic retry. Pause, resume, cancel and retry-failed at any time. |
| **Clear results** | Live progress and ETA, failure breakdown by reason, batch history, a Videos page with restore for deleted videos, per-video download, ZIP of all outputs and a failures CSV. |
| **Two lip sync options** | Standard (MuseTalk) is the fast default. Higher quality (LatentSync 1.5) is slower, needs its own setup and is for demo data only, because of its model licence ([ADR-015](docs/decisions/ADR-015-latentsync-option.md)). |
| **Privacy** | Names and IDs are encrypted at rest, logs contain no personal data, finished videos are kept until you delete them, and deleted videos and unused drafts are removed after 30 days. |
| **Built to scale** | Large sheets (100,000 rows) and downloads are streamed, never loaded fully into memory. |

## Demo

[![Preview of the demo: upload a video and a sheet of names, check a preview, get one video per name](docs/assets/videos/vidgen-demo-preview.webp)](docs/assets/videos/vidgen-demo.mp4)

**[Watch the full demo with sound](docs/assets/videos/vidgen-demo.mp4)** (1 min 42 s). The presenter is AI-generated, the voices and lip movements are made with AI, and all names are made up.

Before and after comparisons: [pause after a name](docs/assets/videos/before-after-pause.mp4) (24 s) · [very long name](docs/assets/videos/before-after-long-name.mp4) (9 s)

## How it works

```mermaid
flowchart LR
    U[Browser<br/>React dashboard] -->|HTTP / session cookie| A[FastAPI API]
    A --> S[Services]
    S --> D[(PostgreSQL)]
    S -->|enqueue row jobs| Q[(Redis queue)]
    Q --> W[Dramatiq worker]
    W --> F[FFmpeg<br/>splice · mark · encode]
    W --> M[AI adapters<br/>speech · voice · lip sync]
    W --> ST[(File storage)]
    A --> ST
```

1. **Upload** the template, consent file and sheet. Rows are validated; bad rows are skipped with a reason.
2. **Analyse** the template: the name is located with word timestamps, or you mark the slot by hand. The profile is reused by later batches.
3. **Preview** row 1 and approve it.
4. **Render**: the API only creates jobs; workers render in the background, so the web app stays responsive.
5. **Deliver**: `<ID>.mp4` files plus `manifest.csv` in the output folder.

AI models sit behind swappable interfaces. In the default **fake** mode no models run (fast, for development and tests). The **local** mode runs real models on Apple silicon (see [AI mode](#ai-mode)).

## Technology

| Layer | Technology |
|---|---|
| API | Python 3.11, FastAPI, Uvicorn, Pydantic Settings |
| Data | PostgreSQL 16, SQLAlchemy 2, Alembic |
| Queue | Redis 7, Dramatiq |
| Video / audio | FFmpeg and ffprobe, Pillow (label rendering) |
| Dashboard | React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Query, Recharts |
| Security | Argon2 password hashing, encrypted personal data (`cryptography`), CSRF protection |
| Local AI (optional) | faster-whisper, Qwen (spelling), Chatterbox TTS, MuseTalk, LatentSync 1.5 (optional), MediaPipe, PyTorch |

## Performance

Measured on **2026-12-24** on a MacBook with an Apple M4 Pro, 24 GB RAM, macOS 27.3.1, with the real models running locally. Template: an AI-made presenter, 768x1344, 10.1 s. Made-up names, one render at a time.

| Measure | Standard lip sync | Higher quality |
|---|---|---|
| Names rendered | 20 of 20 passed the output checks | 2 of 2 |
| Seconds per video | mean 28.6 · median 27.4 · P95 47.4 · range 11.2 to 51.3 | 86.7 and 124.1 |
| First preview | 23.5 s (38.6 s right after the worker starts) | 99.8 s |
| Batch of 20 | 9 min 45 s | not measured |
| Peak worker memory | 16.0 GB | 21.1 GB |

Template analysis took 2.5 s. Each output was about 3 MB (H.264, yuv420p, AAC).

The web app itself, in fake mode on a 4-core Linux machine:

| Measure | Result |
|---|---|
| Checking a sheet | 1,000 rows 0.09 s · 10,000 rows 0.9 s · 100,000 rows 9.1 s |
| 20 people using it at once | 95% of requests answered within 0.5 s |
| 100 people at once | slows to 4.2 s, does not crash |

To measure your own runs, load your `.env` into the shell and run `.venv/bin/python scripts/bench_stats.py`. It prints counts and timings only.

## Testing

Last full round: **2026-12-24**. Full results, method and every defect: [test report](docs/reports/TEST-REPORT-2026-12-24.md).

| Area | Result |
|---|---|
| Backend tests | 5,019 passed, 9 skipped |
| Dashboard tests | 753 passed |
| Browser end-to-end tests | 50 passed, 28 skipped |
| Coverage | backend 96.1% · dashboard 95.6% of lines |
| Lint and types (`ruff`, `mypy --strict`, `eslint`, `tsc`) | clean |
| Real-AI run | 20 of 20 names passed |
| Recovery | a force-killed worker finished the batch with no duplicate videos |
| Not yet done | user acceptance and beta testing with real users; Safari, Firefox, Windows |

## Known limits

- **Lips still look AI-made**, in both options. Better lip sync is planned for Version 2.
- **The row time limit does not work**, so a stuck model can hold the queue. Restart the worker if a row never finishes.
- **There is no log out button.** A session ends after 120 minutes.
- **The wrong-password lock can be bypassed** from the same machine. Do not expose the app to a network.
- **A half-copied video is accepted** and fails later with a message about the voice. Upload the file again.
- **Names with accents, digits or other scripts** (José, Tamil, Bengali, Urdu) are skipped.
- **`bench_stats.py --json` crashes.** Use the table output.
- **Not for real campaigns or client work yet:** some model licences and legal sign-off are open.

## System requirements

| | Fake mode (demo / development) | Local AI mode (pilot) |
|---|---|---|
| Mac | Apple silicon or Intel (Intel not tested) | Apple silicon only |
| Memory | Not benchmarked | 24 GB works: 16 GB peak (standard), 21 GB (higher quality). The Mac swaps, so close other apps |
| Disk | Space for videos and Docker volumes | About 25 GB for the project folder with models |
| Network | Needed for installs | Also for the first model download |

The install steps below were last verified on 2026-11-11 (macOS 27.0.1, uv 0.13.1, Node.js 26.12.0, FFmpeg 9.0.2, Docker Compose v5.6.0).

### Dependencies

| Dependency | Purpose | Version | Install manually? |
|---|---|---|---|
| Docker Desktop (Compose v2) | Runs PostgreSQL and Redis | recent | **Yes** |
| PostgreSQL | Database | 16 (container) | No, via Docker |
| Redis | Job queue | 7 (container) | No, via Docker |
| [uv](https://docs.astral.sh/uv/) | Python and package manager | recent | **Yes** |
| Python | Backend | 3.11 (`>=3.11,<3.12`) | No, uv installs it |
| Node.js + npm | Dashboard | 22 in CI; 26 verified on macOS | **Yes** |
| FFmpeg (includes ffprobe) | Video and audio processing | recent | **Yes** |
| Python packages | From `pyproject.toml` / `uv.lock` | locked | No, `uv sync` |
| npm packages | From `frontend/package-lock.json` | locked | No, `npm ci` |
| `local-ai` extra | Real AI models | pinned in `pyproject.toml` | No, installed by `dev_up.sh` in local mode |

No paid or external online service is required.

## Choose your mode

| Mode | Where the AI runs | You need | Status |
|------|-------------------|----------|--------|
| `fake` | Nowhere: test stand-ins, no models, no cost | Docker | Ready |
| `local` | Natively on your Mac (Apple GPU) | Apple silicon; 24 GB tested | Ready with `scripts/dev_up.sh` (pilot) |
| `modal` | On Modal cloud GPUs. **Demo and learning data only, never real voter data** | A Modal account with credit and a token pair | **Parked (budget).** The code and the Modal app (`backend/modal_app/app.py`) are written and tested offline and stay in the project behind the `modal` mode flag. Not deployed, never run live, no payment planned. Lip sync on Modal is not available (licence decision pending). See [ADR-013](docs/decisions/ADR-013-cloud-gpu-modal.md) |

Docker cannot use the Apple GPU, so `local` AI never runs inside a container.

**Kaggle** is not a render worker. You can use a Kaggle notebook by hand to try the models on a free GPU, but the app never connects to it. A free Kaggle GPU can be used by hand to measure the models: see [docs/kaggle/KAGGLE-T4-TRIAL.md](docs/kaggle/KAGGLE-T4-TRIAL.md). Made-up demo data only.

### Where to render

When you approve a preview, the dashboard asks **where to render**: on this computer, or on a cloud provider when one is set up. A provider that is for demo data only is not offered for a batch that holds real data. Each cloud provider has a **spend cap**; when it is reached the batch pauses.

The cap is a soft limit. With N rows rendering at once it can be passed by up to N-1 rows' cost. The cloud provider's own workspace limit is the hard stop, so always set one there too.

## Quick start with Docker and the installer

The guided installer needs only `python3`. It checks Docker, uv, Node and FFmpeg, asks for the mode, writes `.env` with owner-only permissions (0600) and sets your admin password (hidden input, at least 12 characters; only its hash is saved).

```bash
docker compose up -d                   # PostgreSQL and Redis first (the installer can then apply migrations)
python3 scripts/setup.py               # answer the questions; migrations only run if you type y
docker compose --profile app up -d     # API, worker and dashboard in containers
```

Open **http://localhost:5173**. The API answers at `http://127.0.0.1:8000/api/health`.

- **Run it again** at any time. It asks before overwriting `.env`, and it keeps your encryption keys, so data that is already stored stays readable.
- **Ports:** set `VIDGEN_API_PORT`, `VIDGEN_DASHBOARD_PORT`, `VIDGEN_DB_PORT` or `VIDGEN_REDIS_PORT` before `docker compose` to use other ones.
- **Media** (templates and outputs) is kept in the host folder `./media` (change it with `VIDGEN_MEDIA_DIR`), not inside a container.
- **Local mode:** the installer sets `VIDGEN_DOCKER_WORKERS=0`, so no worker container starts. But in local AI mode template analysis (speech-to-text) runs in the **API process**, and the Docker image is built without the `local-ai` extra and without the weights, so **the Docker API cannot analyse a template in local mode yet**. `python3 scripts/setup.py native-worker` (add `--print` to preview its settings with secrets hidden) only starts the worker on your Mac; it does not fix analysis. For local AI use `VIDGEN_AI_MODE=local scripts/dev_up.sh` (everything native; only PostgreSQL and Redis in Docker; the tested route, steps below). A first-run checklist is in `docs/checklists/NATIVE-WORKER-FIRST-RUN.md`.
- **Stop:** `docker compose --profile app down`. Your data stays in Docker volumes and `./media`.

## Install on macOS

Works on Apple silicon and Intel. Commands assume [Homebrew](https://brew.sh).

**1. Install the tools**

```bash
xcode-select --install                 # command line tools (skip if already installed)
brew install uv node ffmpeg
brew install --cask docker             # then open Docker Desktop once and wait until it is running
```

CI uses Node.js 22, but Homebrew deprecated the `node@22` formula on 2026-10-30, and it is keg-only (not on your `PATH` by default). The guide was verified with the current `node` formula (26.12.0). If you need exactly Node 22, run `brew install node@22` and add `$(brew --prefix node@22)/bin` to your `PATH`.

**2. Get the code and dependencies**

```bash
git clone https://github.com/singla25/video-generator.git
cd video-generator
uv sync                                # installs Python 3.11 and backend packages
(cd frontend && npm ci)                # dashboard packages
```

**3. Start the database and queue**

```bash
docker compose up -d
docker compose ps                      # postgres and redis should be "healthy"
```

**4. Configure and create your admin login**

```bash
scripts/dev_up.sh                      # first run creates .env with random secrets, then asks for the admin step
.venv/bin/python scripts/dev_setup.py create-admin   # type a password (hidden; only its hash is saved)
```

`.env` is git-ignored and holds local secrets. Never commit or share it. `.env.example` lists the variables.

**5. Start the app**

```bash
scripts/dev_up.sh
```

The first start lists any database migrations that are not applied yet and asks `y/N`. Answer `y` to create the tables. With no answer, nothing is applied and nothing starts. Run it from an interactive terminal: if the input is piped or redirected, the script refuses to apply migrations.

**6. Verify**

```bash
curl http://127.0.0.1:8000/api/health  # API
```

Open **http://localhost:5173** and log in with your admin password.

**7. Stop**

```bash
scripts/dev_down.sh                    # stops API, worker and dashboard
docker compose down                    # optional: stops PostgreSQL and Redis (data is kept in Docker volumes)
```

### AI mode

By default the app runs with **fake** AI adapters (no models, no cost). To try the real models on an Apple-silicon Mac, set `VIDGEN_AI_MODE=local` in `.env` (or the shell) and run `scripts/dev_up.sh`. This installs the `local-ai` extra, downloads weights on first use into `backend/spikes/m2_mac/work/local_ai_weights` (override with `VIDGEN_LOCAL_AI_WEIGHTS_DIR`) and renders one video at a time. This is a pilot; details in [docs/plans/m2-local-real-ai.md](docs/plans/m2-local-real-ai.md).

Optional setting: `VIDGEN_WARM_UP_ON_START` (default off) loads each AI model once at worker start, one at a time, so a missing weight shows immediately. It does not keep models in memory.

## Usage

1. **Log in** at http://localhost:5173.
2. **Templates:** upload your template video and the consent file, tick the confirmation, and confirm the name slot.
3. **New batch:** upload the sheet, map the Name, ID and optional Spoken-name columns, and review skipped rows.
4. **Preview:** check the rendered preview of row 1 and approve it to start.
5. **Monitor:** the Overview and batch pages show progress, ETA and failures. Pause, resume, cancel or retry failed rows.
6. **Download:** single videos, a ZIP of all outputs, or the failures CSV. **History** lists past batches.

### Finding the name in the template

Type the name as it is spoken in the template, in Roman letters (for example `Rahul`). The app listens to the template and matches by **sound**, so `Rahul` and the Devanagari word `राहुल` count as the same name. If no word is close enough, the dashboard shows up to **3 closest words** with their time and how close they are; press **Use this word** to mark the slot. If the spoken suffix (`जी`) comes right after the name, the slot covers it too, because the voice says its own. A template added before 2026-12-24 keeps its old slot: upload it again, or move the slot's end to after the `जी`. You always confirm the slot yourself.

- Setting: `VIDGEN_NAME_MATCH_THRESHOLD` (default `0.8`, from 0 to 1). Lower finds more but guesses more.
- To compare Whisper sizes on your own demo templates (offline, no downloads), run `backend/scripts/whisper_size_test.py --weights-root <folder with small/ and medium/ subfolders> --name Rahul --audio <16 kHz mono wav>`. First result: [docs/reports/WHISPER-SIZE-TEST-2026-11-22.md](docs/reports/WHISPER-SIZE-TEST-2026-11-22.md). It is one demo clip, so no default was changed.

## Troubleshooting

<details>
<summary><b>"Postgres or redis is not reachable"</b></summary>

Docker Desktop is not running or the containers are down. Open Docker Desktop, then `docker compose up -d` and check `docker compose ps`.
</details>

<details>
<summary><b>Port already in use (8000, 5173, 5432, 6379)</b></summary>

Find the process with `lsof -i :5432`. With `scripts/dev_up.sh` the API (8000) and dashboard (5173) ports are fixed. With the Docker app, set `VIDGEN_API_PORT` / `VIDGEN_DASHBOARD_PORT`. For PostgreSQL and Redis set `VIDGEN_DB_PORT` / `VIDGEN_REDIS_PORT` before `docker compose up -d` and update the URLs in `.env`. Do not run `scripts/dev_up.sh` and the Docker app at the same time: both use ports 8000 and 5173.
</details>

<details>
<summary><b>"Run 'uv sync' first" or "Run 'cd frontend && npm ci' first"</b></summary>

Install the packages as in step 2, then run `scripts/dev_up.sh` again.
</details>

<details>
<summary><b>Nothing starts after the migration question</b></summary>

Run the script from an interactive terminal and answer `y`. Without a terminal it never applies migrations.
</details>

<details>
<summary><b>The dashboard shows "The database needs migration ..."</b></summary>

The database is behind the code. Most pages answer 503 until the admin applies the migration. The app never applies migrations by itself: run the guided start (it asks y/N) or the migration command, then reload. The page recovers within a few seconds.
</details>

<details>
<summary><b>Something fails after start</b></summary>

Read the logs in `.dev/logs/` (`api.log`, `worker.log`, `web.log`, `migrate.log`).
</details>

<details>
<summary><b>Devanagari text in the AI label looks wrong</b></summary>

The fonts ship with the app. Correct Devanagari needs complex text shaping (Pillow's RAQM layout, which uses FriBiDi). Without it, vowel signs land in the wrong place (for example जनति instead of जनित).

Check: `.venv/bin/python -c "from PIL import features; print(features.check('raqm'), features.check('fribidi'))"` should print `True True`. If it doesn't, run `brew install fribidi` and restart the app.

*Verified on 2026-11-11 (Apple M4 Pro, macOS 27.0.1): with Homebrew `fribidi` 1.0.17 installed, both checks are `True` and the label renders correctly. The case without `fribidi` was not tested, because it was already installed on that Mac. On Linux, CI installs `libraqm0` and `libfribidi0`.*
</details>

## Development

```bash
uv run pytest -q                              # backend tests
uv run ruff check backend tests               # lint
uv run mypy --strict backend/vidgen           # types
(cd frontend && npm test)                     # dashboard tests
```

CI runs the same checks on every pull request.

## Project structure

```
backend/vidgen/   api/ · services/ · domain/ · ports/ · infrastructure/ · worker/
backend/migrations/   Alembic migrations (PostgreSQL)
frontend/         React dashboard (Vite, TypeScript, Tailwind)
scripts/          setup.py (installer) · dev_up.sh · dev_down.sh · dev_setup.py · bench_stats.py
tests/            unit · integration · e2e
docs/             plans · decisions (ADRs) · requirements · development-workflow.md
docker-compose.yml   PostgreSQL 16 + Redis 7 for local use
```

More detail: [architecture decisions](docs/decisions/), [requirements](docs/requirements/REQ-001-personalized-video-batch.md), [contributor workflow](docs/development-workflow.md).

## License and support

No license file is included in this repository yet, so all rights are reserved by default. Contact the owner before reuse.

Questions and bug reports: [GitHub Issues](https://github.com/singla25/video-generator/issues).
