"""Session-based training engine (Chessable MoveTrainer style).

A session quizzes the trained side's moves over one line. The opponent's moves
auto-play. Modes:

  LEARN - one pass, the correct move is shown, you play it.
  TRAIN - the line is repeated ``target_rounds`` (3) times. A wrong move is
          revealed (SAN/UCI + comment) and enqueued as a *mistake*; each mistake
          must be answered correctly ``REQUIRED_CORRECT`` (3) times to be
          mastered. Mistakes are injected after every few prompts and drained at
          the end. The session completes when the line is done 3× AND all
          mistakes are mastered.

Live scheduling + undo run in an in-memory ``DRIVERS`` dict; the DB tables
(training_sessions / session_move_states / session_mistakes / training_logs)
persist the line, mistakes, attempts and stats. A backend restart drops active
sessions (the client gets a 404 and starts a new one).
"""
from dataclasses import dataclass, field, replace

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..models import utcnow
from . import chess_service

MISTAKE_EVERY = 3
REQUIRED_CORRECT = 3


# --------------------------- in-memory structures ---------------------------
@dataclass
class SessionStep:
    order_index: int
    move_id: int
    from_fen: str
    to_fen: str
    expected_uci: str
    expected_san: str
    comment: str | None
    move_number: int
    side_of_move: str
    reply_uci: str | None      # opponent move auto-played after this user move
    reply_san: str | None
    reply_fen: str | None
    intro_uci: str | None      # opponent move just before this user move
    intro_san: str | None


@dataclass
class _Prompt:
    kind: str  # 'NORMAL' | 'MISTAKE' | 'LEARN'
    order_index: int
    revealed: bool = False


@dataclass
class _Snapshot:
    round_index: int
    pos: int
    since_mistake: int
    mistakes: dict
    mastered: set
    current: _Prompt | None
    finished: bool
    applied_move_id: int | None
    applied_correct: bool | None
    log_id: int | None


