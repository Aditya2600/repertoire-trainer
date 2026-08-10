# Frontend — Repertoire Trainer

React 19 + TypeScript + Vite, `react-chessboard` v5, `chess.js`, React Router 7, Tailwind v4.

## Run

```bash
npm install
npm run dev        # http://localhost:5173
```

Point it at a non-default API with an env var:

```bash
VITE_API_URL="http://localhost:8000/api" npm run dev
```

## Build

```bash
npm run build      # outputs to dist/
npm run preview
```

## Pages

- `/` Dashboard — stats + last session
- `/courses` and `/courses/:courseId` — manage courses / chapters, import PGN
- `/chapters/:chapterId` — lines with completion ticks; Learn / Train ♔ / Train ♚ buttons
- `/train/:lineId?mode=TRAIN|LEARN&side=WHITE|BLACK` — the Chessable-style trainer

The board is fully controlled by the server: a dropped move is sent to the backend, which decides
correctness; the board only advances on a correct move (wrong moves snap back and reveal the answer).
