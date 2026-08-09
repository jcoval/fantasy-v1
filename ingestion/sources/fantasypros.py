"""FantasyPros Expert Consensus Rankings (ECR) -- Set A conventional-wisdom baseline.

Requires FANTASYPROS_API_KEY (HOF-tier subscription, ~$8.99/mo) -- see
.env.example. Not yet tested against a real key/live network from this
sandbox (egress here is restricted to an allowlist that excludes
fantasypros.com); verify the endpoint shape against current docs at
https://www.fantasypros.com/api-data/ once a key is available, since API
providers do change response shapes between versions.
"""

import os

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import PlayerExternalId, Ranking, Source

API_BASE = "https://api.fantasypros.com/public/v2/json/nfl"

# FantasyPros scoring-format query params -> our internal format label
FORMATS = {
    "STD": "standard",
    "PPR": "ppr",
    "HALF": "half_ppr",
}


class FantasyProsClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("FANTASYPROS_API_KEY")
        if not self.api_key:
            raise RuntimeError("FANTASYPROS_API_KEY is not set")

    def fetch_consensus_rankings(
        self, season: int, week: int | None = None, scoring: str = "PPR", position: str = "ALL"
    ) -> list[dict]:
        params = {"scoring": scoring, "position": position}
        if week:
            params["week"] = week
        resp = httpx.get(
            f"{API_BASE}/{season}/consensus-rankings",
            params=params,
            headers={"x-api-key": self.api_key},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json().get("players", [])


def sync_rankings(
    session: Session, season: int, week: int | None = None, scoring: str = "PPR"
) -> int:
    source = session.scalar(select(Source).where(Source.key == "fantasypros"))
    if source is None:
        raise RuntimeError("Run ingestion.registry.seed_sources first")

    fp_id_to_player = {
        e.external_id: e.player_id
        for e in session.scalars(
            select(PlayerExternalId).where(PlayerExternalId.source_key == "fantasypros")
        )
    }

    client = FantasyProsClient()
    players = client.fetch_consensus_rankings(season, week=week, scoring=scoring)
    format_label = FORMATS.get(scoring, scoring.lower())

    upserted = 0
    for row in players:
        fp_id = str(row.get("player_id") or "")
        player_id = fp_id_to_player.get(fp_id)
        raw_name = row.get("player_name")

        existing = None
        if player_id is not None:
            existing = session.scalar(
                select(Ranking).where(
                    Ranking.source_id == source.id,
                    Ranking.player_id == player_id,
                    Ranking.season == season,
                    Ranking.week == week,
                    Ranking.format == format_label,
                )
            )
        if existing is None:
            existing = Ranking(
                source_id=source.id,
                player_id=player_id,
                raw_player_name=None if player_id else raw_name,
                season=season,
                week=week,
                format=format_label,
            )
            session.add(existing)

        existing.rank = row.get("rank_ecr")
        existing.tier = row.get("tier")
        existing.score = row.get("rank_ave")
        upserted += 1

    session.commit()
    return upserted


if __name__ == "__main__":
    import argparse
    import datetime as dt

    from db.session import SessionLocal

    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, default=dt.date.today().year)
    parser.add_argument("--week", type=int, default=None)
    parser.add_argument("--scoring", default="PPR")
    args = parser.parse_args()

    with SessionLocal() as session:
        n = sync_rankings(session, args.season, week=args.week, scoring=args.scoring)
        print(f"Synced {n} FantasyPros rankings")
