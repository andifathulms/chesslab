# PRD — ChessLab

> A meta-level chess analytics platform powered by Lichess. Answers the questions
> Chess.com's stats page never does: how is opening theory evolving? Where do players
> blunder most? What does the chess world actually look like in aggregate, right now?

---

## Vision

Most chess tools focus on *your* game — your rating, your openings, your blunders.
ChessLab zooms out. It analyzes how the chess world as a whole plays and evolves:
which openings are rising or dying, where blunders happen by rating bracket, what
the global chess meta looks like this month. The player who wants to improve can
use ChessLab to find out what works at their level. The chess enthusiast can use
it to watch the game's meta shift in real time.

---

## Target Users

| User | Need |
|---|---|
| Improving club players (1000–2000) | "What should I play at my rating?" |
| Chess coaches | Opening trend data, win-rate benchmarks by level |
| Content creators (chess TikTok/YouTube) | Visual opening trend charts for content |
| Chess enthusiasts | Curiosity — how is chess evolving? |
| Titled players / theory buffs | Deep dive into top-level opening trends |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 5 + Django REST Framework |
| Task Queue | Celery + Redis |
| Database | PostgreSQL 16 + TimescaleDB |
| Frontend | Next.js 14 (App Router) |
| Styling | Tailwind CSS |
| Charts | Recharts + D3.js |
| Container | Docker + Docker Compose |
| Deployment | GCP VM + Nginx |

---

## Data Sources

### Primary — Lichess Database (Monthly PGN dumps)
Free bulk download of all rated Lichess games, updated monthly.
`https://database.lichess.org/` — compressed PGN files, one per month.

Use these for: bulk statistical aggregation, opening frequency counts,
blunder heatmap data, time-control breakdowns.

**Important:** These are large files. A single month = 3–5GB compressed,
30–50GB uncompressed. Strategy: download, process in streaming fashion
(never fully decompress to disk), extract aggregates into DB, discard raw PGN.

Use `python-chess` library for PGN parsing.

### Secondary — Lichess API (Live queries)
```
Base URL: https://lichess.org
Opening Explorer: https://explorer.lichess.org   ← DIFFERENT HOST

# Opening Explorer (requires authentication from recent API changes)
GET https://explorer.lichess.org/lichess
  ?play=e2e4,e7e5,g1f3          # moves played so far (UCI format)
  &speeds=blitz,rapid           # filter by time control
  &ratings=1600,1800,2000       # filter by rating bracket
  &since=2023-01                # month filter
  &until=2024-12

# Response includes: white wins, draws, black wins, top moves with stats
# Plus: history endpoint for popularity over time
GET https://explorer.lichess.org/lichess/history
  ?play=e2e4
  &speeds=blitz

# Player games (rate-limited, use sparingly)
GET https://lichess.org/api/user/{username}/activity
GET https://lichess.org/api/user/{username}

# Live "TV" — what's being played right now
GET https://lichess.org/api/tv/channels
```

**Authentication:** Opening Explorer now requires a Lichess OAuth token
(free, register at lichess.org). A single server-side token is sufficient.

### Tertiary — Lichess Puzzle Database
Free download from `https://database.lichess.org/#puzzles`
Public domain. Contains: position FEN, moves, rating, themes, popularity.
Use for: blunder pattern analysis (puzzles are curated blunders/tactics).

---

## Core Features

### 1. Opening Explorer (Hero Feature)
Search any opening by name or by entering moves. See:
- Win rate by color (white/draw/black) as a horizontal bar
- Popularity trend over last 24 months (line chart)
- Win rate by rating bracket (1200 / 1600 / 2000 / 2500+)
- Top 5 most popular continuations from this position
- Which titled players favor this opening

**Key insight:** Win rates change significantly by rating bracket.
The London System is deadly at 1200, less effective at 2400. This is
information Chess.com hides behind its "Insights" paywall.

### 2. Opening Trend Heatmap
A grid visualization showing how opening popularity has shifted over time.
Rows = openings (top 30 by volume), columns = time periods (months/years).
Color = popularity change (green = rising, red = declining, white = stable).

Immediately shows at a glance: London System exploded 2019–2022. Queen's Gambit
Declined surged after The Queen's Gambit Netflix show. King's Gambit is making
a comeback among titled players.

**Preset views:**
- "What's trending this month" (sort by biggest recent change)
- "Classic openings over 10 years" (show long-term arc)
- By time control: blitz vs rapid vs classical behave differently

