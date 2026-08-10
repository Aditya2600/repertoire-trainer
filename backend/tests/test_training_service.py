from app import models, schemas
from app.services import pgn_import_service, seed_service, training_service


def _make_line_with_seed(db):
    course = models.Course(name="C")
    db.add(course)
    db.commit()
    db.refresh(course)
    chapter = models.Chapter(course_id=course.id, name="Ch", order_no=1)
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    line = models.Line(chapter_id=chapter.id, name="L", order_no=1)
    db.add(line)
    db.commit()
    db.refresh(line)
    pgn_import_service.import_pgn_to_line(db, line.id, seed_service.SEED_PGN)
    return line


def _expected_uci(session_id):
    return training_service.get_driver(session_id).current_step().expected_uci


def _play_correct(db, session_id):
    return training_service.submit_move(db, session_id, _expected_uci(session_id), 100)


def test_build_line_black_has_five_moves(db):
    line = _make_line_with_seed(db)
    state = training_service.create_session(
        db, schemas.SessionCreateRequest(line_id=line.id, mode="TRAIN", side="BLACK")
    )[1]
    # Black plays Nf6, g6, Bg7, d6, O-O
    assert len(state.steps) == 5
    cur = training_service.current(state.session_id)
    assert cur.side_to_move == "b"
    assert cur.last_move_san == "d4"  # White's auto-played opening move
    assert cur.expected_san is None  # hidden in TRAIN
    assert cur.prompt_kind == "NORMAL"


def test_learn_mode_reveals_answer_one_pass(db):
    line = _make_line_with_seed(db)
    row, _ = training_service.create_session(
        db, schemas.SessionCreateRequest(line_id=line.id, mode="LEARN", side="WHITE")
    )
    cur = training_service.current(row.id)
    assert cur.target_rounds == 1
    assert cur.revealed is True
    assert cur.expected_san == "d4"

    seen = 0
    while not training_service.current(row.id).finished and seen < 50:
        _play_correct(db, row.id)
        seen += 1
    assert training_service.current(row.id).finished is True
    assert seen == 5  # one pass over White's 5 moves


def test_train_all_correct_completes_after_three_rounds(db):
    line = _make_line_with_seed(db)
    row, _ = training_service.create_session(
        db, schemas.SessionCreateRequest(line_id=line.id, mode="TRAIN", side="WHITE")
    )
    moves = 0
    result = None
    while not (result and result.finished) and moves < 100:
        result = _play_correct(db, row.id)
        moves += 1
    assert result.finished is True
    assert result.mistakes_total == 0
    assert moves == 15  # 5 moves x 3 rounds, no mistakes
    assert db.query(models.TrainingLog).filter_by(session_id=row.id).count() == 15
    session_row = db.get(models.TrainingSession, row.id)
    assert session_row.status == "COMPLETED"
    assert session_row.rounds_completed == 3


def test_wrong_move_reveals_and_enqueues_mistake(db):
    line = _make_line_with_seed(db)
    row, _ = training_service.create_session(
        db, schemas.SessionCreateRequest(line_id=line.id, mode="TRAIN", side="WHITE")
    )
    result = training_service.submit_move(db, row.id, "a2a3", 100)  # wrong
    assert result.correct is False
    assert result.advanced is False
    assert result.revealed is True
    assert result.expected_san == "d4"
    assert result.expected_uci == "d2d4"
    assert result.mistakes_total == 1
    assert result.mistakes_remaining == 1
    # a mistake row was persisted
    assert db.query(models.SessionMistake).filter_by(session_id=row.id).count() == 1


def test_mistake_requires_three_correct_to_master(db):
    line = _make_line_with_seed(db)
    row, _ = training_service.create_session(
        db, schemas.SessionCreateRequest(line_id=line.id, mode="TRAIN", side="WHITE")
    )
    training_service.submit_move(db, row.id, "a2a3", 100)  # miss move 1 -> mistake

    result = None
    moves = 0
    while not (result and result.finished) and moves < 300:
        result = _play_correct(db, row.id)
        moves += 1
    assert result.finished is True
    # the missed move ended up mastered (3 correct mistake reps)
    assert result.mastered_count == 1
    assert result.mistakes_remaining == 0
    mastered = (
        db.query(models.SessionMistake)
        .filter_by(session_id=row.id, mastered=True)
        .count()
    )
    assert mastered == 1


def test_undo_restores_previous_prompt_and_drops_log(db):
    line = _make_line_with_seed(db)
    row, _ = training_service.create_session(
        db, schemas.SessionCreateRequest(line_id=line.id, mode="TRAIN", side="WHITE")
    )
    _play_correct(db, row.id)  # advance past move 1
    after = training_service.current(row.id)
    assert after.line_index == 2
    assert after.can_undo is True
    assert db.query(models.TrainingLog).filter_by(session_id=row.id).count() == 1

    restored = training_service.undo(db, row.id)
    assert restored.line_index == 1
    assert restored.can_undo is False
    # the undone attempt's log was removed
    assert db.query(models.TrainingLog).filter_by(session_id=row.id).count() == 0


def test_expired_session_returns_404(db):
    import pytest
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        training_service.current(999999)
    assert exc.value.status_code == 404
