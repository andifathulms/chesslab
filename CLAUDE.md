# CLAUDE.md — ChessLab

## What You Are Building

ChessLab is a meta-level chess analytics platform powered by Lichess data. It
analyzes how chess openings trend over time, which openings work best at each
rating bracket, and where players blunder most on the board — using Lichess's
free Opening Explorer API and publicly available puzzle/game databases.

Read PRD.md first. This file contains all build conventions and exact build order.

---

## Repository Structure

```
chesslab/
├── backend/
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── local.py
│   │   │   └── production.py
│   │   ├── celery.py
│   │   └── urls.py
│   ├── apps/
│   │   ├── openings/          # Opening model, OpeningSnapshot, sync tasks
│   │   │   ├── tasks/
│   │   │   │   ├── explorer_sync.py   # Lichess Opening Explorer → OpeningSnapshot
│   │   │   │   └── pulse.py           # Hourly ChessPulseSnapshot
│   │   │   └── management/commands/
│   │   │       └── seed_openings.py   # Load ECO opening list
│   │   ├── blunders/          # BlunderSquare, puzzle processing
│   │   │   └── management/commands/
│   │   │       └── process_puzzles.py
│   │   ├── players/           # PlayerProfile, cached Lichess user data
│   │   ├── pulse/             # ChessPulseSnapshot
│   │   └── api/               # All DRF viewsets
│   ├── data/
│   │   └── eco_openings.json  # ECO A00-E99 reference data (seeded once)
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   │   ├── opening/       # OpeningSearch, OpeningDetail, WinRateBar
│   │   │   ├── trends/        # TrendHeatmap (D3), TrendCell
│   │   │   ├── blunders/      # BlunderBoard (D3 SVG 8×8), BlunderFilters
│   │   │   ├── player/        # RatingTrajectory, PlayerCard
│   │   │   ├── pulse/         # PulseDashboard, OpeningsFeed
│   │   │   └── ui/            # ECOBadge, WinRateBar, BracketSelector
│   │   ├── lib/api.ts
│   │   └── styles/tokens.css  # Board design system tokens
│   └── package.json
├── docker-compose.yml
└── nginx/chesslab.conf
```

---

## Environment Variables