@dataclass
class SessionDriver:
    session_id: int
    line_id: int
    mode: str
    side: str
    target_rounds: int
    steps: list[SessionStep]
    round_index: int = 0
    pos: int = 0
    since_mistake: int = 0
    mistakes: dict = field(default_factory=dict)   # order_index -> correct_count
    mastered: set = field(default_factory=set)
    current: _Prompt | None = None
    finished: bool = False
    snapshots: list = field(default_factory=list)
    pending_used_undo: bool = False

    # ----- setup -----
    def init(self) -> None:
        if not self.steps:
            self.finished = True
            self.current = None
        elif self.mode == "LEARN":
            self.current = _Prompt("LEARN", 0, revealed=True)
        else:
            self.current = _Prompt("NORMAL", 0)

    # ----- queries -----
    def current_step(self) -> SessionStep | None:
        return self.steps[self.current.order_index] if self.current else None

    def display_fen(self) -> str | None:
        if not self.steps:
            return None
        last = self.steps[-1]
        return last.reply_fen or last.to_fen

    def round_display(self) -> int:
        if self.finished:
            return self.target_rounds
        return min(self.round_index + 1, self.target_rounds)

    def mistakes_total(self) -> int:
        return len(self.mistakes) + len(self.mastered)

    def _next_mistake_oi(self) -> int | None:
        if not self.mistakes:
            return None
        return min(self.mistakes.keys(), key=lambda oi: (self.mistakes[oi], oi))

    # ----- scheduling -----
    def _set_next_train(self) -> None:
        while True:
            if self.round_index < self.target_rounds:
                if self.mistakes and self.since_mistake >= MISTAKE_EVERY:
                    self.since_mistake = 0
                    self.current = _Prompt("MISTAKE", self._next_mistake_oi())
                    return
                if self.pos < len(self.steps):
                    self.current = _Prompt("NORMAL", self.pos)
                    return
                # round finished -> next round (or fall through to draining)
                self.round_index += 1
                self.pos = 0
                self.since_mistake = 0
                continue
            if self.mistakes:
                self.current = _Prompt("MISTAKE", self._next_mistake_oi())
                return
            self.current = None
            self.finished = True
            return

    def _learn_next(self) -> None:
        if self.pos >= len(self.steps):
            self.finished = True
            self.current = None
        else:
            self.current = _Prompt("LEARN", self.pos, revealed=True)

    # ----- undo snapshots -----
    def _push_snapshot(self, applied_move_id: int | None, applied_correct: bool | None) -> None:
        self.snapshots.append(
            _Snapshot(
                round_index=self.round_index,
                pos=self.pos,
                since_mistake=self.since_mistake,
                mistakes=dict(self.mistakes),
                mastered=set(self.mastered),
                current=replace(self.current) if self.current else None,
                finished=self.finished,
                applied_move_id=applied_move_id,
                applied_correct=applied_correct,
                log_id=None,
            )
        )

    def attach_log_id(self, log_id: int) -> None:
        if self.snapshots:
            self.snapshots[-1].log_id = log_id

    def undo(self) -> _Snapshot | None:
        if not self.snapshots:
            return None
        snap = self.snapshots.pop()
        self.round_index = snap.round_index
        self.pos = snap.pos
        self.since_mistake = snap.since_mistake
        self.mistakes = dict(snap.mistakes)
        self.mastered = set(snap.mastered)
        self.current = replace(snap.current) if snap.current else None
        self.finished = snap.finished
        self.pending_used_undo = True
        return snap

    def consume_used_undo(self) -> bool:
        value = self.pending_used_undo
        self.pending_used_undo = False
        return value

    # ----- transitions -----
    def apply_move(self, normalized_uci: str) -> dict:
        prompt = self.current
        step = self.steps[prompt.order_index]
        correct = normalized_uci == step.expected_uci
        self._push_snapshot(applied_move_id=step.move_id, applied_correct=correct)
        kind = prompt.kind

        if self.mode == "LEARN":
            if correct:
                self.pos = prompt.order_index + 1
                self._learn_next()
                advanced = True
            else:
                prompt.revealed = True
                advanced = False
            return {"correct": correct, "advanced": advanced, "step": step, "kind": kind}

        if correct:
            if prompt.kind == "NORMAL":
                self.pos += 1
                self.since_mistake += 1
            else:  # MISTAKE rep answered correctly
                self.mistakes[prompt.order_index] = self.mistakes.get(prompt.order_index, 0) + 1
                if self.mistakes[prompt.order_index] >= REQUIRED_CORRECT:
                    self.mastered.add(prompt.order_index)
                    del self.mistakes[prompt.order_index]
            self._set_next_train()
            advanced = True
        else:
            oi = prompt.order_index
            if oi not in self.mastered and oi not in self.mistakes:
                self.mistakes[oi] = 0
            prompt.revealed = True
            advanced = False
        return {"correct": correct, "advanced": advanced, "step": step, "kind": kind}

    def skip(self) -> None:
        prompt = self.current
        self._push_snapshot(applied_move_id=None, applied_correct=None)
        if self.mode == "LEARN":
            self.pos = prompt.order_index + 1
            self._learn_next()
            return
        if prompt.kind == "NORMAL":
            self.pos += 1
            self.since_mistake += 1
        self._set_next_train()


# Process-global live sessions (single personal user).
DRIVERS: dict[int, SessionDriver] = {}


# ------------------------------ build the line ------------------------------
def build_steps(db: Session, line: models.Line, side: str) -> list[SessionStep]:
    moves = (
        db.query(models.Move)
        .filter(models.Move.line_id == line.id, models.Move.is_mainline.is_(True))
        .order_by(models.Move.ply_index.asc())
        .all()
    )
    side_char = "w" if side == "WHITE" else "b"
    steps: list[SessionStep] = []
    order = 0
    for i, move in enumerate(moves):
        if move.from_position.side_to_move != side_char:
            continue
        reply = moves[i + 1] if i + 1 < len(moves) else None
        intro = moves[i - 1] if i - 1 >= 0 else None
        steps.append(
            SessionStep(
                order_index=order,
                move_id=move.id,
                from_fen=move.from_position.fen,
                to_fen=move.to_position.fen,
                expected_uci=move.uci,
                expected_san=move.san,
                comment=move.comment,
                move_number=move.move_number,
                side_of_move=move.from_position.side_to_move,
                reply_uci=(reply.uci if reply else None),
                reply_san=(reply.san if reply else None),
                reply_fen=(reply.to_position.fen if reply else None),
                intro_uci=(intro.uci if intro else None),
                intro_san=(intro.san if intro else None),
            )
        )
        order += 1
    return steps


