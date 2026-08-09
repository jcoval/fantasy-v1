import datetime as dt

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import NewsItem, Player, PlayerStatWeekly, Ranking, Source
from db.session import SessionLocal

app = FastAPI(title="Fantasy Player Quality")
templates = Jinja2Templates(directory="app/templates")


def get_db() -> Session:
    return SessionLocal()


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    position: str | None = Query(default=None),
    q: str | None = Query(default=None),
):
    with get_db() as session:
        latest_season = session.scalar(select(func.max(PlayerStatWeekly.season))) or dt.date.today().year

        # Aggregate season points in SQL and sort/limit *before* fetching rows,
        # rather than paging players alphabetically and sorting the page in
        # Python (which would silently show an alphabetical slice, not the
        # actual top scorers).
        season_points = (
            select(
                PlayerStatWeekly.player_id.label("player_id"),
                func.sum(PlayerStatWeekly.fantasy_points_ppr).label("season_points_ppr"),
            )
            .where(PlayerStatWeekly.season == latest_season)
            .group_by(PlayerStatWeekly.player_id)
            .subquery()
        )

        stmt = (
            select(Player, season_points.c.season_points_ppr)
            .outerjoin(season_points, season_points.c.player_id == Player.id)
        )
        if position:
            stmt = stmt.where(Player.position == position.upper())
        if q:
            stmt = stmt.where(Player.full_name.ilike(f"%{q}%"))
        stmt = stmt.order_by(season_points.c.season_points_ppr.desc().nulls_last(), Player.full_name)
        page = session.execute(stmt.limit(100)).all()

        positions = [
            p for (p,) in session.execute(
                select(Player.position).distinct().where(Player.position.is_not(None)).order_by(Player.position)
            )
        ]

        player_ids = [player.id for player, _ in page]
        fp_ranks: dict[int, int] = {}
        if player_ids:
            fp_rank_rows = session.execute(
                select(Ranking.player_id, Ranking.rank)
                .join(Source, Source.id == Ranking.source_id)
                .where(
                    Ranking.player_id.in_(player_ids),
                    Source.key == "fantasypros",
                    Ranking.week.is_(None),
                )
                .order_by(Ranking.player_id, Ranking.fetched_at.desc())
                .distinct(Ranking.player_id)
            )
            fp_ranks = dict(fp_rank_rows.all())

        rows = [
            {"player": player, "season_points_ppr": season_pts, "fp_rank": fp_ranks.get(player.id)}
            for player, season_pts in page
        ]

        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "rows": rows,
                "positions": positions,
                "selected_position": position or "",
                "q": q or "",
                "latest_season": latest_season,
            },
        )


@app.get("/players/{player_id}", response_class=HTMLResponse)
def player_detail(request: Request, player_id: int):
    with get_db() as session:
        player = session.get(Player, player_id)
        if player is None:
            return HTMLResponse("Player not found", status_code=404)

        weekly_stats = session.scalars(
            select(PlayerStatWeekly)
            .where(PlayerStatWeekly.player_id == player_id)
            .order_by(PlayerStatWeekly.season.desc(), PlayerStatWeekly.week.desc())
            .limit(20)
        ).all()

        rankings = session.execute(
            select(Ranking, Source)
            .join(Source, Source.id == Ranking.source_id)
            .where(Ranking.player_id == player_id)
            .order_by(Ranking.fetched_at.desc())
            .limit(20)
        ).all()

        news = session.execute(
            select(NewsItem, Source)
            .join(Source, Source.id == NewsItem.source_id)
            .where(NewsItem.player_id == player_id)
            .order_by(NewsItem.published_at.desc().nulls_last())
            .limit(20)
        ).all()

        return templates.TemplateResponse(
            request,
            "player_detail.html",
            {
                "player": player,
                "weekly_stats": weekly_stats,
                "rankings": rankings,
                "news": news,
            },
        )


@app.get("/news", response_class=HTMLResponse)
def news_feed(request: Request):
    with get_db() as session:
        news = session.execute(
            select(NewsItem, Source, Player)
            .join(Source, Source.id == NewsItem.source_id)
            .outerjoin(Player, Player.id == NewsItem.player_id)
            .order_by(NewsItem.published_at.desc().nulls_last())
            .limit(100)
        ).all()
        return templates.TemplateResponse(request, "news.html", {"news": news})


@app.get("/health")
def health():
    return {"status": "ok"}
