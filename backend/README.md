# Backend — Repertoire Trainer API

FastAPI + SQLAlchemy + python-chess. Source of truth for move correctness and training state.

## Run

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Postgres (default): start it with `docker compose up -d db` from the repo root, then:
cp .env.example .env
# ...or SQLite, no Docker:
export DATABASE_URL="sqlite:///./chess.db"

python -m app.seed                     # sample data (idempotent)
uvicorn app.main:app --reload          # http://localhost:8000/docs
```

Tables are created on startup (`Base.metadata.create_all`) — no migration step for the MVP.

## Import a multi-game PGN file

```bash
python -m app.import_pgn_file "../The Unexplored London Heinzel Variation.pgn" ["Course Name"]
```

Each game becomes a **line**; lines are grouped into **chapters** by their `[Black]` header; the
course name defaults to the first `[Event]`.

## Data model

`courses → chapters → lines → moves` (moves reference de-duplicated `positions` via `fen_key`).
Training is session-based: `training_sessions`, `session_move_states`, `session_mistakes`,
`training_logs`.

## Key endpoints

- Courses: `GET/POST /api/courses`, `GET/PUT/DELETE /api/courses/{id}`
- Chapters: `GET/POST /api/courses/{id}/chapters`, `GET/PUT/DELETE /api/chapters/{id}`
- Lines: `GET/POST /api/chapters/{id}/lines`, `GET/PUT/DELETE /api/lines/{id}`
- PGN: `POST /api/courses/import-pgn`, `POST /api/courses/{id}/import-pgn`, `POST /api/lines/{id}/import-pgn`
- Training: `POST /api/training/session`, `GET …/{id}/current`, `POST …/{id}/move`,
  `POST …/{id}/skip`, `POST …/{id}/undo`, `GET …/{id}/hint`
- Stats: `GET /api/stats/dashboard`
- Seed: `POST /api/seed`

## Tests

```bash
pytest            # runs against in-memory SQLite
```