### 3. Player Rating Trajectory
Enter any Lichess username → see rating history across all game modes.

**Components:**
- Multi-line chart: bullet / blitz / rapid / classical ratings over time
- Annotate with tournament performance peaks
- "Consistency score": how much does rating fluctuate?
- Recent performance: last 30 days win/loss/draw breakdown

### 4. Blunder Heatmap
Across millions of games, where on the board do blunders occur most often?

**Data source:** Lichess puzzle database — puzzles are extracted from games
where a player blundered (played a losing move from a winning position).

**Visualization:**
- 8×8 chessboard grid
- Each square colored by "how often is a piece on this square when a blunder
  occurs" — hotter = more blunders happen involving this square
- Filter by: rating bracket, game phase (opening/middlegame/endgame), piece type
- Shows: d4/e5 squares are blunder hotspots in the middlegame. King safety
  blunders cluster around g7/h7 for black.

### 5. World Chess Pulse (Live Dashboard)
Real-time view of what's happening on Lichess right now.

**Components:**
- Games being played per minute (refreshed every 60s via Lichess TV API)
- Top openings being played in the last hour (from Opening Explorer recent data)
- Most popular time controls right now
- "Rating distribution" of active players: live histogram

### 6. Rating Bracket Meta
"What works at MY level?" — pick a rating bracket, see the full meta:
- Top 10 openings by win rate as White at this rating
- Top 10 openings by win rate as Black at this rating
- Most common opening — not most effective, just what everyone plays
- Biggest gap: openings that are popular but underperform (traps to avoid)
- Hidden gems: openings with high win rate but low adoption

### 7. Opening vs Opening Match-up Table
For any opening choice as White, see how it performs against common Black responses.
E.g., "As White playing 1.e4, which response from Black gives me the most trouble?"

---

## Database Models

### Opening
```
id, eco_code (e.g. "E60"), name ("King's Indian Defense"),
variation (e.g. "Classical Variation"),
pgn_moves (text, e.g. "1. d4 Nf6 2. c4 g6"),
uci_moves (text, e.g. "d2d4 g8f6 c2c4 g7g6"),
first_move (e.g. "e4" | "d4" | "c4" | "other"),
is_indexed (bool — has been analyzed in our DB)
```

### OpeningSnapshot (TimescaleDB hypertable on month)
```
id, opening FK, month (date — always 1st of month),
time_control (BULLET | BLITZ | RAPID | CLASSICAL | ALL),
rating_bracket (1200 | 1600 | 2000 | 2500 | ALL),
white_wins (int), draws (int), black_wins (int),
total_games (int),
white_win_rate (float),  # computed: white_wins / total_games
```

### BlunderSquare (precomputed, rebuilt monthly from puzzle data)
```
id, square (a1–h8), piece_type (P|N|B|R|Q|K|ALL),
game_phase (OPENING | MIDDLEGAME | ENDGAME | ALL),
rating_bracket (1200 | 1600 | 2000 | 2500 | ALL),
blunder_count (int), total_games_context (int),
blunder_rate (float)
```

### PlayerProfile (cached on lookup)
```
id, lichess_username, fetched_at,
bullet_rating, blitz_rating, rapid_rating, classical_rating,
total_games, win_rate, country, title (nullable),
rating_history (JSONField)   # {"bullet": [[ts, rating], ...], ...}
```

### ChessPulseSnapshot (TimescaleDB, taken hourly)
```
id, captured_at,
games_per_minute (int),
top_openings (JSONField),   # [{eco, name, count}]
time_control_breakdown (JSONField),
rating_distribution (JSONField)
```

---

## Ingestion Architecture

### Strategy: Two-Tier
1. **Lichess API** for live Opening Explorer data → OpeningSnapshot rows
2. **Monthly PGN bulk download** for blunder heatmap and deep aggregate stats

### Tier 1 — Opening Explorer Sync (Lichess API)
```
Monthly Celery task (1st of each month):
  For each opening in Opening table (top 200 by volume):
    For each time_control in [BLITZ, RAPID, CLASSICAL]:
      For each rating_bracket in [1200, 1600, 2000, 2500]:
        GET https://explorer.lichess.org/lichess
          ?play={opening.uci_moves}
          &speeds={time_control}
          &ratings={rating_bracket}
          &since={last_month}
          &until={last_month}
        → create OpeningSnapshot row
        time.sleep(0.5)  # respect rate limits
```

