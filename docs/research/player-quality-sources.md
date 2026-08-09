# Player Quality Sources — Final Sourcing Plan

This is the finalized source list for the app's "player quality" signal, after two research passes. It supersedes the original draft (see git history for that version). Structure:

1. **Foundation data layer** — free, structured, programmatic. Build our own metrics on top of this.
2. **Set A — Conventional wisdom** — consensus/mainstream rankings, for a baseline/floor.
3. **Set B — Insider, charting & camp-intel sources** — proprietary access (route charting, beat/camp sourcing, professional film grading, ex-scout perspective). This is the differentiated signal.
4. **News-feed layer** — structured real-time player news, standing in for direct X/Twitter monitoring (see "Why not X" below).

Handles/URLs current as of Aug 2026 research; verify before wiring up any integration since people move outlets and sites redesign.

## 1. Foundation data layer

| Source | Access | Cost |
|---|---|---|
| **nflverse** (nflfastR / nflreadr / nflreadpy) | Open-source R/Python packages; play-by-play back to 1999, EPA/CPOE/air yards/participation, updated nightly in-season. No signup. | Free |

## 2. Set A — Conventional Wisdom (consensus / mainstream)

| # | Source | Why it's here | Access |
|---|--------|----------------|------|
| 1 | **FantasyPros Expert Consensus Rankings (ECR)** | Aggregates 100+ expert rankings into one number per player; industry baseline. | Real API, $8.99/mo (HOF tier) |
| 2 | **ESPN Fantasy Football** (Mike Clay, Field Yates, Matt Bowen, Tristan H. Cockcroft) | Huge reach, in-house analytics (Mike Clay) blended with scouting voices. | Scraper/RSS, free |
| 3 | **CBS Sports Fantasy Football Today** | Long-running consensus-adjacent rankings; daily podcast. | Scraper/RSS, free |
| 4 | **Yahoo Fantasy Football** | Largest platform user base — rankings here move market ADP for millions. | Scraper/RSS, free |
| 5 | **Rotowire/Rotoworld/RotoBaller** | Classic "wire" service — fast news-to-ranking translation. (Also doubles as our news-feed layer, see §4.) | RSS/XML/JSON feeds, free |
| 6 | **The Athletic NFL/Fantasy** | Beat-writer-informed takes folded into fantasy analysis. (Also listed in Set B for its beat-writer/camp-intel value.) | Scraper, ~$8.99/mo (promos common) |
| 7 | **NFL.com Fantasy** | League-official channel; tracks mainstream consensus closely. | Scraper/RSS, free |
| 8 | **The Fantasy Footballers (podcast)** | Most-listened-to fantasy podcast; shapes mainstream sentiment. | Podcast RSS → transcription, free |
| 9 | **Sleeper App consensus/ADP** | Real drafted-market ADP across a huge user base — live behavioral read on consensus. | Scraper, free |
| 10 | **PFF Fantasy** | Data-informed but now mainstream/ubiquitous — the "average sharp" baseline. (Also listed in Set B for its charting/grading depth.) | Web only, $79.99–119.99/yr |

## 3. Set B — Insider, Charting & Camp-Intel Sources

Refined criteria: sources whose edge comes from *proprietary access or labor* — route charting, camp/beat sourcing, professional film grading, ex-front-office perspective — not just stat modeling.

