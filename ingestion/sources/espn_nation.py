"""ESPN NFL Nation camp reports + fantasy desk (Set B, free camp-intel).

Beat writers (Jeremy Fowler, Dan Graziano, Ben Solak) physically tour training
camps and file reports; the fantasy desk (Field Yates, Mike Clay) translates
that into rankings. No API -- this is prose, needs the same
scrape-then-LLM-extract pattern as athletic.py.

To complete: scrape ESPN's NFL Nation section + fantasy football section
(check for an RSS feed first -- ESPN often has one per section, e.g.
https://www.espn.com/espn/rss/nfl/news -- verify the current URL once this
runs somewhere with real network access), run headlines+body through the
same LLM-extraction prompt used for The Athletic to produce NewsItem rows.
"""

from sqlalchemy.orm import Session


def sync(session: Session) -> int:
    raise NotImplementedError(
        "Requires an RSS/scrape target for ESPN NFL Nation + fantasy content, plus the "
        "shared LLM-extraction step. Not built yet."
    )