**Auth header required:**
```python
headers = {"Authorization": f"Bearer {settings.LICHESS_API_TOKEN}"}
```

Note: Opening Explorer endpoints use `explorer.lichess.org` NOT `lichess.org`.
This is a common mistake — it silently returns wrong data if you use the wrong host.

### Tier 2 — Monthly PGN Bulk Processing (Blunder Heatmap)
```python
# One-time + monthly update for blunder heatmap data
# Uses Lichess puzzle database (public domain) not the full game PGN
# Much smaller: ~500MB compressed vs 3-5GB for full game files

def process_puzzle_database(filepath: str):
    """
    Parse puzzle CSV (from database.lichess.org/#puzzles):
    PuzzleId, FEN, Moves, Rating, RatingDeviation, Popularity, NbPlays, Themes, GameUrl, OpeningTags
    Extract: blunder square = piece that moves in the winning first move
    Aggregate into BlunderSquare counts per rating/phase/piece
    """
    import chess
    import chess.pgn
    import io

    with open(filepath) as f:
        reader = csv.DictReader(f)
        for row in reader:
            board = chess.Board(row['FEN'])
            move = chess.Move.from_uci(row['Moves'].split()[0])
            from_square = move.from_square
            piece = board.piece_at(from_square)
            # count this square as a blunder context
            aggregate_blunder_square(from_square, piece, row['Rating'], row['Themes'])
```

### World Chess Pulse (Hourly Celery task)
```python
@shared_task
def capture_chess_pulse():
    """Snapshot the current state of Lichess every hour."""
    # TV channels = most watched live games
    tv = requests.get("https://lichess.org/api/tv/channels").json()
    # Opening Explorer for recent hour → top openings
    # Build ChessPulseSnapshot row
```

---

## DRF API Endpoints

```
# Opening Explorer
GET /api/openings/                           → list openings (search by name/ECO)
GET /api/openings/{id}/stats/                → win rates + trend data
GET /api/openings/{id}/history/              → popularity over time
GET /api/openings/search/?q={name_or_eco}    → search by name or ECO code
GET /api/openings/trending/                  → biggest movers this month

# Trend Heatmap
GET /api/trends/heatmap/                     → full grid: openings × months

# Rating Meta
GET /api/meta/?bracket={1200|1600|2000|2500}&color={white|black}
                                             → best openings at this rating

# Match-up Table
GET /api/openings/{id}/matchups/             → vs common Black responses

# Player
GET /api/players/{username}/                 → cached player profile + ratings
GET /api/players/{username}/trajectory/      → rating history time-series

# Blunder Heatmap
GET /api/blunders/heatmap/                  → 8×8 grid with blunder rates
  ?bracket={}&phase={}&piece={}

# World Chess Pulse
GET /api/pulse/                              → latest ChessPulseSnapshot
GET /api/pulse/history/                      → hourly snapshots last 24h
```

---

## Frontend Pages (Next.js App Router)

```
/                          → Home: opening search, trending openings, pulse sidebar
/opening/[eco]             → Opening detail: win rates, trends, bracket breakdown
/trends                    → Opening Trend Heatmap
/meta                      → Rating Bracket Meta ("what works at my level")
/player/[username]         → Player rating trajectory
/blunders                  → Blunder Heatmap explorer
/pulse                     → World Chess Pulse live dashboard
```

### Opening Detail Page Layout
```
┌─────────────────────────────────────────────┐
│  Sicilian Defense: Najdorf Variation (B90)   │
│  ♟ 1.e4 c5 2.Nf3 d6 3.d4 cxd4 4.Nxd4 Nf6  │
├─────────────────────────────────────────────┤
│  Win rates:  White ████░ 35%  Draw ██ 26%   │
│              Black ████████ 39%             │
│  [at bracket: 1200 | 1600 | 2000 | 2500+]  │
├─────────────────────────────────────────────┤
│  POPULARITY TREND (24 months)               │
│  [Recharts line chart]                      │
├────────────────────┬────────────────────────┤
│  TOP CONTINUATIONS │  TOP PLAYERS            │
│  1. Be2  ████ 42%  │  Firouzja: 87 games    │
│  2. Bg5  ███  31%  │  Nepo: 64 games        │
└────────────────────┴────────────────────────┘
```

---

## Design System — "Board"

**Philosophy:** Clean, precise, slightly academic. Feels like an analytical
tool, not a game. Black and cream of a chessboard as the palette backbone.
High contrast — charts must be readable on any screen.

