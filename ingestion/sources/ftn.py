"""FTN Data -- Set B, professional play-by-play charting (routes, coverage,
pressure, personnel). CSV export at $59.99-69.99/yr; a real API at $599/yr.

CONFIRMED (verified live from this sandbox, since it's GitHub-hosted):
`nfl_data_py.import_ftn_data(seasons)` already pulls real FTN charting data
for FREE via nflverse -- play-level fields like is_play_action, is_screen_pass,
is_rpo, is_motion, n_pass_rushers, n_blitzers, is_contested_ball, is_drop,
is_interception_worthy, read_thrown, etc. (48k+ rows for 2024 alone). This is
play/team-context charting, not per-player route charting (no player_id
column), so it's a different, complementary layer to what a paid FTN
subscription would add -- but it's a meaningful chunk of the charting value
for $0. Worth reassessing the $599/yr API tier against this before paying.

Not yet built: a `play_charting` table + ingestion job to load this (it's a
different grain -- per-play, not per-player-week -- from player_stats_weekly).
Good next-session addition; see docs/research/player-quality-sources.md.

If the paid tier is still wanted for per-player route data specifically: API
tier becomes an httpx client keyed on FTN_API_KEY (.env.example); CSV tier
becomes a scheduled download-and-parse of exported CSVs (needs an
authenticated session, not just an API key).
"""

from sqlalchemy.orm import Session


def sync(session: Session) -> int:
    raise NotImplementedError(
        "The free path (nfl_data_py.import_ftn_data) needs a new play_charting table "
        "before it can be ingested -- not yet built. The paid path requires FTN_API_KEY "
        "(API tier) or an authenticated CSV export workflow (cheaper tier)."
    )
