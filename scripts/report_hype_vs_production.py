"""Ad-hoc report: NOT the conventional-wisdom-vs-sharps comparison the app is meant to
produce eventually -- that needs FantasyPros (Set A) and at least one Set B insider
source (PFF, Reception Perception, etc.) actually loaded into `rankings`, and neither
is yet. Both are still absent as of this script's creation.

This is a stand-in proxy using only what's currently in the DB: Sleeper trending
add/drop counts (crowd/casual roster-move behavior -- not really "sharp," but a
distinct signal from raw performance) versus each player's most recent season
production from nflverse (fantasy points/game, target share). It surfaces players
where crowd behavior and recent on-field production diverge:

  - Heavily ADDED by the crowd despite weak recent production (possible overreaction
    to a name, an opportunity/depth-chart story, or a small sample)
  - Heavily DROPPED by the crowd despite strong recent production (possible
    overreaction to an injury/news blip, or a real signal the stats haven't caught
    up to yet)

Run via the "Report: hype vs production" GitHub Actions workflow (or locally with
DATABASE_URL set).
"""

from sqlalchemy import func, select

from db.models import Player, PlayerStatWeekly, Ranking, Source
from db.session import SessionLocal


def main(top_n: int = 15) -> None:
    with SessionLocal() as session:
        latest_season = session.scalar(select(func.max(PlayerStatWeekly.season)))
        if latest_season is None:
            print("No weekly stats loaded yet.")
            return

        production = (
            select(
                PlayerStatWeekly.player_id.label("player_id"),
                func.sum(PlayerStatWeekly.fantasy_points_ppr).label("season_points"),
                func.count(PlayerStatWeekly.week).label("games"),
                func.avg(PlayerStatWeekly.target_share).label("avg_target_share"),
            )
            .where(PlayerStatWeekly.season == latest_season)
            .group_by(PlayerStatWeekly.player_id)
            .subquery()
        )

        for direction, label in (
            ("trending_add", "MOST ADDED (crowd) vs. weakest recent production"),
            ("trending_drop", "MOST DROPPED (crowd) vs. strongest recent production"),
        ):
            rows = session.execute(
                select(
                    Player.full_name,
                    Player.position,
                    Player.team,
                    Ranking.rank,
                    Ranking.score.label("trend_count"),
                    production.c.season_points,
                    production.c.games,
                    production.c.avg_target_share,
                )
                .join(Ranking, Ranking.player_id == Player.id)
                .join(Source, Source.id == Ranking.source_id)
                .outerjoin(production, production.c.player_id == Player.id)
                .where(Source.key == "sleeper", Ranking.format == direction)
                .order_by(
                    (production.c.season_points.is_(None)).desc(),
                    (production.c.season_points / func.nullif(production.c.games, 0)).asc()
                    if direction == "trending_add"
                    else (production.c.season_points / func.nullif(production.c.games, 0)).desc(),
                    Ranking.rank.asc(),
                )
                .limit(top_n)
            ).all()

            print(f"\n=== {label} (season {latest_season}) ===")
            print(f"{'Player':<24}{'Pos':<5}{'Team':<5}{'Trend#':<7}{'Adds/Drops':<11}"
                  f"{'Pts':<8}{'Gms':<5}{'Pts/G':<7}{'Tgt%':<6}")
            for r in rows:
                pts_per_g = (r.season_points / r.games) if (r.season_points and r.games) else None
                print(
                    f"{r.full_name:<24}{(r.position or '-'):<5}{(r.team or '-'):<5}"
                    f"{r.rank:<7}{int(r.trend_count or 0):<11}"
                    f"{(f'{r.season_points:.1f}' if r.season_points is not None else '-'):<8}"
                    f"{(r.games or 0):<5}"
                    f"{(f'{pts_per_g:.1f}' if pts_per_g is not None else '-'):<7}"
                    f"{(f'{r.avg_target_share * 100:.1f}' if r.avg_target_share is not None else '-'):<6}"
                )


if __name__ == "__main__":
    main()
