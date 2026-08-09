"""The Draft Network / Dynasty Nerds Film Room (Set B, free-ish dynasty scouting).

Ex-scout-run outlets doing traditional scouting-dept-style evaluation for
dynasty rookie rankings. No API -- same scrape-then-LLM-extract pattern.

To complete: scrape article indexes / Dynasty Nerds' Prospect Film Room tool,
run through the shared LLM-extraction prompt. Rookie-focused, so this mainly
matters seasonally around the draft rather than as a daily job.
"""

from sqlalchemy.orm import Session


def sync(session: Session) -> int:
    raise NotImplementedError(
        "Requires a scrape target for The Draft Network / Dynasty Nerds plus the shared "
        "LLM-extraction step. Not built yet."
    )
