"use client";

import { useEffect, useState } from "react";
import { api, BlunderSquare } from "@/lib/api";
import { BlunderBoard } from "@/components/blunders/BlunderBoard";
import { BlunderFilters } from "@/components/blunders/BlunderFilters";

export default function BlundersPage() {
  const [bracket, setBracket] = useState(0);
  const [phase, setPhase] = useState("ALL");
  const [piece, setPiece] = useState("ALL");
  const [squares, setSquares] = useState<Record<string, BlunderSquare>>({});
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    setLoaded(false);
    api
      .blunders(bracket, phase, piece)
      .then((d) => setSquares(d.squares))
      .catch(() => setSquares({}))
      .finally(() => setLoaded(true));
  }, [bracket, phase, piece]);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Blunder Heatmap</h1>
        <p className="text-text-secondary">
          Where on the board do blunders originate? Hotter = more blunders involve
          this square. Data from the Lichess puzzle database.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-[1fr_auto]">
        <div className="card p-5">
          {!loaded ? (
            <p className="text-sm text-text-muted">Loading…</p>
          ) : Object.keys(squares).length === 0 ? (
            <p className="text-sm text-text-muted">
              No blunder data yet — run{" "}
              <code className="font-mono-eco">process_puzzles</code>.
            </p>
          ) : (
            <BlunderBoard squares={squares} />
          )}
        </div>
        <div className="card h-fit p-5">
          <BlunderFilters
            bracket={bracket}
            phase={phase}
            piece={piece}
            onBracket={setBracket}
            onPhase={setPhase}
            onPiece={setPiece}
          />
        </div>
      </div>
    </div>
  );
}
