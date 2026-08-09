"""Sleeper trending adds/drops: a free, public, no-auth read on what the crowd
is doing right now. Sleeper doesn't publish a real ADP endpoint, but its
trending-players endpoint (how many rosters added/dropped a player in the last
N hours) is a live behavioral signal for waiver-wire attention -- directly
useful for the "add/drop recommendations" use case.

Docs (unofficial but stable, widely used): GET
https://api.sleeper.app/v1/players/nfl/trending/{add|drop}?lookback_hours=24&limit=25

NOTE: this environment's network egress is restricted to an allowlist that
does not include api.sleeper.app (confirmed via direct test - see chat).
This module is written against the documented, stable public API but has
not been live-tested from this sandbox. Verify on first run under the
GitHub Actions workflow, which has normal internet access.
"""

import datetime as dt

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import PlayerExternalId, Ranking, Source

SLEEPER_TRENDING_URL = "https://api.sleeper.app/v1/players/nfl/trending/{direction}"


def fetch_trending(direction: str, lookback_hours: int = 24, limit: int = 100) -> list[dict]:
    if direction not in ("add", "drop"):
        raise ValueError("direction must be 'add' or 'drop'")
    url = SLEEPER_TRENDING_URL.format(direction=direction)
    resp = httpx.get(url, params={"lookback_hours": lookback_hours, "limit": limit}, timeout=30)
    resp.raise_for_status()
    return resp.json()  # [{"player_id": "<sleeper_id>", "count": <int>}, ...]


def sync_trending(session: Session, lookback_hours: int = 24, limit: int = 100) -> int:
    source = session.scalar(select(Source).where(Source.key == "sleeper"))
    if source is None:
        raise RuntimeError("Run ingestion.registry.seed_sources first")

    sleeper_ids = session.scalars(
        select(PlayerExternalId).where(PlayerExternalId.source_key == "sleeper")
    )
    sleeper_id_to_player = {e.external_id: e.player_id for e in sleeper_ids}

    season = dt.date.today().year
    upserted = 0
    for direction, format_label in (("add", "trending_add"), ("drop", "trending_drop")):
        rows = fetch_trending(direction, lookback_hours=lookback_hours, limit=limit)
        for rank, row in enumerate(rows, start=1):
            player_id = sleeper_id_to_player.get(row.get("player_id"))
            if player_id is None:
                continue  # player not yet in our crosswalk (e.g. practice squad add)

            existing = session.scalar(
                select(Ranking).where(
                    Ranking.source_id == source.id,
                    Ranking.player_id == player_id,
                    Ranking.season == season,
                    Ranking.week.is_(None),
                    Ranking.format == format_label,
                )
            )
            if existing is None:
                existing = Ranking(
                    source_id=source.id,
                    player_id=player_id,
                    season=season,
                    week=None,
                    format=format_label,
                )
                session.add(existing)
            existing.rank = rank
            existing.score = float(row.get("count", 0))
            upserted += 1

    session.commit()
    return upserted


if __name__ == "__main__":
    from db.session import SessionLocal

    with SessionLocal() as session:
        n = sync_trending(session)
        print(f"Synced {n} trending add/drop rankings")
