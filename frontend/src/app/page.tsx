"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, Opening } from "@/lib/api";
import { OpeningSearch } from "@/components/opening/OpeningSearch";
import { ECOBadge } from "@/components/ui/ECOBadge";

type Mover = Opening & { pct_change: number; total_games: number };

export default function HomePage() {
  const [trending, setTrending] = useState<Mover[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    api
      .trending()
      .then(setTrending)
      .catch(() => setTrending([]))
      .finally(() => setLoaded(true));
  }, []);

  return (
    <div className="space-y-10">
      <section className="pt-6 text-center">
        <h1 className="text-4xl font-bold text-text-primary">
          The chess meta, zoomed out.
        </h1>
        <p className="mx-auto mt-3 max-w-2xl text-text-secondary">
          How openings trend over time, what works at each rating bracket, and
          where players blunder most — powered by Lichess open data.
        </p>
        <div className="mx-auto mt-6 max-w-2xl">
          <OpeningSearch />
        </div>
      </section>

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-text-primary">
            Trending this month
          </h2>
          <Link href="/trends" className="text-sm text-trend-up hover:underline">
            View full heatmap →
          </Link>
        </div>
        {!loaded ? (
          <p className="text-sm text-text-muted">Loading…</p>
        ) : trending.length === 0 ? (
          <p className="text-sm text-text-muted">
            No trend data yet. Run the Opening Explorer sync to populate snapshots.
          </p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {trending.slice(0, 9).map((o) => (
              <Link
                key={o.id}
                href={`/opening/${o.id}`}
                className="card flex items-center justify-between p-4 hover:border-board-dark"
              >
                <span className="flex items-center gap-2">
                  <ECOBadge code={o.eco_code} />
                  <span className="text-sm">
                    {o.name}
                    {o.variation ? `: ${o.variation}` : ""}
                  </span>
                </span>
                <span
                  className={`font-mono-eco text-sm ${
                    o.pct_change >= 0 ? "text-win-white" : "text-trend-down"
                  }`}
                >
                  {o.pct_change >= 0 ? "+" : ""}
                  {o.pct_change}%
                </span>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
