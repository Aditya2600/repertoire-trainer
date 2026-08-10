import chess
import pytest

from app.services import chess_service


def test_fen_key_strips_clocks():
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    assert (
        chess_service.fen_key(fen)
        == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -"
    )


def test_transpositions_share_fen_key():
    # 1.d4 d5 2.c4  and  1.c4 d5 2.d4 reach the same position.
    b1 = chess.Board()
    for san in ("d4", "d5", "c4"):
        b1.push_san(san)
    b2 = chess.Board()
    for san in ("c4", "d5", "d4"):
        b2.push_san(san)
    assert chess_service.fen_key(b1.fen()) == chess_service.fen_key(b2.fen())


def test_apply_uci_legal():
    nxt = chess_service.apply_uci(chess_service.STARTING_FEN, "e2e4")
    assert nxt.startswith("rnbqkbnr/pppppppp/8/8/4P3")


def test_apply_uci_illegal_raises():
    with pytest.raises(ValueError):
        chess_service.apply_uci(chess_service.STARTING_FEN, "e2e5")


def test_normalize_uci_autoqueens_and_lowercases():
    fen = "8/4P3/8/8/8/8/8/k6K w - - 0 1"  # white pawn on e7
    assert chess_service.normalize_uci(fen, "e7e8") == "e7e8q"
    assert chess_service.normalize_uci(fen, "E7E8Q") == "e7e8q"


def test_side_to_move():
    assert chess_service.side_to_move(chess_service.STARTING_FEN) == "w"
    after_e4 = chess_service.apply_uci(chess_service.STARTING_FEN, "e2e4")
    assert chess_service.side_to_move(after_e4) == "b"