# ------------------------------ persistence ------------------------------
def _bump_move_state(db: Session, session_id: int, move_id: int, correct: bool) -> None:
    state = (
        db.query(models.SessionMoveState)
        .filter_by(session_id=session_id, move_id=move_id)
        .first()
    )
    if state is None:
        return
    state.times_seen += 1
    if correct:
        state.times_correct += 1
    else:
        state.times_wrong += 1


def _sync_session(db: Session, driver: SessionDriver) -> None:
    db.query(models.SessionMistake).filter_by(session_id=driver.session_id).delete(
        synchronize_session=False
    )
    for oi, count in driver.mistakes.items():
        step = driver.steps[oi]
        db.add(
            models.SessionMistake(
                session_id=driver.session_id,
                move_id=step.move_id,
                order_index=oi,
                required=REQUIRED_CORRECT,
                correct_count=count,
                mastered=False,
            )
        )
    for oi in driver.mastered:
        step = driver.steps[oi]
        db.add(
            models.SessionMistake(
                session_id=driver.session_id,
                move_id=step.move_id,
                order_index=oi,
                required=REQUIRED_CORRECT,
                correct_count=REQUIRED_CORRECT,
                mastered=True,
            )
        )
    session_row = db.get(models.TrainingSession, driver.session_id)
    if session_row is not None:
        session_row.rounds_completed = min(driver.round_index, driver.target_rounds)
        session_row.status = "COMPLETED" if driver.finished else "ACTIVE"
        session_row.completed_at = utcnow() if driver.finished else None


# ------------------------------ DTO building ------------------------------
def _state_fields(driver: SessionDriver, message: str | None = None) -> dict:
    total = len(driver.steps)
    step = driver.current_step()

    last_san = last_uci = None
    if step is not None and step.intro_san:
        last_san, last_uci = step.intro_san, step.intro_uci

    revealed = False
    expected_san = expected_uci = comment = None
    if step is not None and (
        driver.mode == "LEARN" or (driver.current and driver.current.revealed)
    ):
        revealed = True
        expected_san, expected_uci, comment = (
            step.expected_san,
            step.expected_uci,
            step.comment,
        )

    return dict(
        session_id=driver.session_id,
        line_id=driver.line_id,
        mode=driver.mode,
        side=driver.side,
        prompt_kind=(driver.current.kind if driver.current else None),
        fen=(step.from_fen if step else driver.display_fen()),
        side_to_move=(step.side_of_move if step else None),
        board_orientation=("white" if driver.side == "WHITE" else "black"),
        revealed=revealed,
        expected_san=expected_san,
        expected_uci=expected_uci,
        comment=comment,
        last_move_san=last_san,
        last_move_uci=last_uci,
        move_number=(step.move_number if step else None),
        round=driver.round_display(),
        target_rounds=driver.target_rounds,
        line_index=(step.order_index + 1 if step else total),
        line_length=total,
        mistakes_total=driver.mistakes_total(),
        mistakes_remaining=len(driver.mistakes),
        mastered_count=len(driver.mastered),
        message=message,
        finished=driver.finished,
        can_undo=bool(driver.snapshots),
    )


# ------------------------------ public API ------------------------------
def create_session(db: Session, req: schemas.SessionCreateRequest):
    line = db.get(models.Line, req.line_id)
    if line is None:
        raise HTTPException(status_code=404, detail="Line not found")

    steps = build_steps(db, line, req.side)
    target = 1 if req.mode == "LEARN" else 3
    session_row = models.TrainingSession(
        line_id=line.id,
        side=req.side,
        mode=req.mode,
        target_rounds=target,
        rounds_completed=0,
        line_length=len(steps),
        status="ACTIVE" if steps else "COMPLETED",
        created_at=utcnow(),
        completed_at=None if steps else utcnow(),
    )
    db.add(session_row)
    db.commit()
    db.refresh(session_row)

    for step in steps:
        db.add(
            models.SessionMoveState(
                session_id=session_row.id,
                move_id=step.move_id,
                order_index=step.order_index,
                from_fen=step.from_fen,
                to_fen=step.to_fen,
                expected_uci=step.expected_uci,
                expected_san=step.expected_san,
                comment=step.comment,
            )
        )
    db.commit()

    driver = SessionDriver(
        session_id=session_row.id,
        line_id=line.id,
        mode=req.mode,
        side=req.side,
        target_rounds=target,
        steps=steps,
    )
    driver.init()
    DRIVERS[session_row.id] = driver
    return session_row, driver


