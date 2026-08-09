"""The Athletic (Set B, insider/camp-intel). ~$8.99/mo, no public API.

Two content types worth ingesting differently:
  1. Team beat-writer articles (camp reports, depth-chart notes) -- prose,
     needs LLM extraction to pull out player mentions + usage/role signals.
  2. Fantasy desk rankings/waiver columns -- more structured, closer to a
     regular Ranking row.

To complete: authenticate with ATHLETIC_EMAIL/ATHLETIC_PASSWORD (.env.example),
scrape each of the 32 team beat-writer RSS/section pages plus the fantasy
section, run headlines+body through an LLM extraction prompt (see
docs/research/player-quality-sources.md, "Ingestion architecture implications")
to produce NewsItem rows with player_id resolved.
"""

from sqlalchemy.orm import Session


def sync(session: Session) -> int:
    raise NotImplementedError(
        "The Athletic requires an authenticated session (ATHLETIC_EMAIL/ATHLETIC_PASSWORD) "
        "and an LLM-extraction step for prose content. Sign up, then flesh this out."
    )
