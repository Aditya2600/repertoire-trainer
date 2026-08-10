"""SQLAlchemy ORM models.

Hierarchy mirrors a Chessable course export:

    Course (PGN [Event])
      └─ Chapter (PGN [Black] section header)
           └─ Line (PGN [White] line name) -- one mainline you train
                └─ Move -> from/to Position (positions deduped by fen_key)

Training is *session-based* (Chessable MoveTrainer style), not day-based spaced
repetition: a session quizzes a line several times and drills missed moves until
mastered. Persisted in training_sessions / session_move_states / session_mistakes
/ training_logs.

Datetimes are stored as naive UTC (identical behaviour on SQLite + PostgreSQL).
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    """Current time as a naive UTC datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow
    )

    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="Chapter.order_no",
    )


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    order_no: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow
    )

    course: Mapped["Course"] = relationship(back_populates="chapters")
    lines: Mapped[list["Line"]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        order_by="Line.order_no",
    )


class Line(Base):
    """A single trainable mainline (a PGN [White] line within a chapter)."""

    __tablename__ = "lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    order_no: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow
    )

    chapter: Mapped["Chapter"] = relationship(back_populates="lines")
    moves: Mapped[list["Move"]] = relationship(
        back_populates="line",
        cascade="all, delete-orphan",
        order_by="Move.ply_index",
    )
    sessions: Mapped[list["TrainingSession"]] = relationship(
        back_populates="line", cascade="all, delete-orphan"
    )


class Position(Base):
    """A board position, de-duplicated across the database by ``fen_key``.

    Positions are shared nodes: never cascade-deleted with a course/line.
    """

    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(primary_key=True)
    fen: Mapped[str] = mapped_column(String(120), nullable=False)
    fen_key: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    side_to_move: Mapped[str] = mapped_column(String(1), nullable=False)  # 'w' | 'b'
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Move(Base):
    __tablename__ = "moves"

    id: Mapped[int] = mapped_column(primary_key=True)
    line_id: Mapped[int] = mapped_column(
        ForeignKey("lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_position_id: Mapped[int] = mapped_column(
        ForeignKey("positions.id"), nullable=False
    )
    to_position_id: Mapped[int] = mapped_column(
        ForeignKey("positions.id"), nullable=False
    )
    san: Mapped[str] = mapped_column(String(16), nullable=False)
    uci: Mapped[str] = mapped_column(String(8), nullable=False)
    move_number: Mapped[int] = mapped_column(Integer, nullable=False)
    ply_index: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_mainline: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    line: Mapped["Line"] = relationship(back_populates="moves")
    from_position: Mapped["Position"] = relationship(foreign_keys=[from_position_id])
    to_position: Mapped["Position"] = relationship(foreign_keys=[to_position_id])


class TrainingSession(Base):
    """A single training run over one line for one side."""

    __tablename__ = "training_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    line_id: Mapped[int] = mapped_column(
        ForeignKey("lines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    side: Mapped[str] = mapped_column(String(5), nullable=False)  # 'WHITE' | 'BLACK'
    mode: Mapped[str] = mapped_column(String(8), nullable=False)  # 'LEARN' | 'TRAIN'
    target_rounds: Mapped[int] = mapped_column(Integer, default=3)
    rounds_completed: Mapped[int] = mapped_column(Integer, default=0)
    line_length: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(12), default="ACTIVE")  # ACTIVE|COMPLETED
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    line: Mapped["Line"] = relationship(back_populates="sessions")
    move_states: Mapped[list["SessionMoveState"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    mistakes: Mapped[list["SessionMistake"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    logs: Mapped[list["TrainingLog"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class SessionMoveState(Base):
    """The persisted quiz line: one row per move the trained side must play."""

    __tablename__ = "session_move_states"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("training_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    move_id: Mapped[int] = mapped_column(
        ForeignKey("moves.id", ondelete="CASCADE"), nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    from_fen: Mapped[str] = mapped_column(String(120), nullable=False)
    to_fen: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_uci: Mapped[str] = mapped_column(String(8), nullable=False)
    expected_san: Mapped[str] = mapped_column(String(16), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    times_seen: Mapped[int] = mapped_column(Integer, default=0)
    times_correct: Mapped[int] = mapped_column(Integer, default=0)
    times_wrong: Mapped[int] = mapped_column(Integer, default=0)

    session: Mapped["TrainingSession"] = relationship(back_populates="move_states")


class SessionMistake(Base):
    """A move missed during a session; must be answered correctly N times."""

    __tablename__ = "session_mistakes"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("training_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    move_id: Mapped[int] = mapped_column(
        ForeignKey("moves.id", ondelete="CASCADE"), nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    required: Mapped[int] = mapped_column(Integer, default=3)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    mastered: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    session: Mapped["TrainingSession"] = relationship(back_populates="mistakes")


class TrainingLog(Base):
    """Append-only record of every answered attempt (for stats)."""

    __tablename__ = "training_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("training_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    move_id: Mapped[int] = mapped_column(
        ForeignKey("moves.id", ondelete="CASCADE"), nullable=False
    )
    answer_uci: Mapped[str] = mapped_column(String(8), nullable=False)
    correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    used_undo: Mapped[bool] = mapped_column(Boolean, default=False)
    time_taken_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    session: Mapped["TrainingSession"] = relationship(back_populates="logs")
