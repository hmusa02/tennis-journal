import re
from datetime import date, datetime
from typing import Literal

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

SURFACES = ("hard", "clay", "grass", "carpet")

NAME_TRIMMED = "btrim(name) = name AND name <> ''"


def match_status(score: str | None) -> str:
    """The status rule: a match is played once it has a score."""
    return "played" if score else "planned"


def match_result(score: str | None) -> Literal["won", "lost"] | None:
    """Who won more sets; the player's own games come first. None if planned or undecided."""
    sets = re.findall(r"([0-9]+)-([0-9]+)", score or "")
    won = sum(int(own) > int(other) for own, other in sets)
    lost = sum(int(own) < int(other) for own, other in sets)
    if won == lost:
        return None
    return "won" if won > lost else "lost"


def created_at_column() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


def owner_column() -> Mapped[int]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"))


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(btrim(email)) AND email <> ''", name="email_normalized"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = created_at_column()
    # How many questions the user asked on ask_date, for the daily limit.
    ask_date: Mapped[date | None] = mapped_column(Date)
    ask_count: Mapped[int] = mapped_column(server_default=text("0"))


class Opponent(Base):
    __tablename__ = "opponents"
    __table_args__ = (
        UniqueConstraint("id", "user_id"),
        Index("uq_opponents_user_id_lower_name", "user_id", text("lower(name)"), unique=True),
        CheckConstraint(NAME_TRIMMED, name="name_trimmed"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = owner_column()
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = created_at_column()


class Court(Base):
    __tablename__ = "courts"
    __table_args__ = (
        UniqueConstraint("id", "user_id"),
        Index("uq_courts_user_id_lower_name", "user_id", text("lower(name)"), unique=True),
        CheckConstraint(NAME_TRIMMED, name="name_trimmed"),
        CheckConstraint(
            "surface IN (" + ", ".join(f"'{surface}'" for surface in SURFACES) + ")",
            name="surface",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = owner_column()
    name: Mapped[str] = mapped_column(String(100))
    surface: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = created_at_column()


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (
        UniqueConstraint("user_id", "name"),
        CheckConstraint("name = lower(btrim(name)) AND name <> ''", name="name_normalized"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = owner_column()
    name: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = created_at_column()


match_tags = Table(
    "match_tags",
    Base.metadata,
    Column("match_id", ForeignKey("matches.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True),
)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        # Composite keys: a match can only use its own user's opponent and court.
        ForeignKeyConstraint(
            ["opponent_id", "user_id"], ["opponents.id", "opponents.user_id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["court_id", "user_id"], ["courts.id", "courts.user_id"], ondelete="RESTRICT"
        ),
        CheckConstraint("score IS NULL OR score <> ''", name="score_not_empty"),
        CheckConstraint(
            "(score IS NULL AND status = 'planned') OR (score IS NOT NULL AND status = 'played')",
            name="status_follows_score",
        ),
        Index("ix_matches_user_id_match_date", "user_id", "match_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = owner_column()
    opponent_id: Mapped[int] = mapped_column(index=True)
    court_id: Mapped[int] = mapped_column(index=True)
    match_date: Mapped[date] = mapped_column(Date)
    score: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = created_at_column()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Only opponent_id / court_id are synced from these; user_id is set explicitly.
    opponent: Mapped[Opponent] = relationship(
        primaryjoin="Match.opponent_id == Opponent.id", foreign_keys="Match.opponent_id"
    )
    court: Mapped[Court] = relationship(
        primaryjoin="Match.court_id == Court.id", foreign_keys="Match.court_id"
    )
    tags: Mapped[list[Tag]] = relationship(secondary=match_tags, order_by=Tag.name)
