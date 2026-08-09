import os
from pathlib import Path

import pytest
from sqlalchemy import select

from db.models import NewsItem, Player, Source
from ingestion.sources.news_feeds import sync_feed

FIXTURE_URL = (Path(__file__).parent / "fixtures" / "sample_feed.xml").as_uri()


@pytest.fixture()
def session():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    # Schema is created by `alembic upgrade head` against fantasy_test, not here --
    # see README for the one-time test DB setup step.
    engine = create_engine(os.environ["DATABASE_URL"])
    TestSession = sessionmaker(bind=engine)
    session = TestSession()
    yield session
    session.rollback()
    for table in (NewsItem.__table__, Player.__table__, Source.__table__):
        session.execute(table.delete())
    session.commit()
    session.close()


def test_sync_feed_matches_known_player_and_stores_unmatched(session):
    session.add(Source(key="rotowire_news", name="RotoWire", category="news", tier="free"))
    session.add(Player(gsis_id="00-0036900", full_name="Ja'Marr Chase", position="WR", team="CIN"))
    session.commit()

    count = sync_feed(session, "rotowire_news", feed_url=FIXTURE_URL)
    assert count == 2

    items = session.scalars(select(NewsItem).order_by(NewsItem.id)).all()
    assert len(items) == 2

    matched = next(i for i in items if "Chase" in i.headline)
    assert matched.player_id is not None
    assert matched.raw_player_name is None

    unmatched = next(i for i in items if "practice squad" in i.headline)
    assert unmatched.player_id is None
    assert unmatched.raw_player_name == unmatched.headline

    # Re-running the same feed should not create duplicates.
    count_again = sync_feed(session, "rotowire_news", feed_url=FIXTURE_URL)
    assert count_again == 0
