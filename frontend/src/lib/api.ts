// Typed client for the ChessLab DRF API.

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Opening {
  id: number;
  eco_code: string;
  name: string;
  variation: string;
  pgn_moves: string;
  uci_moves: string;
  first_move: string;
  is_indexed: boolean;
}

export interface WinRate {
  id: number;
  month: string;
  time_control: string;
  rating_bracket: number;
  white_wins: number;
  draws: number;
  black_wins: number;
  total_games: number;
  white_pct: number | null;
  draw_pct: number | null;
  black_pct: number | null;
}

export interface OpeningDetail extends Opening {
  latest_snapshots: WinRate[];
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface HistoryPoint {
  month: string;
  white: number;
  draws: number;
  black: number;
  total: number;
}

export interface TrendRow {
  opening: { id: number; eco_code: string; name: string; variation: string };
  volume: number;
  cells: { month: string; total: number | null; pct_change: number | null }[];
}

export interface BlunderSquare {
  square: string;
  piece_type: string;
  game_phase: string;
  rating_bracket: number;
  blunder_count: number;
  total_games_context: number;
  blunder_rate: number;
}

export interface PlayerProfile {
  lichess_username: string;
  fetched_at: string;
  bullet_rating: number | null;
  blitz_rating: number | null;
  rapid_rating: number | null;
  classical_rating: number | null;
  total_games: number;
  win_rate: number | null;
  country: string;
  title: string;
  rating_history: Record<string, [number, number, number, number][]>;
}

export interface PulseSnapshot {
  captured_at: string;
  games_per_minute: number;
  top_openings: { eco: string; name: string; count: number }[];
  time_control_breakdown: Record<string, number>;
  rating_distribution: Record<string, number>;
}

async function get<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}/api${path}`, {
    // Public read-only data; revalidate every 5 minutes.
    next: { revalidate: 300 },
    ...opts,
  });
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  searchOpenings: (q: string) =>
    get<Paginated<Opening>>(`/openings/search/?q=${encodeURIComponent(q)}`),
  listOpenings: () => get<Paginated<Opening>>(`/openings/?indexed=true`),
  getOpening: (id: number | string) => get<OpeningDetail>(`/openings/${id}/`),
  openingStats: (id: number | string, bracket?: number, tc?: string) => {
    const p = new URLSearchParams();
    if (bracket != null) p.set("bracket", String(bracket));
    if (tc) p.set("tc", tc);
    return get<WinRate[]>(`/openings/${id}/stats/?${p}`);
  },
  openingHistory: (id: number | string, tc?: string) =>
    get<{ opening: Opening; history: HistoryPoint[] }>(
      `/openings/${id}/history/${tc ? `?tc=${tc}` : ""}`
    ),
  trending: () => get<(Opening & { pct_change: number; total_games: number })[]>(
    `/openings/trending/`
  ),
  matchups: (id: number | string) =>
    get<(Opening & { latest: WinRate | null })[]>(`/openings/${id}/matchups/`),
  trendHeatmap: (tc = "BLITZ", bracket = 1600) =>
    get<{ months: string[]; rows: TrendRow[] }>(
      `/trends/heatmap/?tc=${tc}&bracket=${bracket}`
    ),
  meta: (bracket = 1600, color = "white", tc = "BLITZ") =>
    get<any>(`/meta/?bracket=${bracket}&color=${color}&tc=${tc}`),
  blunders: (bracket = 0, phase = "ALL", piece = "ALL") =>
    get<{ squares: Record<string, BlunderSquare> }>(
      `/blunders/heatmap/?bracket=${bracket}&phase=${phase}&piece=${piece}`
    ),
  player: (username: string) =>
    get<PlayerProfile>(`/players/${encodeURIComponent(username)}/`),
  pulse: () => get<PulseSnapshot>(`/pulse/`),
  pulseHistory: () => get<PulseSnapshot[]>(`/pulse/history/`),
};
