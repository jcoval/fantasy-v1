import datetime as dt

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

# Fixed vocabularies, enforced via CheckConstraint rather than a DB enum type
# so adding a new source/category later is a data change, not a migration.
SOURCE_CATEGORIES = ("foundation", "conventional", "insider", "news")
SOURCE_TIERS = ("free", "paid")


class Source(Base):
    """A data source from docs/research/player-quality-sources.md (e.g. 'nflverse', 'pff')."""

    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint(f"category IN {SOURCE_CATEGORIES!r}", name="ck_source_category"),
        CheckConstraint(f"tier IN {SOURCE_TIERS!r}", name="ck_source_tier"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(32))
    tier: Mapped[str] = mapped_column(String(16))
    url: Mapped[str | None] = mapped_column(String(512))

    rankings: Mapped[list["Ranking"]] = relationship(back_populates="source")
    news_items: Mapped[list["NewsItem"]] = relationship(back_populates="source")


class Player(Base):
    """Canonical player record. External-source IDs are crosswalked via PlayerExternalId."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    gsis_id: Mapped[str | None] = mapped_column(String(16), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), index=True)
    first_name: Mapped[str | None] = mapped_column(String(128))
    last_name: Mapped[str | None] = mapped_column(String(128))
    position: Mapped[str | None] = mapped_column(String(8), index=True)
    team: Mapped[str | None] = mapped_column(String(8), index=True)
    birthdate: Mapped[dt.date | None]
    college: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    external_ids: Mapped[list["PlayerExternalId"]] = relationship(back_populates="player")
    weekly_stats: Mapped[list["PlayerStatWeekly"]] = relationship(back_populates="player")
    rankings: Mapped[list["Ranking"]] = relationship(back_populates="player")
    news_items: Mapped[list["NewsItem"]] = relationship(back_populates="player")


class PlayerExternalId(Base):
    """Maps a canonical player to an ID used by a specific source (Sleeper, FantasyPros, PFF...)."""

    __tablename__ = "player_external_ids"
    __table_args__ = (UniqueConstraint("source_key", "external_id", name="uq_source_external_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    source_key: Mapped[str] = mapped_column(String(64), index=True)
    external_id: Mapped[str] = mapped_column(String(64))

    player: Mapped["Player"] = relationship(back_populates="external_ids")


class PlayerStatWeekly(Base):
    """Weekly stat line, primarily populated from nflverse play-by-play/weekly rollups."""

    __tablename__ = "player_stats_weekly"
    __table_args__ = (UniqueConstraint("player_id", "season", "week", name="uq_player_season_week"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    season: Mapped[int] = mapped_column(Integer, index=True)
    week: Mapped[int] = mapped_column(Integer, index=True)
    team: Mapped[str | None] = mapped_column(String(8))
    opponent: Mapped[str | None] = mapped_column(String(8))

    targets: Mapped[int | None]
    receptions: Mapped[int | None]
    receiving_yards: Mapped[float | None] = mapped_column(Float)
    receiving_tds: Mapped[int | None]
    rush_attempts: Mapped[int | None]
    rushing_yards: Mapped[float | None] = mapped_column(Float)
    rushing_tds: Mapped[int | None]
    pass_attempts: Mapped[int | None]
    passing_yards: Mapped[float | None] = mapped_column(Float)
    passing_tds: Mapped[int | None]
    interceptions: Mapped[int | None]

    air_yards: Mapped[float | None] = mapped_column(Float)
    target_share: Mapped[float | None] = mapped_column(Float)
    air_yards_share: Mapped[float | None] = mapped_column(Float)
    epa: Mapped[float | None] = mapped_column(Float)
    fantasy_points_ppr: Mapped[float | None] = mapped_column(Float)

    ingested_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    player: Mapped["Player"] = relationship(back_populates="weekly_stats")


class Ranking(Base):
    """A single source's ranking/score for a player at a point in time."""

    __tablename__ = "rankings"
    __table_args__ = (
        UniqueConstraint(
            "source_id", "player_id", "season", "week", "format",
            name="uq_ranking_source_player_period_format",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    player_id: Mapped[int | None] = mapped_column(ForeignKey("players.id"), index=True)
    raw_player_name: Mapped[str | None] = mapped_column(String(255))

    season: Mapped[int] = mapped_column(Integer, index=True)
    week: Mapped[int | None] = mapped_column(Integer, index=True)  # null = preseason / rest-of-season
    format: Mapped[str] = mapped_column(String(32))  # e.g. ppr, half_ppr, standard, dynasty
    rank: Mapped[int | None]
    tier: Mapped[int | None]
    score: Mapped[float | None] = mapped_column(Float)

    fetched_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    source: Mapped["Source"] = relationship(back_populates="rankings")
    player: Mapped["Player | None"] = relationship(back_populates="rankings")


class NewsItem(Base):
    """A news/analysis item from the news-feed layer or insider sources (article, transcript excerpt)."""

    __tablename__ = "news_items"
    __table_args__ = (UniqueConstraint("source_id", "url", name="uq_news_source_url"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    player_id: Mapped[int | None] = mapped_column(ForeignKey("players.id"), index=True)
    raw_player_name: Mapped[str | None] = mapped_column(String(255))

    headline: Mapped[str] = mapped_column(String(512))
    body: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(String(1024))
    published_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    ingested_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    source: Mapped["Source"] = relationship(back_populates="news_items")
    player: Mapped["Player | None"] = relationship(back_populates="news_items")


class PlayCharting(Base):
    """Play-level charting from FTN (via nfl_data_py.import_ftn_data()), free through
    nflverse. Game/play-context charting -- play action, motion, blitzers, contested
    catches, etc. -- not per-player, since FTN's free nflverse export doesn't include a
    player_id column. Attributing these to a specific passer/receiver would require
    joining nflverse_play_id/nflverse_game_id against nflverse's play-by-play data
    (not yet ingested here); a good next step once we want player-level charting
    rather than team/game context.
    """

    __tablename__ = "play_charting"
    __table_args__ = (
        UniqueConstraint("nflverse_game_id", "nflverse_play_id", name="uq_charting_game_play"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nflverse_game_id: Mapped[str] = mapped_column(String(32), index=True)
    nflverse_play_id: Mapped[int] = mapped_column(Integer, index=True)
    season: Mapped[int] = mapped_column(Integer, index=True)
    week: Mapped[int] = mapped_column(Integer, index=True)

    starting_hash: Mapped[str | None] = mapped_column(String(4))
    qb_location: Mapped[str | None] = mapped_column(String(4))
    n_offense_backfield: Mapped[int | None]
    n_defense_box: Mapped[int | None]
    is_no_huddle: Mapped[bool | None]
    is_motion: Mapped[bool | None]
    is_play_action: Mapped[bool | None]
    is_screen_pass: Mapped[bool | None]
    is_rpo: Mapped[bool | None]
    is_trick_play: Mapped[bool | None]
    is_qb_out_of_pocket: Mapped[bool | None]
    is_interception_worthy: Mapped[bool | None]
    is_throw_away: Mapped[bool | None]
    read_thrown: Mapped[str | None] = mapped_column(String(8))
    is_catchable_ball: Mapped[bool | None]
    is_contested_ball: Mapped[bool | None]
    is_created_reception: Mapped[bool | None]
    is_drop: Mapped[bool | None]
    is_qb_sneak: Mapped[bool | None]
    n_blitzers: Mapped[int | None]
    n_pass_rushers: Mapped[int | None]
    is_qb_fault_sack: Mapped[bool | None]

    ingested_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestionRun(Base):
    """Observability log for each ingestion job execution."""

    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_key: Mapped[str] = mapped_column(String(64), index=True)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16), default="running")  # running, success, failed
    records_ingested: Mapped[int | None]
    error_message: Mapped[str | None] = mapped_column(Text)