**Color Palette**
```
--board-cream:     #F0D9B5    (page background — classic light square color)
--board-dark:      #B58863    (accent surface — classic dark square color)
--surface:         #FEFCF8    (card background, near-white)
--surface-muted:   #F5EFE0    (secondary panels)
--border:          #DDD0B8

--white-win:       #4A9E4A    (white wins — green)
--draw-neutral:    #A89060    (draws — board brown)
--black-win:       #C0392B    (black wins — red)

--trend-up:        #2196F3    (rising openings)
--trend-down:      #FF5722    (declining openings)
--trend-stable:    #9E9E9E

--blunder-hot:     #C0392B    (high blunder squares)
--blunder-cool:    #F5EFE0    (low blunder squares)

--text-primary:    #1A1008
--text-secondary:  #6B5B40
--text-muted:      #9A8A70
```

**Typography**
- Move notation / ECO codes: `DM Mono`
- Headlines: `Inter` 600–700
- Body: `Inter` 400

**Chess Board Rendering:**
For blunder heatmap, render the actual 8×8 board using SVG squares,
colored by blunder rate using `d3.scaleSequential(d3.interpolateOrRd)`.
Use chess piece Unicode characters (♟♞♝♜♛♚ / ♙♘♗♖♕♔) for piece labels.

**Signature Element:** The Opening Trend Heatmap — a grid of colored cells
where each cell's hue encodes popularity change direction and intensity.
Green rising, red declining, animated transition between months.

---

## Phase Plan

### Phase 1 — Foundation + Opening Explorer (Week 1–2)
- [ ] Django project, all models, TimescaleDB for OpeningSnapshot
- [ ] Seed Opening table with top 500 openings (ECO A00–E99 reference data,
      available as public datasets on GitHub)
- [ ] Lichess API token setup (free, register at lichess.org)
- [ ] Opening Explorer sync task — fetch win rates for top 200 openings
- [ ] Opening list/search/detail/history DRF endpoints
- [ ] Frontend: Opening search + Opening detail page

### Phase 2 — Trend Heatmap + Rating Meta (Week 3–4)
- [ ] Opening Trend Heatmap endpoint (openings × months grid)
- [ ] Trend heatmap frontend (D3 grid)
- [ ] Rating Bracket Meta endpoint + page

### Phase 3 — Blunder Heatmap (Week 5)
- [ ] Download Lichess puzzle database CSV
- [ ] Puzzle processing script → BlunderSquare aggregation
- [ ] Blunder heatmap endpoint
- [ ] 8×8 SVG board heatmap frontend component

### Phase 4 — Player + Pulse (Week 6)
- [ ] Player profile endpoint (proxy to Lichess API with caching)
- [ ] Rating trajectory chart component
- [ ] World Chess Pulse hourly task
- [ ] Pulse live dashboard page

### Phase 5 — Polish
- [ ] Mobile responsive pass (boards are tricky on small screens)
- [ ] Opening match-up table feature
- [ ] SEO: per-opening metadata
- [ ] About page

---

## Key Decisions (Do Not Change)

- **Opening Explorer uses `explorer.lichess.org` NOT `lichess.org`** — different
  host, easy to get wrong, silently fails or returns wrong data
- **Authentication required for Opening Explorer** — store Lichess API token
  in env, never hardcode, never expose to frontend
- **PGN bulk files are processed streaming, never fully decompressed** — files
  are 30–50GB uncompressed; use `python-chess` streaming PGN reader
- **Puzzle database for blunder heatmap** — much smaller than full PGN,
  public domain, already curated
- **OpeningSnapshot is the core analytical table** — everything else derives
  from it
- **Player profiles are cached** — never query Lichess API live per request
  (rate limits); cache for 24h, refresh in background

---

## Definition of Done (Phase 1–2)

- [ ] Opening table seeded with 500 ECO openings
- [ ] Lichess API token configured, Opening Explorer sync runs successfully
- [ ] `OpeningSnapshot` rows populated for top 100 openings, all brackets
- [ ] `/api/openings/search/?q=sicilian` returns correct results
- [ ] `/api/openings/{id}/history/` returns 24-month trend data
- [ ] Opening detail page renders: win rate bars, popularity chart, bracket tabs
- [ ] Trend heatmap renders with real data (even if only 3 months initial data)
- [ ] Rating meta page shows top openings for "1600 blitz as White"
- [ ] `docker-compose up` works cleanly from fresh clone