| # | Source | What makes it "insider" | Access / Cost |
|---|---|---|---|
| 1 | **PFF (PFF+)** | Charting team grades every player on every play; many analysts are ex-scouting-dept hires; NFL teams license this data. | Web only, $79.99–119.99/yr (no public API; enterprise API is a separate B2B deal) |
| 2 | **The Athletic** | Dedicated beat writer per NFL team living at camp; fantasy desk translates beat intel into rankings/waiver calls. | Scraper, ~$8.99/mo |
| 3 | **Reception Perception (Matt Harmon)** | Manual route-charting (man/zone win rates) on every target for top WRs. | Data tables, scraper-friendly, $19.99/yr |
| 4 | **FTN Data** | Professional charting staff logs routes, coverage shells, pressure, personnel on every play. | CSV export $59.99–69.99/yr; full API $599/yr |
| 5 | **Matt Waldman's Rookie Scouting Portfolio (RSP)** | Independent film scout; 1,000+ pages of play-by-play scouting notes per class, cited by NFL scouts. | PDF publication, ~$20–25/yr, manual/LLM-ingest |
| 6 | **ESPN NFL Nation + fantasy desk** (Jeremy Fowler, Dan Graziano, Ben Solak tour every camp) | Direct camp access reported by staff physically on-site. | Scraper/RSS, free (some behind ESPN+) |
| 7 | **The 33rd Team** | Written by former GMs/execs/scouts (Bill Polian, Mike Tannenbaum, Rick Spielman) — true front-office perspective. | Scraper/RSS, mostly free |
| 8 | **The Draft Network / Dynasty Nerds Film Room** | Ex-scout-run outlets doing traditional scouting-dept-style evaluation for dynasty rookie rankings. | Scraper, free–low cost |
| 9 | **Locked On [Team] podcast network** | Daily local-beat podcast for all 32 teams — distributed team-insider network. | Podcast RSS → Whisper transcription + LLM summarization, free |
| 10 | **NFL Network Insiders** (Ian Rapoport, Tom Pelissero, Mike Garafolo) | Fastest-breaking roster/depth-chart/role news. | Captured via news-feed layer (§4), not direct X — see below |

**Starter budget for the paid tier of this list**: PFF+ ($80–120) + The Athletic (~$100) + Reception Perception ($20) + FTN CSV tier ($60) + RSP ($20) ≈ **$280–320/yr**. Items 6–9 are free (scraper/LLM effort only).

## 4. News-feed layer (replaces direct X/Twitter ingestion)

**Why not X:** two hard blockers, not just preference.
- **Technical**: this dev environment's network egress proxy blocks `x.com` outright — confirmed by a direct fetch attempt (`EGRESS_BLOCKED`). No scraper or fetch built here can reach it.
- **Economic**: as of Feb 2026, X retired the flat $200/mo API tier for new developers. New developers are pay-per-use only — $0.005/read, $0.015–0.20/post, **no free tier** — an open-ended recurring cost for what amounts to secondary coverage.

**Substitute**: Rotowire / Rotoworld (NBC Sports) / RotoBaller already run real-time, structured player-news feeds (RSS/XML/JSON, free) whose entire function is capturing what insiders like Rapoport/Pelissero/Schefter break — usually within minutes — and turning it into a clean record (player, team, headline, source, timestamp). This gets the same signal as monitoring those accounts directly, without touching X. The route-charting/analyst crowd (Harmon, Barrett, Baldwin, Harstad) publish their real findings as full articles on outlets already in Set B/A — X there is just a teaser channel, so nothing meaningful is lost by skipping it.

| Source | Access | Cost |
|---|---|---|
| RotoWire player news | RSS/XML/JSON feed | Free |
| Rotoworld (NBC Sports) player news | Scraper/RSS | Free |
| RotoBaller player news | RSS/JSON feed | Free |

## Ingestion architecture implications

- **Structured/programmatic** (real APIs or clean exports): nflverse, FantasyPros, FTN (CSV or API tier), Rotowire/Rotoworld/RotoBaller news feeds.
- **Scraper required** (logged-in or plain HTML, no API): ESPN, CBS, Yahoo, NFL.com, The Athletic, PFF, Reception Perception, The 33rd Team, Draft Network/Dynasty Nerds, Sleeper.
- **LLM extraction required** (prose/audio, not data): RSP (PDF), Locked On podcasts (audio → Whisper transcript → LLM), The Athletic/ESPN camp-report articles (prose → LLM-extracted depth-chart/usage signals), The 33rd Team articles.
- **Excluded**: direct X/Twitter monitoring (network-blocked here + bad unit economics; covered indirectly via the news-feed layer).

## Open decisions for next step

- Tech stack for the app (backend/DB/frontend, scheduling for daily jobs).
- Whether "player quality" is our own composite model vs. an aggregation/weighting of these sources' outputs.
- Confirm the paid-source shopping list (§3 budget) so credentials can be requested once signed up.
