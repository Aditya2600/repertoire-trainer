"""Pydantic v2 request/response models.

JSON is camelCase (matching the API) while Python stays snake_case via the
``to_camel`` alias generator. ``populate_by_name`` lets us build models with the
snake_case field names and lets requests use either casing.
"""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


# ---------- Courses ----------
class CourseCreate(CamelModel):
    name: str
    description: Optional[str] = None


class CourseUpdate(CamelModel):
    name: Optional[str] = None
    description: Optional[str] = None


class CourseOut(CamelModel):
    id: int
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    chapter_count: int = 0
    line_count: int = 0


# ---------- Chapters ----------
class ChapterCreate(CamelModel):
    name: str
    order_no: Optional[int] = None


class ChapterUpdate(CamelModel):
    name: Optional[str] = None
    order_no: Optional[int] = None


class ChapterOut(CamelModel):
    id: int
    course_id: int
    name: str
    order_no: int
    created_at: datetime
    updated_at: datetime
    line_count: int = 0


# ---------- Lines ----------
class LineCreate(CamelModel):
    name: str
    order_no: Optional[int] = None


class LineUpdate(CamelModel):
    name: Optional[str] = None
    order_no: Optional[int] = None


class MoveOut(CamelModel):
    id: int
    san: str
    uci: str
    move_number: int
    ply_index: int
    comment: Optional[str] = None
    is_mainline: bool
    side_to_move: str
    from_fen: str
    to_fen: str


class LineOut(CamelModel):
    id: int
    chapter_id: int
    name: str
    order_no: int
    created_at: datetime
    updated_at: datetime
    move_count: int = 0
    completed: bool = False


class LineDetailOut(LineOut):
    start_fen: Optional[str] = None
    moves: list[MoveOut] = []


class ChapterDetailOut(ChapterOut):
    lines: list[LineOut] = []


# ---------- PGN import ----------
class PgnImportRequest(CamelModel):
    pgn: str
    # Optional override for the course name when creating a course from a PGN.
    course_name: Optional[str] = None


class LineImportResponse(CamelModel):
    """Result of importing a single game into a single line."""

    line_id: int
    positions_created: int
    moves_created: int


class CourseImportResponse(CamelModel):
    """Result of importing a multi-game PGN into a course hierarchy."""

    course_id: int
    games_parsed: int
    chapters_created: int
    lines_created: int
    moves_created: int
    positions_created: int


# ---------- Training ----------
Mode = Literal["LEARN", "TRAIN"]
Side = Literal["WHITE", "BLACK"]
PromptKind = Literal["NORMAL", "MISTAKE", "LEARN"]


class SessionCreateRequest(CamelModel):
    line_id: int
    mode: Mode = "TRAIN"
    side: Side = "WHITE"


class SessionStateOut(CamelModel):
    """The full live state of a session — returned by current / move / skip / undo."""

    session_id: int
    line_id: int
    mode: Mode
    side: Side
    prompt_kind: Optional[PromptKind] = None
    fen: Optional[str] = None
    side_to_move: Optional[str] = None
    board_orientation: str = "white"
    revealed: bool = False
    expected_san: Optional[str] = None
    expected_uci: Optional[str] = None
    comment: Optional[str] = None
    last_move_san: Optional[str] = None
    last_move_uci: Optional[str] = None
    move_number: Optional[int] = None
    round: int = 1
    target_rounds: int = 3
    line_index: int = 0
    line_length: int = 0
    mistakes_total: int = 0
    mistakes_remaining: int = 0
    mastered_count: int = 0
    message: Optional[str] = None
    finished: bool = False
    can_undo: bool = False


class MoveSubmitRequest(CamelModel):
    uci: str
    time_taken_ms: Optional[int] = None


class MoveResultOut(SessionStateOut):
    """A move result = feedback about the attempt + the resulting session state."""

    correct: bool = False
    advanced: bool = False
    played_to_fen: Optional[str] = None
    auto_reply_uci: Optional[str] = None
    auto_reply_san: Optional[str] = None
    auto_reply_fen: Optional[str] = None


class HintOut(CamelModel):
    from_square: str
    to_square: str
    san: str


# ---------- Analysis ----------
class AnalyzeRequest(CamelModel):
    fen: str
    depth: Optional[int] = None


class AnalyzeOut(CamelModel):
    fen: str
    depth: int
    bestmove_uci: Optional[str] = None
    bestmove_san: Optional[str] = None
    pv_san: list[str] = []
    pv_uci: list[str] = []
    score_cp: Optional[int] = None
    mate_in: Optional[int] = None
    eval_text: str


# ---------- Stats ----------
class DashboardOut(CamelModel):
    total_courses: int
    total_chapters: int
    total_lines: int
    total_moves: int
    total_attempts: int
    accuracy: float
    last_session_mistakes: int
    last_session_mastered: int
    last_session: Optional["SessionSummaryOut"] = None


class SessionSummaryOut(CamelModel):
    id: int
    line_id: int
    line_name: Optional[str] = None
    side: str
    mode: str
    status: str
    rounds_completed: int
    target_rounds: int
    created_at: datetime


# ---------- Seed ----------
class SeedResponse(CamelModel):
    created: bool
    course_id: int
    chapter_id: int
    line_id: int
    message: str


DashboardOut.model_rebuild()
