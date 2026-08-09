"""Canonical list of sources, matching docs/research/player-quality-sources.md.

Run `python -m ingestion.registry` (or call `seed_sources`) to upsert this list
into the `sources` table. Ingestion jobs look up their Source row by `key`.
"""

from sqlalchemy.orm import Session

from db.models import Source

SOURCES: list[dict] = [
    # --- Foundation ---
    {"key": "nflverse", "name": "nflverse (nflreadpy)", "category": "foundation", "tier": "free",
     "url": "https://www.nflfastr.com/"},

    # --- Set A: Conventional wisdom ---
    {"key": "fantasypros", "name": "FantasyPros Expert Consensus Rankings", "category": "conventional",
     "tier": "paid", "url": "https://www.fantasypros.com/nfl/rankings/consensus-cheatsheets.php"},
    {"key": "espn", "name": "ESPN Fantasy Football", "category": "conventional", "tier": "free",
     "url": "https://www.espn.com/fantasy/football/"},
    {"key": "cbs", "name": "CBS Sports Fantasy Football Today", "category": "conventional", "tier": "free",
     "url": "https://www.cbssports.com/fantasy/football/"},
    {"key": "yahoo", "name": "Yahoo Fantasy Football", "category": "conventional", "tier": "free",
     "url": "https://football.fantasysports.yahoo.com/"},
    {"key": "nfl_com", "name": "NFL.com Fantasy", "category": "conventional", "tier": "free",
     "url": "https://www.nfl.com/fantasy/"},
    {"key": "sleeper", "name": "Sleeper consensus ADP", "category": "conventional", "tier": "free",
     "url": "https://sleeper.com/"},

    # --- Set B: Insider / charting / camp-intel ---
    {"key": "pff", "name": "PFF+", "category": "insider", "tier": "paid", "url": "https://www.pff.com/"},
    {"key": "athletic", "name": "The Athletic", "category": "insider", "tier": "paid",
     "url": "https://www.nytimes.com/athletic/"},
    {"key": "reception_perception", "name": "Reception Perception (Matt Harmon)", "category": "insider",
     "tier": "paid", "url": "https://receptionperception.com/"},
    {"key": "ftn", "name": "FTN Data", "category": "insider", "tier": "paid", "url": "https://www.ftndata.com/"},
    {"key": "rsp", "name": "Matt Waldman's Rookie Scouting Portfolio", "category": "insider", "tier": "paid",
     "url": "https://mattwaldmanrsp.com/"},
    {"key": "espn_nation", "name": "ESPN NFL Nation camp reports", "category": "insider", "tier": "free",
     "url": "https://www.espn.com/nfl/"},
    {"key": "33rd_team", "name": "The 33rd Team", "category": "insider", "tier": "free",
     "url": "https://www.the33rdteam.com/"},
    {"key": "draft_network", "name": "The Draft Network / Dynasty Nerds Film Room", "category": "insider",
     "tier": "free", "url": "https://www.dynastynerds.com/dynasty-tools/prospect-film-room/"},
    {"key": "locked_on", "name": "Locked On NFL team podcast network", "category": "insider", "tier": "free",
     "url": "https://lockedonpodcasts.com/leagues/nfl/"},

    # --- News-feed layer (replaces direct X/Twitter ingestion) ---
    {"key": "rotowire_news", "name": "RotoWire player news", "category": "news", "tier": "free",
     "url": "https://www.rotowire.com/RSS/index.htm"},
    {"key": "rotoworld_news", "name": "Rotoworld (NBC Sports) player news", "category": "news",
     "tier": "free", "url": "https://www.nbcsports.com/fantasy/football/player-news"},
    {"key": "rotoballer_news", "name": "RotoBaller player news", "category": "news", "tier": "free",
     "url": "https://www.rotoballer.com/free-fantasy-sports-news-widgets-and-apis/335167"},
]


def seed_sources(session: Session) -> int:
    existing = {s.key: s for s in session.query(Source).all()}
    upserted = 0
    for row in SOURCES:
        source = existing.get(row["key"])
        if source is None:
            session.add(Source(**row))
        else:
            source.name = row["name"]
            source.category = row["category"]
            source.tier = row["tier"]
            source.url = row["url"]
        upserted += 1
    session.commit()
    return upserted


if __name__ == "__main__":
    from db.session import SessionLocal

    with SessionLocal() as session:
        count = seed_sources(session)
        print(f"Upserted {count} sources")
