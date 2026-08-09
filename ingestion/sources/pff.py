"""PFF+ (Set B, insider/charting). $79.99-119.99/yr, no public API for individual
subscribers (enterprise API is a separate B2B deal via b2b.pff.com).

To complete: PFF has no documented scraper-friendly structure we could verify
without a live subscription. Once PFF_EMAIL/PFF_PASSWORD (.env.example) are
set, the workflow is: authenticate via an httpx session (or Playwright if PFF
requires JS-rendered login), pull the fantasy grades/rankings pages, parse the
player tables. Match players via PlayerExternalId(source_key="pff").
"""

from sqlalchemy.orm import Session


def sync(session: Session) -> int:
    raise NotImplementedError(
        "PFF+ requires an authenticated session (PFF_EMAIL/PFF_PASSWORD) and a scraper "
        "built against the live site structure. Sign up, then flesh this out."
    )
