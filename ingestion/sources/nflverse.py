"""Foundation data layer: free, open-source, no auth required.

Two jobs:
  - sync_players: pulls the nflverse/dynastyprocess ID crosswalk (gsis, sleeper,
    fantasypros, pff, espn, yahoo, cbs, rotowire, rotoworld, ktc IDs all in one
    table) via nfl_data_py, and upserts Player + PlayerExternalId rows. This is
    what lets every other source's scraper resolve "Ja'Marr Chase" to the same
    canonical player_id without fuzzy name matching.
  - sync_weekly_stats: pulls weekly stat lines (targets, air yards, target
    share, EPA, fantasy points, etc.) via nflreadpy and upserts PlayerStatWeekly.

Two different underlying libraries on purpose: nfl_data_py's `import_ids()` is
the only place we found the full cross-platform ID crosswalk, while nflreadpy
is the actively maintained package with current-season weekly stats. Both key
off the same `gsis_id` format, so they join cleanly downstream.
"""

import datetime as dt

import nfl_data_py as nfl_data_py
import nflreadpy as nfl
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Player, PlayerExternalId

# Column in nfl_data_py's import_ids() -> source_key used in PlayerExternalId
ID_CROSSWALK_COLUMNS = {
    "sleeper_id": "sleeper",
    "fantasypros_id": "fantasypros",
    "pff_id": "pff",
    "espn_id": "espn",
    "yahoo_id": "yahoo",
    "cbs_id": "cbs",
    "rotowire_id": "rotowire_news",
    "rotoworld_id": "rotoworld_news",
    "ktc_id": "keeptradecut",
}


def _clean_id(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = str(value).strip()
    return text or None


def sync_players(session: Session) -> int:
    ids_df = nfl_data_py.import_ids()
    ids_df = ids_df[ids_df["gsis_id"].notna()]

    upserted = 0
    existing_by_gsis = {p.gsis_id: p for p in session.scalars(select(Player))}

    for row in ids_df.itertuples(index=False):
        row_dict = row._asdict()
        gsis_id = _clean_id(row_dict.get("gsis_id"))
        if not gsis_id:
            continue

        player = existing_by_gsis.get(gsis_id)
        birthdate = row_dict.get("birthdate")
        birthdate = birthdate.date() if isinstance(birthdate, (dt.date, dt.datetime)) else None

        if player is None:
            player = Player(gsis_id=gsis_id)
            session.add(player)
            existing_by_gsis[gsis_id] = player

        player.full_name = row_dict.get("name") or player.full_name or "Unknown"
        player.position = row_dict.get("position")
        player.team = row_dict.get("team")
        player.college = row_dict.get("college")
        player.birthdate = birthdate or player.birthdate
        upserted += 1

    session.flush()  # assign player.id before writing external ids

    existing_ext = {
        (e.source_key, e.external_id) for e in session.scalars(select(PlayerExternalId))
    }

    for row in ids_df.itertuples(index=False):
        row_dict = row._asdict()
        gsis_id = _clean_id(row_dict.get("gsis_id"))
        if not gsis_id:
            continue
        player = existing_by_gsis.get(gsis_id)
        if player is None:
            continue

        for column, source_key in ID_CROSSWALK_COLUMNS.items():
            external_id = _clean_id(row_dict.get(column))
            if not external_id:
                continue
            key = (source_key, external_id)
            if key not in existing_ext:
                session.add(
                    PlayerExternalId(
                        player_id=player.id, source_key=source_key, external_id=external_id
                    )
                )
                existing_ext.add(key)

    session.commit()
    return upserted


def sync_weekly_stats(session: Session, seasons: list[int]) -> int:
    # Local import to avoid an unused top-level import (sync_players doesn't need this model).
    from db.models import PlayerStatWeekly

    # Fetch one season at a time: the current season has no weekly-stats file
    # yet before its first games are played (nflreadpy 404s), and that
    # shouldn't take down a re-fetch of prior, already-available seasons.
    frames = []
    for season in seasons:
        try:
            frames.append(nfl.load_player_stats(seasons=[season]).to_pandas())
        except Exception as exc:  # noqa: BLE001 - e.g. season hasn't started yet
            print(f"nflverse: skipping season {season} weekly stats ({exc})")
    if not frames:
        return 0
    stats = pd.concat(frames, ignore_index=True)
    stats = stats[stats["season_type"] == "REG"]

    players_by_gsis = {p.gsis_id: p for p in session.scalars(select(Player))}
    existing = {
        (row.player_id, row.season, row.week): row
        for row in session.scalars(select(PlayerStatWeekly))
    }

    upserted = 0
    for row in stats.itertuples(index=False):
        row_dict = row._asdict()
        gsis_id = row_dict.get("player_id")
        player = players_by_gsis.get(gsis_id)
        if player is None:
            continue  # not in the ID crosswalk yet (e.g. practice-squad-only player); skip

        season = int(row_dict["season"])
        week = int(row_dict["week"])
        key = (player.id, season, week)
        stat_row = existing.get(key)
        if stat_row is None:
            stat_row = PlayerStatWeekly(player_id=player.id, season=season, week=week)
            session.add(stat_row)
            existing[key] = stat_row

        stat_row.team = row_dict.get("team")
        stat_row.opponent = row_dict.get("opponent_team")
        stat_row.targets = row_dict.get("targets")
        stat_row.receptions = row_dict.get("receptions")
        stat_row.receiving_yards = row_dict.get("receiving_yards")
        stat_row.receiving_tds = row_dict.get("receiving_tds")
        stat_row.rush_attempts = row_dict.get("carries")
        stat_row.rushing_yards = row_dict.get("rushing_yards")
        stat_row.rushing_tds = row_dict.get("rushing_tds")
        stat_row.pass_attempts = row_dict.get("attempts")
        stat_row.passing_yards = row_dict.get("passing_yards")
        stat_row.passing_tds = row_dict.get("passing_tds")
        stat_row.interceptions = row_dict.get("passing_interceptions")
        stat_row.air_yards = row_dict.get("receiving_air_yards")
        stat_row.target_share = row_dict.get("target_share")
        stat_row.air_yards_share = row_dict.get("air_yards_share")
        epa = row_dict.get("receiving_epa")
        if epa is None or (isinstance(epa, float) and pd.isna(epa)):
            epa = row_dict.get("rushing_epa") or row_dict.get("passing_epa")
        stat_row.epa = epa
        stat_row.fantasy_points_ppr = row_dict.get("fantasy_points_ppr")
        upserted += 1

    session.commit()
    return upserted


if __name__ == "__main__":
    import argparse

    from db.session import SessionLocal

    parser = argparse.ArgumentParser()
    parser.add_argument("--seasons", type=int, nargs="+", default=[dt.date.today().year - 1])
    args = parser.parse_args()

    with SessionLocal() as session:
        n_players = sync_players(session)
        print(f"Synced {n_players} players")
        n_stats = sync_weekly_stats(session, args.seasons)
        print(f"Synced {n_stats} weekly stat lines for seasons {args.seasons}")
