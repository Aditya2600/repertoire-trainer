"""Thin wrappers over python-chess — the backend's chess brain.

The backend is the single source of truth for move legality and correctness.
All FENs handed to the rest of the app are produced by python-chess so the
en-passant field is already filtered for actual legality.
"""
import chess

STARTING_FEN = chess.STARTING_FEN


def fen_key(fen: str) -> str:
    """Position-defining prefix of a FEN (pieces, side, castling, en-passant).

    Drops the halfmove/fullmove clocks so two move-orders that transpose into
    the same structural position de-duplicate to a single ``positions`` row.
    """
    return " ".join(fen.split(" ")[:4])


def side_to_move(fen: str) -> str:
    """'w' or 'b' for the side to move in ``fen``."""
    return "w" if chess.Board(fen).turn == chess.WHITE else "b"


def normalize_uci(fen: str, uci: str) -> str:
    """Lowercase a UCI move and auto-queen a promotion the client omitted."""
    uci = uci.strip().lower()
    if len(uci) == 4:
        board = chess.Board(fen)
        try:
            piece = board.piece_at(chess.parse_square(uci[0:2]))
        except ValueError:
            return uci
        if piece is not None and piece.piece_type == chess.PAWN and uci[3] in ("1", "8"):
            return uci + "q"
    return uci


def is_legal_uci(fen: str, uci: str) -> bool:
    """Whether ``uci`` is a legal move in ``fen``."""
    try:
        board = chess.Board(fen)
        move = chess.Move.from_uci(normalize_uci(fen, uci))
    except ValueError:
        return False
    return move in board.legal_moves


def apply_uci(fen: str, uci: str) -> str:
    """Apply a UCI move to a FEN and return the resulting FEN.

    Raises ``ValueError`` if the move is illegal.
    """
    board = chess.Board(fen)
    move = chess.Move.from_uci(normalize_uci(fen, uci))
    if move not in board.legal_moves:
        raise ValueError(f"illegal move {uci!r} in position {fen!r}")
    board.push(move)
    return board.fen()


def uci_to_san(fen: str, uci: str) -> str:
    """SAN for a UCI move played in ``fen``."""
    board = chess.Board(fen)
    return board.san(chess.Move.from_uci(normalize_uci(fen, uci)))


def san_to_uci(fen: str, san: str) -> str:
    """UCI for a SAN move played in ``fen``."""
    board = chess.Board(fen)
    return board.parse_san(san).uci()