def get_driver(session_id: int) -> SessionDriver:
    driver = DRIVERS.get(session_id)
    if driver is None:
        raise HTTPException(
            status_code=404,
            detail="Training session not found or expired — start a new one.",
        )
    return driver


def current(session_id: int) -> schemas.SessionStateOut:
    return schemas.SessionStateOut(**_state_fields(get_driver(session_id)))


def submit_move(
    db: Session, session_id: int, uci: str, time_taken_ms: int | None
) -> schemas.MoveResultOut:
    driver = get_driver(session_id)
    if driver.finished:
        raise HTTPException(status_code=400, detail="Session already finished")

    step = driver.current_step()
    normalized = chess_service.normalize_uci(step.from_fen, uci)
    result = driver.apply_move(normalized)
    correct, advanced, kind = result["correct"], result["advanced"], result["kind"]

    log = models.TrainingLog(
        session_id=session_id,
        move_id=step.move_id,
        answer_uci=normalized,
        correct=correct,
        used_undo=driver.consume_used_undo(),
        time_taken_ms=time_taken_ms,
        reviewed_at=utcnow(),
    )
    db.add(log)
    db.flush()
    driver.attach_log_id(log.id)
    _bump_move_state(db, session_id, step.move_id, correct)
    _sync_session(db, driver)
    db.commit()

    played_to_fen = auto_reply_uci = auto_reply_san = auto_reply_fen = None
    if correct:
        played_to_fen = step.to_fen
        if kind in ("NORMAL", "LEARN"):
            auto_reply_uci, auto_reply_san, auto_reply_fen = (
                step.reply_uci,
                step.reply_san,
                step.reply_fen,
            )
        message = "Correct! Line complete." if driver.finished else "Correct!"
    else:
        message = "Incorrect — the correct move is shown."

    return schemas.MoveResultOut(
        **_state_fields(driver, message=message),
        correct=correct,
        advanced=advanced,
        played_to_fen=played_to_fen,
        auto_reply_uci=auto_reply_uci,
        auto_reply_san=auto_reply_san,
        auto_reply_fen=auto_reply_fen,
    )


def skip(db: Session, session_id: int) -> schemas.SessionStateOut:
    driver = get_driver(session_id)
    if driver.finished:
        raise HTTPException(status_code=400, detail="Session already finished")
    driver.skip()
    _sync_session(db, driver)
    db.commit()
    return schemas.SessionStateOut(**_state_fields(driver, message="Continued."))


def undo(db: Session, session_id: int) -> schemas.SessionStateOut:
    driver = get_driver(session_id)
    snap = driver.undo()
    if snap is None:
        raise HTTPException(status_code=400, detail="Nothing to undo")

    if snap.log_id is not None:
        log = db.get(models.TrainingLog, snap.log_id)
        if log is not None:
            db.delete(log)
    if snap.applied_move_id is not None:
        state = (
            db.query(models.SessionMoveState)
            .filter_by(session_id=session_id, move_id=snap.applied_move_id)
            .first()
        )
        if state is not None:
            state.times_seen = max(0, state.times_seen - 1)
            if snap.applied_correct:
                state.times_correct = max(0, state.times_correct - 1)
            else:
                state.times_wrong = max(0, state.times_wrong - 1)
    _sync_session(db, driver)
    db.commit()
    return schemas.SessionStateOut(**_state_fields(driver, message="Took back the last move."))


def hint(session_id: int) -> schemas.HintOut:
    driver = get_driver(session_id)
    step = driver.current_step()
    if step is None:
        raise HTTPException(status_code=400, detail="No move to hint")
    return schemas.HintOut(
        from_square=step.expected_uci[0:2],
        to_square=step.expected_uci[2:4],
        san=step.expected_san,
    )
