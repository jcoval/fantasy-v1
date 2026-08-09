"""Reception Perception (Matt Harmon) -- Set B, route-charting. $19.99/yr.

Publishes sortable data tables of route-charting results (man/zone win rate,
target share by route type) for subscribers. This is the most structured of
the paid insider sources -- likely a real HTML table or embedded JSON we can
parse directly, rather than needing LLM extraction.

To complete: authenticate with RECEPTION_PERCEPTION_EMAIL/PASSWORD
(.env.example), inspect the data-table page's network requests (it likely
loads from an internal JSON endpoint) once logged in, and parse into a new
`player_charting_metrics` table (not yet in db/models.py -- add it, since
route-charting metrics don't fit the weekly-stats or rankings shape cleanly).
"""

from sqlalchemy.orm import Session


def sync(session: Session) -> int:
    raise NotImplementedError(
        "Reception Perception requires an authenticated session "
        "(RECEPTION_PERCEPTION_EMAIL/PASSWORD) and a new DB table for charting metrics. "
        "Sign up, then flesh this out."
    )
