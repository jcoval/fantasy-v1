"""Locked On [Team] podcast network (Set B, free distributed camp-intel).

A daily local-beat podcast per NFL team -- audio, not text, so this needs a
different pipeline from every other source:
  1. Pull each team's podcast RSS feed (Locked On publishes one per team,
     see https://lockedonpodcasts.com/leagues/nfl/) to get episode audio URLs.
  2. Transcribe each episode (Whisper or similar).
  3. Run the transcript through the shared LLM-extraction prompt to pull
     player mentions / depth-chart / usage signals into NewsItem rows.

This is the most expensive-to-run source per unit of signal (32 daily
episodes -> 32 transcriptions/day), so it's a good candidate to start with
only a handful of teams (e.g. teams with the most active roster battles) once
this is wired up, rather than all 32 from day one.
"""

from sqlalchemy.orm import Session


def sync(session: Session, team_keys: list[str] | None = None) -> int:
    raise NotImplementedError(
        "Requires per-team RSS feed URLs, an audio transcription step (e.g. Whisper), "
        "and the shared LLM-extraction step. Not built yet."
    )
