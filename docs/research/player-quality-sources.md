# Player Quality Sources

Research pass #1 for the fantasy football app: two sets of 10 sources we can pull from (via API, scraping, RSS, or manual review) to build a player-quality signal. Set A is broad, well-established "conventional wisdom" — high consensus, high visibility, good for a baseline/floor. Set B is sharper, more analytically driven, or closer to real-time edge — good for finding value the crowd hasn't priced in yet.

Handles/URLs below are current as of Aug 2026 research; verify before wiring up any scraper since people move outlets and sites redesign.

## Set A — Conventional Wisdom (consensus / mainstream)

| # | Source | Why it's here | Link |
|---|--------|----------------|------|
| 1 | **FantasyPros Expert Consensus Rankings (ECR)** | Aggregates 100+ individual expert rankings into one number per player; the de facto industry baseline everyone compares against. | https://www.fantasypros.com/nfl/rankings/consensus-cheatsheets.php |
| 2 | **ESPN Fantasy Football** (Mike Clay, Field Yates, Matt Bowen, Tristan H. Cockcroft) | Huge reach, in-house Total QBR/analytics team (Mike Clay) blended with traditional scouting voices. | https://www.espn.com/fantasy/football/ |
| 3 | **CBS Sports Fantasy Football Today** (Dave Richard, Jamey Eisenberg, Heath Cummings) | Long-running, well-regarded consensus-adjacent rankings; daily podcast keeps takes current. | https://www.cbssports.com/fantasy/football/ |
| 4 | **Yahoo Fantasy Football** (Liz Loza, Dalton Del Don) | Largest platform user base — rankings here effectively move market ADP for millions of casual-to-serious drafters. | https://football.fantasysports.yahoo.com/ |
| 5 | **NBC Sports / Rotoworld (RotoBaller/Rotowire family)** | Classic "wire" service — fast-turnaround news-to-ranking translation, good proxy for mainstream reaction speed. | https://www.rotowire.com/football/ |
| 6 | **The Athletic NFL/Fantasy** | Beat-writer-informed takes (practice reports, coach-speak) folded into fantasy analysis; more qualitative/scouting-driven. | https://www.nytimes.com/athletic/ |
| 7 | **NFL.com Fantasy (Michael Fabiano and staff)** | League-official channel; rankings tend to track mainstream consensus closely, useful as a "crowd" check. | https://www.nfl.com/fantasy/ |
| 8 | **The Fantasy Footballers (podcast)** | Most-listened-to fantasy podcast; reflects and shapes mainstream/casual-market sentiment. | https://www.thefantasyfootballers.com/ |
| 9 | **Sleeper App consensus/ADP** | Not "expert" content per se, but real drafted-market ADP across a huge user base — a live behavioral read on conventional wisdom. | https://sleeper.com/ |
| 10 | **Pro Football Focus (PFF) Fantasy** | Grades and rankings are data-informed but now mainstream/ubiquitous (licensed to broadcasts, ESPN, etc.) — the "average sharp" baseline. | https://www.pff.com/fantasy |

## Set B — Unconventional / Sharp / Leading-Edge

| # | Source | Why it's here | Link |
|---|--------|----------------|------|
| 1 | **PlayerProfiler** | Proprietary athletic/college-production metrics (Speed Score, College Dominator, Breakout Age) used to predict breakouts before box scores catch up. | https://www.playerprofiler.com/ |
| 2 | **Reception Perception (Matt Harmon)** | Manual route-charting on every target for top WRs — a signal no box score captures; historically ahead of the market on route-runners. | https://receptionperception.com/ · https://x.com/MattHarmon_BYB |
| 3 | **Establish The Run (Adam Levitan et al.)** | Subscription service built by DFS/betting-market sharps; blends Vegas lines and market pricing into rankings, explicitly contrarian to "expert consensus." | https://establishtherun.com/ |
| 4 | **RotoViz** | Community of statistical modelers (Similarity Scores, Best Ball tools) — historically early on analytics-first player evaluation. | https://www.rotoviz.com/ |
| 5 | **Fantasy Points Data Suite (Scott Barrett)** | Deep efficiency splits — targets vs. coverage type, YPRR, fantasy points per opportunity — built for people who want the "why" behind a ranking. | https://www.fantasypoints.com/nfl/tools |
| 6 | **nflverse / nflfastR (Ben Baldwin, Sebastian Carl)** | Open-source play-by-play data + EPA/CPOE/success-rate metrics; the raw data layer most independent analysts (including several above) build on top of. | https://www.nflfastr.com/ · https://x.com/benbbaldwin |
| 7 | **4for4 (Adam Harstad)** | Long-form, first-principles dynasty/redraft analysis that regularly pushes back on consensus (e.g. rookie WR breakout-rate research). | https://www.4for4.com/ · https://x.com/AdamHarstad |
| 8 | **r/DynastyFF & r/fantasyfootball (Reddit)** | Crowd-sourced but skews toward highly engaged, stats-literate dynasty players — useful as an early-signal/sentiment source distinct from paid-media consensus. | https://reddit.com/r/DynastyFF · https://reddit.com/r/fantasyfootball |
| 9 | **Underdog Network / Best Ball Twitter (Hayden Winks, Peter Overzet)** | Best-ball-specific ADP and roster-construction research; surfaces market inefficiencies redraft-focused consensus sources miss. | https://underdognetwork.com/ · https://x.com/Hayden_Winks |
| 10 | **Sharp Football Analysis (Rich Hribar)** | Weekly "The Worksheet" column mines advanced team/usage data (personnel groupings, route participation) for edges before they're priced into rankings. | https://www.sharpfootballanalysis.com/fantasy/ |

## Notes / open questions for next step

- Several Set B sources are subscription/paywalled (Establish The Run, PFF+, Fantasy Points+) — need to decide whether we manually curate from these or find public proxies (free Twitter/X threads, free-tier rankings).
- `nflverse`/`nflfastR` is the one source here that's actually a *data pipeline*, not commentary — it's the best candidate for programmatic ingestion into our own model rather than scraping opinions.
- Reddit and Twitter/X sources are sentiment/qualitative and would need an LLM summarization step rather than structured scraping.
- Suggest next deciding: (a) tech stack for the app, (b) whether "player quality" score is our own composite model vs. an aggregation of these sources' rankings, (c) how sources get ingested (API, RSS, manual weekly curation).
