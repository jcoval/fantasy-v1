"""Entry point for the scheduled daily ingestion run (see .github/workflows/ingest.yml).

Runs every free/working source; paid sources with credentials configured run
automatically once their env vars are set, sources still stubbed are skipped
with a warning rather than failing the whole run.

Each job is wrapped in an IngestionRun row so failures are visible in the DB
(query `select * from ingestion_runs order by started_at desc`) instead of
only in CI logs.
"""

import datetime as dt
import sys
import traceback
from collections.abc import Callable

from sqlalchemy.orm import Session

from db.models import IngestionRun
from db.session import SessionLocal
from ingestion.registry import seed_sources
from ingestion.sources import ftn, news_feeds, nflverse, sleeper


def _run_job(session: Session, source_key: str, fn: Callable[[], int]) -> None:
    run = IngestionRun(source_key=source_key, status="running")
    session.add(run)
    session.commit()

    try:
        count = fn()
        run.status = "success"
        run.records_ingested = count
        print(f"[{source_key}] OK - {count} records")
    except NotImplementedError as exc:
        run.status = "skipped"
        run.error_message = str(exc)
        print(f"[{source_key}] SKIPPED - {exc}")
    except Exception as exc:  # noqa: BLE001 - one source's failure shouldn't kill the run
        run.status = "failed"
        run.error_message = f"{exc}\n{traceback.format_exc()}"
        print(f"[{source_key}] FAILED - {exc}", file=sys.stderr)
    finally:
        run.finished_at = dt.datetime.now(dt.timezone.utc)
        session.commit()


def main() -> None:
    season = dt.date.today().year
    with SessionLocal() as session:
        seed_sources(session)

        _run_job(session, "nflverse_players", lambda: nflverse.sync_players(session))
        _run_job(
            session,
            "nflverse_weekly_stats",
            lambda: nflverse.sync_weekly_stats(session, [season, season - 1]),
        )
        _run_job(session, "sleeper_trending", lambda: sleeper.sync_trending(session))
        _run_job(
            session,
            "ftn_free_charting",
            lambda: ftn.sync_free_charting(session, [season, season - 1]),
        )

        for feed_key in news_feeds.FEEDS:
            _run_job(session, feed_key, lambda k=feed_key: news_feeds.sync_feed(session, k))

        from ingestion.sources import fantasypros

        _run_job(session, "fantasypros", lambda: fantasypros.sync_rankings(session, season))


if __name__ == "__main__":
    main()
