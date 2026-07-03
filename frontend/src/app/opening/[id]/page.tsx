"use client";

import { useEffect, useMemo, useState } from "react";
import { api, HistoryPoint, OpeningDetail, Opening, WinRate } from "@/lib/api";
import { ECOBadge } from "@/components/ui/ECOBadge";
import { MoveNotation } from "@/components/ui/MoveNotation";
import { BracketSelector } from "@/components/ui/BracketSelector";
import { WinRateBar } from "@/components/ui/WinRateBar";
import { PopularityChart } from "@/components/opening/PopularityChart";
import { ContinuationsList } from "@/components/opening/ContinuationsList";

export default function OpeningDetailPage({
  params,
}: {
  params: { id: string };
}) {
  const [opening, setOpening] = useState<OpeningDetail | null>(null);
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [matchups, setMatchups] = useState<(Opening & { latest: WinRate | null })[]>(
    []
  );
  const [bracket, setBracket] = useState(1600);
  const [error, setError] = useState(false);

  useEffect(() => {
    Promise.all([
      api.getOpening(params.id),
      api.openingHistory(params.id),
      api.matchups(params.id),
    ])
      .then(([o, h, m]) => {
        setOpening(o);
        setHistory(h.history);
        setMatchups(m);
      })
      .catch(() => setError(true));
  }, [params.id]);

  // Aggregate the selected bracket's snapshots (across time controls) for the bar.
  const bracketTotals = useMemo(() => {
    if (!opening) return null;
    const rows = opening.latest_snapshots.filter(
      (s) => s.rating_bracket === bracket
    );
    if (!rows.length) return null;
    // Use the most recent month present for this bracket.
    const latestMonth = rows.reduce(
      (m, r) => (r.month > m ? r.month : m),
      rows[0].month
    );
    const chosen = rows.filter((r) => r.month === latestMonth);
    return chosen.reduce(
      (acc, r) => ({
        white: acc.white + r.white_wins,
        draws: acc.draws + r.draws,
        black: acc.black + r.black_wins,
        total: acc.total + r.total_games,
      }),
      { white: 0, draws: 0, black: 0, total: 0 }
    );
  }, [opening, bracket]);

  if (error) return <p className="text-text-muted">Opening not found.</p>;
  if (!opening) return <p className="text-text-muted">Loading…</p>;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-3">
          <ECOBadge code={opening.eco_code} />
          <h1 className="text-2xl font-bold text-text-primary">
            {opening.name}
            {opening.variation ? `: ${opening.variation}` : ""}
          </h1>
        </div>
        <div className="mt-1">
          <MoveNotation pgn={opening.pgn_moves} />
        </div>
      </div>

      <div className="card p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-text-secondary">
            Win rates by color
          </h2>
          <BracketSelector value={bracket} onChange={setBracket} />
        </div>
        {bracketTotals ? (
          <WinRateBar
            whiteWins={bracketTotals.white}
            draws={bracketTotals.draws}
            blackWins={bracketTotals.black}
            total={bracketTotals.total}
          />
        ) : (
          <p className="text-sm text-text-muted">
            No snapshot data at bracket {bracket} yet.
          </p>
        )}
      </div>

      <div className="card p-5">
        <h2 className="mb-3 text-sm font-semibold text-text-secondary">
          Popularity trend
        </h2>
        <PopularityChart history={history} />
      </div>

      <div className="card p-5">
        <h2 className="mb-3 text-sm font-semibold text-text-secondary">
          Related lines
        </h2>
        <ContinuationsList items={matchups} />
      </div>
    </div>
  );
}
