"use client";

import { useEffect, useState } from "react";
import { api, TrendRow } from "@/lib/api";
import { TrendHeatmap } from "@/components/trends/TrendHeatmap";
import { BracketSelector } from "@/components/ui/BracketSelector";

const TCS = ["BLITZ", "RAPID", "CLASSICAL"];

export default function TrendsPage() {
  const [tc, setTc] = useState("BLITZ");
  const [bracket, setBracket] = useState(1600);
  const [months, setMonths] = useState<string[]>([]);
  const [rows, setRows] = useState<TrendRow[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    setLoaded(false);
    api
      .trendHeatmap(tc, bracket)
      .then((d) => {
        setMonths(d.months);
        setRows(d.rows);
      })
      .catch(() => {
        setMonths([]);
        setRows([]);
      })
      .finally(() => setLoaded(true));
  }, [tc, bracket]);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Opening Trend Heatmap</h1>
        <p className="text-text-secondary">
          Month-over-month change in popularity. Green rising, red declining.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-4">
        <div className="inline-flex overflow-hidden rounded-lg border border-line">
          {TCS.map((t) => (
            <button
              key={t}
              onClick={() => setTc(t)}
              className={`px-3 py-1.5 text-sm font-medium ${
                tc === t
                  ? "bg-board-dark text-white"
                  : "bg-surface text-text-secondary hover:bg-surface-muted"
              }`}
            >
              {t[0] + t.slice(1).toLowerCase()}
            </button>
          ))}
        </div>
        <BracketSelector value={bracket} onChange={setBracket} />
      </div>

      <div className="card p-5">
        {!loaded ? (
          <p className="text-sm text-text-muted">Loading…</p>
        ) : (
          <TrendHeatmap months={months} rows={rows} />
        )}
      </div>
    </div>
  );
}
