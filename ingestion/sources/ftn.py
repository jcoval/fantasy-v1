"""FTN Data -- Set B, professional play-by-play charting.

FREE PATH (built, working): `sync_free_charting` pulls FTN's play-level
charting data through `nfl_data_py.import_ftn_data()` -- play action, screen,
RPO, motion, blitzers, pass rushers, contested catches, drops,
interception-worthy throws, etc. -- and upserts into the `play_charting`
table. Verified live from this sandbox (GitHub-hosted, so reachable) against
the 2024 season: 48k+ rows. This is game/play-context charting, not
per-player (no player_id in FTN's free export) -- see PlayCharting's
docstring in db/models.py for how a future job could attribute plays to
specific passers/receivers by joining against nflverse play-by-play data.

PAID PATH (not built): a real API at $599/yr, or CSV export at $59.99-69.99/yr,
for FTN's full per-player route/coverage charting. Only worth it once the
free path above is judged insufficient -- compare what's actually missing
before paying. If pursued: API tier becomes an httpx client keyed on
FTN_API_KEY (.env.example); CSV tier becomes a scheduled download-and-parse
of exported CSVs (needs an authenticated session, not just an API key).
"""

import nfl_data_py as nfl_data_py
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import PlayCharting

# Columns typed as int/bool in db.models.PlayCharting. Pandas represents
# missing charting values as NaN (even in otherwise-integer/bool columns,
# which upcasts the whole column to float64) -- binding a raw NaN to an
# Integer/Boolean column blows up with psycopg.errors.NumericValueOutOfRange,
# so these need explicit None-conversion before assignment.
_INT_COLUMNS = ("n_offense_backfield", "n_defense_box", "n_blitzers", "n_pass_rushers")
_BOOL_COLUMNS = (
    "is_no_huddle", "is_motion", "is_play_action", "is_screen_pass", "is_rpo",
    "is_trick_play", "is_qb_out_of_pocket", "is_interception_worthy", "is_throw_away",
    "is_catchable_ball", "is_contested_ball", "is_created_reception", "is_drop",
    "is_qb_sneak", "is_qb_fault_sack",
)


def _clean(value):
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def _int_or_none(value) -> int | None:
    value = _clean(value)
    return int(value) if value is not None else None


def _bool_or_none(value) -> bool | None:
    value = _clean(value)
    return bool(value) if value is not None else None


def sync_free_charting(session: Session, seasons: list[int]) -> int:
    frames = []
    for season in seasons:
        try:
            frames.append(nfl_data_py.import_ftn_data([season]))
        except Exception as exc:  # noqa: BLE001 - e.g. season not charted yet
            print(f"ftn: skipping season {season} charting data ({exc})")

    if not frames:
        return 0

    charting = pd.concat(frames, ignore_index=True)

    existing = {
        (row.nflverse_game_id, row.nflverse_play_id): row
        for row in session.scalars(select(PlayCharting))
    }

    upserted = 0
    for row in charting.itertuples(index=False):
        row_dict = row._asdict()
        game_id = row_dict.get("nflverse_game_id")
        play_id = row_dict.get("nflverse_play_id")
        if not game_id or play_id is None:
            continue

        key = (game_id, int(play_id))
        play = existing.get(key)
        if play is None:
            play = PlayCharting(nflverse_game_id=game_id, nflverse_play_id=int(play_id))
            session.add(play)
            existing[key] = play

        play.season = _int_or_none(row_dict.get("season"))
        play.week = _int_or_none(row_dict.get("week"))
        play.starting_hash = _clean(row_dict.get("starting_hash"))
        play.qb_location = _clean(row_dict.get("qb_location"))
        play.read_thrown = _clean(row_dict.get("read_thrown"))
        for col in _INT_COLUMNS:
            setattr(play, col, _int_or_none(row_dict.get(col)))
        for col in _BOOL_COLUMNS:
            setattr(play, col, _bool_or_none(row_dict.get(col)))
        upserted += 1

    session.commit()
    return upserted


def sync(session: Session) -> int:
    raise NotImplementedError(
        "Paid API/CSV path not built -- use sync_free_charting() for the free nflverse path."
    )


if __name__ == "__main__":
    import argparse
    import datetime as dt

    from db.session import SessionLocal

    parser = argparse.ArgumentParser()
    parser.add_argument("--seasons", type=int, nargs="+", default=[dt.date.today().year - 1])
    args = parser.parse_args()

    with SessionLocal() as session:
        n = sync_free_charting(session, args.seasons)
        print(f"Synced {n} play_charting rows for seasons {args.seasons}")
