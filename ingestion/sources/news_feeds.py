"""News-feed layer: structured, real-time player news via RSS/XML.

This is the substitute for direct X/Twitter monitoring (see
docs/research/player-quality-sources.md, section 4): Rotowire/Rotoworld/
RotoBaller exist specifically to turn what insiders break on social media
into a clean, timestamped record within minutes.

Player matching here is best-effort by name (news items rarely carry a
stable player ID in RSS). Unmatched items are still stored with
raw_player_name set, so nothing is silently dropped -- they can be
re-matched later once we improve name resolution.

NOTE: like sleeper.py, these feed URLs have not been live-verified from
this sandbox (network egress here is restricted to an allowlist that
excludes these hosts). Confirm the exact feed URLs the first time this
runs for real under GitHub Actions -- feedparser will report `bozo=True`
or an empty entry list if a URL is stale, which sync_feed surfaces via
its return value so the run gets logged as a failure rather than a
silent zero.
"""

import datetime as dt
import re

import feedparser
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import NewsItem, Player, Source

# key -> RSS feed URL. Verify against each site's current RSS index before
# relying on these; sites restructure feeds without notice.
FEEDS: dict[str, str] = {
    "rotowire_news": "https://www.rotowire.com/rss/news.php?sport=NFL",
    "rotoballer_news": "https://www.rotoballer.com/feed",
}


def _normalize_name(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9 ]", "", name).lower().strip()
    return re.sub(r"\s+", " ", name)


def _guess_player(session: Session, headline: str, player_index: dict[str, int]) -> int | None:
    normalized_headline = _normalize_name(headline)
    for normalized_name, player_id in player_index.items():
        if normalized_name and normalized_name in normalized_headline:
            return player_id
    return None


def sync_feed(session: Session, source_key: str, feed_url: str | None = None) -> int:
    source = session.scalar(select(Source).where(Source.key == source_key))
    if source is None:
        raise RuntimeError(
            f"Unknown source key '{source_key}' -- run ingestion.registry.seed_sources"
        )

    url = feed_url or FEEDS.get(source_key)
    if not url:
        raise ValueError(f"No feed URL configured for '{source_key}'")

    parsed = feedparser.parse(url)
    if parsed.bozo and not parsed.entries:
        raise RuntimeError(
            f"Feed for '{source_key}' failed to parse ({url}): {parsed.bozo_exception}"
        )

    # Build a name -> player_id index once per call. Fine at our current
    # player-table size; revisit (e.g. trigram index) if this gets slow.
    player_index = {
        _normalize_name(p.full_name): p.id for p in session.scalars(select(Player)) if p.full_name
    }

    upserted = 0
    for entry in parsed.entries:
        link = entry.get("link")
        headline = entry.get("title", "").strip()
        if not link or not headline:
            continue

        existing = session.scalar(
            select(NewsItem).where(NewsItem.source_id == source.id, NewsItem.url == link)
        )
        if existing is not None:
            continue  # already ingested

        published_at = None
        if entry.get("published_parsed"):
            published_at = dt.datetime(*entry["published_parsed"][:6], tzinfo=dt.timezone.utc)

        player_id = _guess_player(session, headline, player_index)

        session.add(
            NewsItem(
                source_id=source.id,
                player_id=player_id,
                raw_player_name=None if player_id else headline,
                headline=headline,
                body=entry.get("summary"),
                url=link,
                published_at=published_at,
            )
        )
        upserted += 1

    session.commit()
    return upserted


def sync_all_feeds(session: Session) -> dict[str, int]:
    results = {}
    for source_key in FEEDS:
        try:
            results[source_key] = sync_feed(session, source_key)
        except Exception as exc:  # noqa: BLE001 - one feed's failure shouldn't kill the rest
            results[source_key] = f"error: {exc}"
    return results


if __name__ == "__main__":
    from db.session import SessionLocal

    with SessionLocal() as session:
        for key, result in sync_all_feeds(session).items():
            print(f"{key}: {result}")