```env
SECRET_KEY=
DEBUG=False
ALLOWED_HOSTS=
DATABASE_URL=postgresql://chesslab:password@db:5432/chesslab
REDIS_URL=redis://redis:6379/0

# Lichess API (free OAuth token — register at lichess.org/account/oauth/token)
# Required scopes: none (read-only public data only needs a basic token)
LICHESS_API_TOKEN=lip_xxxxxxxxxxxxxxxxxxxxxxxx

NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Django Conventions

- Django 5 + DRF 3.15+
- TimescaleDB hypertable on `OpeningSnapshot.month`
- All apps under `backend/apps/`

### Base Model
```python
class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True
```

### TimescaleDB Hypertable
```python
# In OpeningSnapshot migration:
migrations.RunSQL(
    "SELECT create_hypertable('openings_openingsnapshot', 'month', "
    "if_not_exists => TRUE);",
    reverse_sql="SELECT 1;"
)
```

---

## Lichess API Conventions

### CRITICAL: Two Different Hosts

```python
LICHESS_BASE = "https://lichess.org"
LICHESS_EXPLORER = "https://explorer.lichess.org"   # ← NOT lichess.org
# Opening Explorer endpoints MUST use explorer.lichess.org
# Using lichess.org for these endpoints silently returns wrong data
```

### Authentication Header (required for Opening Explorer since recent API change)
```python
LICHESS_HEADERS = {
    "Authorization": f"Bearer {settings.LICHESS_API_TOKEN}",
    "Accept": "application/json",
}
```

### Opening Explorer Endpoint Shape
```python
def fetch_opening_stats(
    uci_moves: str,
    speeds: list[str],
    ratings: list[int],
    since: str,   # "YYYY-MM" format
    until: str,
) -> dict:
    """
    Fetch win/draw/loss stats for a position from Lichess Opening Explorer.
    uci_moves: space-separated UCI moves e.g. "e2e4 e7e5 g1f3"
    speeds: subset of ["ultraBullet", "bullet", "blitz", "rapid", "classical"]
    ratings: subset of [1000, 1200, 1400, 1600, 1800, 2000, 2200, 2500]
    """
    resp = requests.get(
        f"{LICHESS_EXPLORER}/lichess",
        headers=LICHESS_HEADERS,
        params={
            "play": uci_moves,
            "speeds": ",".join(speeds),
            "ratings": ",".join(str(r) for r in ratings),
            "since": since,
            "until": until,
            "moves": 10,       # top 10 continuations
            "topGames": 0,     # we don't need game IDs
            "recentGames": 0,
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()

# Response shape:
# {
#   "white": 41523,      # white wins (count)
#   "draws": 21049,      # draws
#   "black": 38764,      # black wins
#   "moves": [
#     {
#       "uci": "e7e5",
#       "san": "e5",
#       "white": 15000,
#       "draws": 8000,
#       "black": 12000,
#       "averageOpponentRating": 1650,
#       "game": null
#     },
#     ...
#   ]
# }
```

### Opening Explorer History Endpoint
```python
def fetch_opening_history(uci_moves: str, speeds: list[str]) -> list[dict]:
    """
    Get monthly popularity trend for a position.
    Returns list of {month, white, draws, black} dicts.
    """
    resp = requests.get(
        f"{LICHESS_EXPLORER}/lichess/history",
        headers=LICHESS_HEADERS,
        params={
            "play": uci_moves,
            "speeds": ",".join(speeds),
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["history"]
    # Each item: {"month": "2023-01", "white": 1234, "draws": 567, "black": 890}
```

### Rate Limiting Strategy
Lichess API rate limits are complex and undocumented — they vary by endpoint
and authentication level. Follow these rules to avoid 429 errors:

```python
EXPLORER_DELAY_SECONDS = 1.0   # between explorer requests
PLAYER_API_DELAY_SECONDS = 2.0  # between player API requests
MAX_RETRIES = 3

def lichess_get_with_retry(url: str, params: dict, delay: float = 1.0) -> dict:
    for attempt in range(MAX_RETRIES):
        resp = requests.get(url, headers=LICHESS_HEADERS, params=params, timeout=15)
        if resp.status_code == 429:
            wait = 60 * (attempt + 1)  # back off 60s, 120s, 180s
            logger.warning(f"Lichess 429 — waiting {wait}s")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        time.sleep(delay)
        return resp.json()
    raise Exception(f"Lichess API failed after {MAX_RETRIES} retries: {url}")
```

---

## Opening Sync Task Architecture

```python
# apps/openings/tasks/explorer_sync.py

TIME_CONTROLS = {
    "BLITZ": ["blitz"],
    "RAPID": ["rapid"],
    "CLASSICAL": ["classical"],
}

RATING_BRACKETS = {
    1200: [1000, 1200],
    1600: [1400, 1600],
    2000: [1800, 2000],
    2500: [2200, 2500],
}

@shared_task
def sync_opening_stats_monthly():
    """
    Run on 1st of each month. Fetch last month's stats for all tracked openings.
    Estimated runtime: top 200 openings × 3 time controls × 4 brackets
    = 2400 API calls × ~1s each = ~40 minutes. Run as a single task, not parallel.
    """
    last_month = (date.today().replace(day=1) - timedelta(days=1))
    month_str = last_month.strftime("%Y-%m")

    for opening in Opening.objects.filter(is_indexed=True).order_by('id'):
        for tc_name, speeds in TIME_CONTROLS.items():
            for bracket, ratings in RATING_BRACKETS.items():
                try:
                    data = fetch_opening_stats(
                        uci_moves=opening.uci_moves,
                        speeds=speeds,
                        ratings=ratings,
                        since=month_str,
                        until=month_str,
                    )
                    total = data['white'] + data['draws'] + data['black']
                    if total < 10:
                        continue  # skip low-volume positions
                    OpeningSnapshot.objects.update_or_create(
                        opening=opening,
                        month=date(last_month.year, last_month.month, 1),
                        time_control=tc_name,
                        rating_bracket=bracket,
                        defaults={
                            'white_wins': data['white'],
                            'draws': data['draws'],
                            'black_wins': data['black'],
                            'total_games': total,
                            'white_win_rate': data['white'] / total,
                        }
                    )
                except Exception as e:
                    logger.error(f"Failed syncing {opening.eco_code} {tc_name} {bracket}: {e}")
                    continue
```

---

## Puzzle Processing (Blunder Heatmap)

```python
# apps/blunders/management/commands/process_puzzles.py
# Lichess puzzle CSV columns:
# PuzzleId, FEN, Moves, Rating, RatingDeviation, Popularity, NbPlays, Themes, GameUrl, OpeningTags

import chess
import csv

def get_game_phase(board: chess.Board) -> str:
    """
    Classify game phase from board state.
    Opening: ≤ 10 moves played (full move number ≤ 10)
    Endgame: total material < 26 points (queen=9, rook=5, bishop/knight=3, pawn=1)
    Middlegame: everything else
    """
    if board.fullmove_number <= 10:
        return "OPENING"
    material = sum(
        len(board.pieces(pt, c)) * val
        for c in [chess.WHITE, chess.BLACK]
        for pt, val in [(chess.QUEEN, 9), (chess.ROOK, 5),
                        (chess.BISHOP, 3), (chess.KNIGHT, 3), (chess.PAWN, 1)]
    )
    return "ENDGAME" if material < 26 else "MIDDLEGAME"

def get_rating_bracket(rating: int) -> int:
    """Map numeric rating to bracket."""
    if rating < 1400: return 1200
    if rating < 1800: return 1600
    if rating < 2200: return 2000
    return 2500

def process_puzzle_row(row: dict):
    """Extract blunder context from a single puzzle row."""
    try:
        board = chess.Board(row['FEN'])
        moves = row['Moves'].split()
        if not moves:
            return None
        # The first move in the puzzle = the blunder the opponent made
        # The from_square of the RESPONSE (2nd move if available, else 1st)
        # is what we're tracking as the "blunder square"
        blunder_move = chess.Move.from_uci(moves[0])
        from_sq = blunder_move.from_square
        piece = board.piece_at(from_sq)
        if piece is None:
            return None
        return {
            'square': chess.square_name(from_sq),
            'piece_type': piece.symbol().upper(),
            'game_phase': get_game_phase(board),
            'rating_bracket': get_rating_bracket(int(row['Rating'])),
        }
    except Exception:
        return None
```

---

## ECO Opening Seed Data

Seed file `data/eco_openings.json` format:
```json
[
  {
    "eco": "B90",
    "name": "Sicilian Defense",
    "variation": "Najdorf Variation",
    "pgn": "1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6",
    "uci": "e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 d4d4 g8f6 b1c3 a7a6"
  }
]
```
Source: `github.com/lichess-org/chess-openings` — public domain, CSV format.
Convert to JSON during seeding. Include ECO codes A00–E99 (approximately 3000 lines).
For `is_indexed`, initially mark only the top ~500 most common openings as indexed.

---

## DRF Conventions

- All list endpoints: `PageNumberPagination`, page_size=20
- No authentication required (public read-only; Lichess token is server-side only)
- Player endpoint caches for 24 hours (TTL cache or `fetched_at` + manual expiry)
- `WinRateSerializer`: always returns `{white_pct, draw_pct, black_pct, total_games}`
  computed from raw counts — never store percentages, compute on serialize

```python
class WinRateSerializer(serializers.ModelSerializer):
    white_pct = serializers.SerializerMethodField()
    draw_pct = serializers.SerializerMethodField()
    black_pct = serializers.SerializerMethodField()

    def get_white_pct(self, obj):
        if not obj.total_games: return None
        return round(obj.white_wins / obj.total_games * 100, 1)
    # same for draw_pct, black_pct
```

---

## Frontend Conventions

- Next.js 14 App Router, TypeScript
- D3.js for: TrendHeatmap (grid), BlunderBoard (8×8 SVG)
- Recharts for: rating trajectory, popularity line chart, win rate bar
- Chess move notation always in algebraic (SAN): display `e4`, not `e2e4`
- ECO codes always shown in `DM Mono` font
- Win rate always shows three segments (white/draw/black) as horizontal bar

### WinRateBar Component
```tsx
// components/ui/WinRateBar.tsx
// Horizontal 3-segment bar: white | draw | black
// Never show percentages under 5% as labels (too narrow)
// Color: var(--white-win) | var(--draw-neutral) | var(--black-win)
// Always show tooltip on hover with exact counts + percentages
```

### BlunderBoard (D3 SVG 8×8)
```tsx
// components/blunders/BlunderBoard.tsx
// Render an 8×8 board as SVG
// Each square colored by blunder_rate via d3.scaleSequential(d3.interpolateOrRd)
// Overlay chess piece Unicode when a specific piece filter is active
// Board orientation: a1 at bottom-left (standard orientation)
// Coordinates: a-h files on x-axis, 1-8 ranks on y-axis (rank 8 at top)
// Square names from chess.js or computed: files[col] + (8 - row)
```

### TrendHeatmap (D3 grid)
```tsx
// components/trends/TrendHeatmap.tsx
// Grid: rows = openings (sorted by volume), cols = months
// Cell color: d3 diverging scale: interpolateRdYlGn
//   → negative = declining (red), zero = stable (yellow), positive = rising (green)
// Value encoded: month-over-month % change in total_games
// Hover: tooltip with opening name, month, exact % change
// Click cell: navigate to /opening/[eco]
```

### BracketSelector Component
```tsx
// components/ui/BracketSelector.tsx
// Used on Opening detail page and Meta page
// Renders: [1200] [1600] [2000] [2500+] pill buttons
// Active state: board-dark background
// Switching bracket updates all charts on the page via shared state
```

### Component Naming
```
components/
├── opening/
│   ├── OpeningSearch.tsx      # combobox with ECO/name search
│   ├── OpeningDetail.tsx      # full opening page layout
│   ├── ContinuationsList.tsx  # top moves from this position
│   └── PopularityChart.tsx    # 24-month Recharts line
├── trends/
│   ├── TrendHeatmap.tsx       # D3 grid
│   └── TrendCell.tsx          # individual cell component
├── blunders/
│   ├── BlunderBoard.tsx       # D3 SVG 8×8
│   └── BlunderFilters.tsx     # bracket / phase / piece selectors
├── player/
│   ├── PlayerSearch.tsx
│   ├── RatingTrajectory.tsx   # Recharts multi-line
│   └── PlayerCard.tsx
├── pulse/
│   └── PulseDashboard.tsx
└── ui/
    ├── WinRateBar.tsx         # 3-segment horizontal bar
    ├── ECOBadge.tsx           # e.g. "B90" in DM Mono
    ├── BracketSelector.tsx    # 1200/1600/2000/2500+ pills
    └── MoveNotation.tsx       # SAN formatted move display
```

---

## Docker Compose (Local)

```yaml
services:
  db:
    image: timescale/timescaledb:latest-pg16
    environment:
      POSTGRES_DB: chesslab
      POSTGRES_USER: chesslab
      POSTGRES_PASSWORD: password
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7-alpine

  backend:
    build: ./backend
    command: python manage.py runserver 0.0.0.0:8000
    volumes: ["./backend:/app"]
    env_file: .env
    depends_on: [db, redis]
    ports: ["8000:8000"]

  celery:
    build: ./backend
    command: celery -A config worker -l info
    volumes: ["./backend:/app"]
    env_file: .env
    depends_on: [db, redis]

  celery-beat:
    build: ./backend
    command: celery -A config beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
    env_file: .env
    depends_on: [db, redis]

  frontend:
    build: ./frontend
    command: npm run dev
    volumes: ["./frontend:/app"]
    env_file: .env
    ports: ["3000:3000"]

volumes:
  pgdata:
```

---

## Build Order

### Step 1 — Django Foundation
1. Scaffold Django with TimescaleDB enabled
2. Create all models + hypertable migration for OpeningSnapshot
3. Run `seed_openings` management command — load ECO A00–E99 from `data/eco_openings.json`
4. Mark top 200 openings as `is_indexed=True` (by ECO popularity approximation)
5. Register all models in admin
6. Verify: `Opening.objects.count()` ≈ 3000

### Step 2 — Lichess Opening Explorer Sync
1. Configure `LICHESS_API_TOKEN` in env
2. Write `explorer_sync.py` task with rate-limit safety and retry logic
3. Run manually for last 6 months of data (backfill)
4. Verify: `OpeningSnapshot.objects.count()` > 4800 rows
   (200 openings × 3 time controls × 4 brackets × 6 months = 14,400 at saturation)

### Step 3 — Opening Endpoints + Detail Page
1. Build all opening DRF endpoints
2. Frontend: Opening search component
3. Frontend: Opening detail page — win rate bar, popularity chart, bracket selector
4. Test with Sicilian Defense (B20–B99) — should show real data

### Step 4 — Trend Heatmap + Rating Meta
1. Trend heatmap endpoint (compute month-over-month delta in Django)
2. D3 TrendHeatmap component
3. Rating Bracket Meta endpoint + page

### Step 5 — Blunder Heatmap
1. Download Lichess puzzle database CSV (~500MB compressed)
2. Write and run `process_puzzles` management command
3. Verify: `BlunderSquare` rows populated for all 64 squares × phases × brackets
4. Blunder endpoint + BlunderBoard D3 SVG component

### Step 6 — Player + Pulse
1. Player profile endpoint (Lichess API with 24h cache)
2. Rating trajectory chart
3. Pulse hourly task + dashboard

---

## Key Decisions (Do Not Change)

- **Opening Explorer uses `explorer.lichess.org`** — never `lichess.org` for
  explorer endpoints. Easy to get wrong, causes silent data errors
- **Auth token is server-side only** — never expose `LICHESS_API_TOKEN` to frontend
- **Rate limit: 1 second between explorer calls** — don't parallelize these
- **Minimum 10 games per snapshot** — discard low-volume positions from OpeningSnapshot
- **Puzzle database for blunder heatmap** — not full PGN (too large, same signal)
- **Win rates computed at serialize time** — store raw counts in DB, not percentages
- **Player data cached 24h** — never query Lichess API live per user request

---

## Definition of Done (Phase 1–3)

- [ ] `seed_openings` loads ~3000 ECO openings, 200 marked `is_indexed`
- [ ] Opening Explorer sync runs without 429 errors for all 200 indexed openings
- [ ] `OpeningSnapshot` has data for at least 3 months for top openings
- [ ] `/api/openings/search/?q=sicilian` returns correct results
- [ ] `/api/openings/{id}/history/` returns 6-month trend data
- [ ] Opening detail page renders correctly with win rate bar, bracket selector,
      and popularity chart all showing real Lichess data
- [ ] Trend heatmap renders with color-coded opening × month grid
- [ ] Rating meta page shows correct top openings for "1600 blitz as White"
- [ ] `docker-compose up` works cleanly from fresh clone
