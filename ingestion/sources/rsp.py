"""Matt Waldman's Rookie Scouting Portfolio (RSP) -- Set B, film scouting. ~$20-25/yr.

Distributed as a PDF publication (login-gated download at mattwaldman.com), not
a scrapeable web page or API. This is a manual-drop + LLM-extraction workflow,
not a scheduled scraper:
  1. Download the current-year PDF manually after subscribing.
  2. Drop it in data/rsp/<year>.pdf (gitignored -- do not commit the PDF itself,
     it's paid content).
  3. Run an extraction pass (pdf text extraction + LLM prompt) to pull
     per-player scouting notes/grades into NewsItem rows (source_key="rsp"),
     since RSP's content is narrative, not a numeric ranking.

Nothing to schedule daily here -- RSP publishes a handful of times a year
(pre-draft, post-draft), so this job only needs to run when a new edition
drops.
"""

from pathlib import Path

from sqlalchemy.orm import Session


def sync(session: Session, pdf_path: Path) -> int:
    raise NotImplementedError(
        "Requires a manually-downloaded RSP PDF (see module docstring) and a "
        "PDF-text-extraction + LLM-extraction pass. Not built yet."
    )
