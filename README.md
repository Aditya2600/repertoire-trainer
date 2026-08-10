# Repertoire Trainer

A personal, single-user **chess opening repertoire trainer** — a from-scratch clone of the
Chessable MoveTrainer learn-with-repetition loop. Import opening lines from PGN, then train them
on a real chessboard: the line repeats **3×**, the opponent's moves auto-play, wrong answers are
revealed (with the PGN comment) and queued as **mistakes** that you must answer correctly **3×**
to master.

> **Legal note.** This is an original, personal training tool. It ships no proprietary content.
> Any PGN you import (including your own purchased Chessable course exports) stays on your machine
> in your local database — nothing is uploaded or redistributed.

## Features

- **Course → Chapter → Line → Moves** hierarchy, built automatically from multi-game PGNs
  (each game = a line; games grouped into chapters by their `[Black]` section header; the course
  name comes from `[Event]`).
- **PGN import** via `python-chess` — mainlines, comments, and exercise lines that start from a
  custom `[FEN]`. Positions are de-duplicated globally by FEN so transpositions share storage.
- **Session-based training** (no day-based spaced repetition):
  - Train a line as **White** or **Black**; opponent moves auto-play.
  - Whole line repeated **3 rounds**.
  - Wrong move → red feedback + correct move (SAN + UCI) + the stored comment, then **retry** or
    **continue**; the move is added to a **mistake queue**.
  - Each mistake must be answered correctly **3 times** to be mastered; mistakes are drilled during
    and at the end of the session.
  - **Undo** the last move (also rewinds the opponent's auto-reply), **Hint**, board flip.
  - A lightweight **Learn** mode walks a line once with answers shown.
- **Dashboard** stats: courses, chapters, lines, moves, attempts, accuracy, and last-session
  mistakes / mastered.
- A **Chessable-style trainer UI**: left line-list with completion ticks + progress ring, center
  board with last-move highlights and a progress bar, right "Quiz X/3 · {side} to play!" panel.

## Tech stack

| Layer    | Choice |
|----------|--------|
| Frontend | React 19 + TypeScript + Vite, `react-chessboard` v5, `chess.js`, React Router 7, Tailwind v4, axios |
| Backend  | Python (FastAPI), `python-chess`, SQLAlchemy 2.0 |
| Database | PostgreSQL (default, via Docker) or SQLite (zero-setup fallback) |

## Project structure

```
repertoire-trainer/
  docker-compose.yml          # Postgres service
  backend/
    app/
      main.py config.py db.py models.py schemas.py crud.py
      import_pgn_file.py seed.py
      services/  chess_service pgn_import_service training_service stats_service seed_service
      routers/   courses chapters lines pgn training stats seed
    tests/                    # pytest (run against in-memory SQLite)
    requirements.txt
  frontend/
    src/  api/ components/ pages/ types/ App.tsx main.tsx
```

## Setup

### Backend

**Option A — PostgreSQL via Docker (default):**

```bash
docker compose up -d db            # Postgres on :5432 (user/pass/db = chess)

cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                # DATABASE_URL already points at the Docker Postgres

python -m app.seed                  # tiny sample line
uvicorn app.main:app --reload       # http://localhost:8000  (docs at /docs)
```

**Option B — SQLite (no Docker):**

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="sqlite:///./chess.db"
python -m app.seed
uvicorn app.main:app --reload
```

**Import a full PGN course** (the included London file, or any multi-game PGN). Use the **same
`DATABASE_URL`** as the server, run from `backend/`:

```bash
python -m app.import_pgn_file "../The Unexplored London Heinzel Variation.pgn"
# -> 776 games -> 14 chapters, 776 lines, 19,550 moves
```

You can also paste a PGN in the UI (Courses → "Import PGN as course").

### Frontend

```bash
cd frontend
npm install
npm run dev                         # http://localhost:5173
```

The frontend calls `http://localhost:8000/api` by default (override with `VITE_API_URL`).

### Default URLs

- Backend API + Swagger docs: **http://localhost:8000** / **http://localhost:8000/docs**
- Frontend: **http://localhost:5173**

## Example PGN

```
[Event "My Repertoire"]
[White "King's Indian: Classical"]
[Black "Chapter 1"]

1. d4 Nf6 2. c4 g6 3. Nc3 Bg7 4. e4 d6 5. Nf3 O-O { Black is fully developed. }
```

Importing this at the course level creates a course with a "Chapter 1" chapter containing one line,
"King's Indian: Classical".

## Tests

```bash
cd backend && source venv/bin/activate
pytest                              # chess helpers, PGN import, training engine, undo, mistakes
```

## Current limitations

- **Mainline only** — embedded PGN `( … )` variations are not yet imported (the supported
  Chessable-style exports use separate games per line, which *are* fully supported).
- **In-memory live sessions** — scheduling/undo run in the backend process; a restart drops an
  in-progress session (the UI just starts a new one). The line, mistakes, logs and stats persist.
- Single user, no authentication.
- Session-based repetition only (no cross-day scheduling yet).

## Future improvements

- Embedded variation-tree import & training
- Optional cross-day spaced repetition (FSRS) on top of session training
- Stockfish analysis, Lichess study import, opening explorer
- Tags, keyboard shortcuts, arrows/highlights
- Resumable (fully DB-persisted) sessions, offline mode, cloud sync
- Multiple users / auth
