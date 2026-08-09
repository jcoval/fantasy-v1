# fantasy-v1

A fantasy football app that builds a "player quality" signal from two kinds of
sources (see `docs/research/player-quality-sources.md` for the full research
and rationale):

- **Foundation + conventional wisdom**: nflverse play-by-play data, FantasyPros
  consensus rankings, Sleeper crowd behavior.
- **Insider / charting / camp-intel**: PFF, The Athletic, Reception
  Perception, FTN, Matt Waldman's RSP, and others — sources whose edge comes
  from proprietary access or labor (route charting, beat sourcing, film
  grading), not just stat modeling.
- **News-feed layer**: RotoWire/RotoBaller, standing in for direct
  X/Twitter monitoring (not usable here — see that doc for why).

## Architecture

- **Ingestion** (`ingestion/`): one module per source under
  `ingestion/sources/`. Each exposes a `sync(session)`-shaped function that
  upserts into Postgres. Free/working sources: `nflverse.py`, `sleeper.py`,
  `news_feeds.py`, `fantasypros.py` (needs a cheap API key), and
  `ftn.py`'s `sync_free_charting` (FTN's play-level charting data --
  play action, motion, blitzers, contested catches, drops, etc. -- pulled
  free via `nfl_data_py.import_ftn_data()`/nflverse, no FTN subscription
  needed for this slice of it). Paid/scraper sources are stubbed with
  `NotImplementedError` and a docstring describing exactly what's needed to
  finish them.
- **Database** (`db/`): SQLAlchemy models + Alembic migrations. Core tables:
  `players` (canonical player, keyed by nflverse `gsis_id`),
  `player_external_ids` (crosswalk to every other source's player ID —
  populated for free via `nfl_data_py.import_ids()`), `player_stats_weekly`,
  `play_charting` (free FTN play-level charting, game/play-context not yet
  attributed to specific players), `rankings`, `news_items`,
  `ingestion_runs` (observability log for each job).
- **App** (`app/`): a small FastAPI + Jinja2 UI to browse players, their
  weekly stats, rankings by source, and recent news.
- **Scheduling** (`.github/workflows/ingest.yml`): daily GitHub Actions
  cron job. This runs on GitHub's own runners deliberately — the ingestion
  code was developed in a sandboxed environment whose network egress is
  restricted to an allowlist (GitHub/PyPI/npm only), so most source sites
  are unreachable from there. GitHub Actions has normal internet access and
  is where this is meant to actually run daily.

## Local development setup

Requires Python 3.11+ and a Postgres server (local install or `docker compose up -d`
if Docker is available; a native `postgresql` install works identically).

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# create the dev + test databases and a `fantasy` role (adjust for your setup)
createdb fantasy
createdb fantasy_test

cp .env.example .env   # fill in DATABASE_URL and any API keys you have

export DATABASE_URL="postgresql+psycopg://fantasy:fantasy@localhost:5432/fantasy"
.venv/bin/alembic upgrade head
.venv/bin/python -m ingestion.registry          # seed the sources table
.venv/bin/python -m scripts.run_daily_ingestion # run all ingestion jobs once

# also migrate the test DB once (tests never touch the dev DB):
DATABASE_URL="postgresql+psycopg://fantasy:fantasy@localhost:5432/fantasy_test" .venv/bin/alembic upgrade head
.venv/bin/pytest

.venv/bin/uvicorn app.main:app --reload --port 8000   # then open http://localhost:8000
```

## Setting up the daily GitHub Actions job

1. **Hosted Postgres**: create a free database (e.g. [Neon](https://neon.tech)
   or [Supabase](https://supabase.com)) and copy its connection string.
2. In the `jcoval/fantasy-v1` repo settings, add these as **Actions secrets**
   (Settings → Secrets and variables → Actions):
   - `DATABASE_URL` (required) — the hosted Postgres connection string, in
     SQLAlchemy form: `postgresql+psycopg://user:pass@host/dbname`
   - `FANTASYPROS_API_KEY` — once you've subscribed to the FantasyPros HOF
     tier (~$8.99/mo)
   - `PFF_EMAIL` / `PFF_PASSWORD`, `ATHLETIC_EMAIL` / `ATHLETIC_PASSWORD`,
     `RECEPTION_PERCEPTION_EMAIL` / `RECEPTION_PERCEPTION_PASSWORD`,
     `FTN_API_KEY` — only needed once those sources' ingestion modules are
     built out (currently stubbed; see `ingestion/sources/`)
3. The workflow runs daily at 10:00 UTC, or trigger it manually from the
   Actions tab (`workflow_dispatch`).

## What's built vs. stubbed

Run `python -m scripts.run_daily_ingestion` and check the `ingestion_runs`
table (or the console output) — every source reports `success`, `failed`, or
`skipped` (not implemented yet) on every run, so this is always
self-documenting. As of this commit: `nflverse` and `fantasypros` (client
code) are complete; `sleeper` and `news_feeds` are complete but unverified
against live network (written against documented, stable public
endpoints/feeds — see each module's docstring); everything under
"insider/charting" in `docs/research/player-quality-sources.md` beyond that
is stubbed with a clear description of what's left to build.
