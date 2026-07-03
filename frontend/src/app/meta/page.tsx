"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { BracketSelector } from "@/components/ui/BracketSelector";
import { ECOBadge } from "@/components/ui/ECOBadge";

interface MetaEntry {
  opening: { id: number; eco_code: string; name: string; variation: string };
  win_rate: number;
  total_games: number;
}

function Table({ title, rows, metric }: { title: string; rows: MetaEntry[]; metric: "win_rate" | "total_games" }) {
  return (
    <div className="card p-5">
      <h2 className="mb-3 text-sm font-semibold text-text-secondary">{title}</h2>
      {rows.length === 0 ? (
        <p className="text-sm text-text-muted">No data.</p>
      ) : (
        <ol className="space-y-1">
          {rows.map((r, i) => (
            <li key={r.opening.id} className="flex items-center justify-between">
              <Link
                href={`/opening/${r.opening.id}`}
                className="flex items-center gap-2 hover:underline"
              >
                <span className="w-5 text-right text-xs text-text-muted">{i + 1}</span>
                <ECOBadge code={r.opening.eco_code} />
                <span className="text-sm">{r.opening.name}</span>
              </Link>
              <span className="font-mono-eco text-xs text-text-secondary">
                {metric === "win_rate"
                  ? `${r.win_rate}%`
                  : r.total_games.toLocaleString()}
              </span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

export default function MetaPage() {
  const [bracket, setBracket] = useState(1600);
  const [color, setColor] = useState<"white" | "black">("white");
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.meta(bracket, color, "BLITZ").then(setData).catch(() => setData(null));
  }, [bracket, color]);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Rating Bracket Meta</h1>
        <p className="text-text-secondary">What works at your level (blitz).</p>
      </div>

      <div className="flex flex-wrap items-center gap-4">
        <BracketSelector value={bracket} onChange={setBracket} />
        <div className="inline-flex overflow-hidden rounded-lg border border-line">
          {(["white", "black"] as const).map((c) => (
            <button
              key={c}
              onClick={() => setColor(c)}
              className={`px-3 py-1.5 text-sm font-medium capitalize ${
                color === c
                  ? "bg-board-dark text-white"
                  : "bg-surface text-text-secondary hover:bg-surface-muted"
              }`}
            >
              As {c}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Table
          title={`Top by win rate as ${color}`}
          rows={data?.top_by_win_rate ?? []}
          metric="win_rate"
        />
        <Table
          title="Most common (what everyone plays)"
          rows={data?.most_common ?? []}
          metric="total_games"
        />
      </div>
    </div>
  );
}
