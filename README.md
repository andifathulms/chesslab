# ChessLab

A meta-level chess analytics platform powered by Lichess data. ChessLab analyzes
how chess openings trend over time, which openings work best at each rating
bracket, and where players blunder most on the board — using Lichess's free
Opening Explorer API and public puzzle/game databases.

See [PRD.md](PRD.md) for the product vision and [CLAUDE.md](CLAUDE.md) for build
conventions and exact build order.

## Stack

| Layer | Technology |
|---|---|
| Backend | Django 5 + Django REST Framework |
| Task Queue | Celery + Redis |
| Database | PostgreSQL 16 + TimescaleDB |
| Frontend | Next.js 14 (App Router) + Tailwind |
| Charts | Recharts + D3.js |
| Container | Docker + Docker Compose |

## Quick start

```bash
cp .env.example .env          # fill in LICHESS_API_TOKEN
docker-compose up --build

# in another shell — one-time setup
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py seed_openings
```

- Backend API: http://localhost:8000/api/
- Frontend: http://localhost:3000

## Backend commands

```bash
python manage.py seed_openings        # load ECO A00–E99 reference data
python manage.py process_puzzles <csv># build BlunderSquare aggregates
celery -A config worker -l info       # run task worker
celery -A config beat -l info         # run scheduler
```

## Features

1. **Opening Explorer** — win rate by color/bracket, popularity trend, top continuations
2. **Trend Heatmap** — opening popularity shifts over time (D3 grid)
3. **Player Rating Trajectory** — Lichess rating history
4. **Blunder Heatmap** — where blunders happen on the board (8×8 SVG)
5. **World Chess Pulse** — live dashboard of Lichess activity
6. **Rating Bracket Meta** — what works at your level
