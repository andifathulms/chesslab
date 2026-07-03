"use client";

import { useState } from "react";

interface Props {
  whiteWins: number;
  draws: number;
  blackWins: number;
  total: number;
}

// Horizontal 3-segment bar: white | draw | black.
// Labels under 5% are hidden (too narrow). Tooltip shows exact counts + pct.
export function WinRateBar({ whiteWins, draws, blackWins, total }: Props) {
  const [hover, setHover] = useState<string | null>(null);
  if (!total) {
    return <div className="text-sm text-text-muted">No data</div>;
  }
  const pct = (n: number) => (n / total) * 100;
  const segs = [
    { key: "White", n: whiteWins, color: "var(--white-win)" },
    { key: "Draw", n: draws, color: "var(--draw-neutral)" },
    { key: "Black", n: blackWins, color: "var(--black-win)" },
  ];

  return (
    <div>
      <div className="flex h-7 w-full overflow-hidden rounded-md">
        {segs.map((s) => {
          const p = pct(s.n);
          return (
            <div
              key={s.key}
              className="flex items-center justify-center text-xs font-medium text-white"
              style={{ width: `${p}%`, background: s.color }}
              onMouseEnter={() => setHover(s.key)}
              onMouseLeave={() => setHover(null)}
              title={`${s.key}: ${s.n.toLocaleString()} (${p.toFixed(1)}%)`}
            >
              {p >= 5 ? `${p.toFixed(0)}%` : ""}
            </div>
          );
        })}
      </div>
      <div className="mt-1 flex justify-between text-xs text-text-muted">
        <span>White {pct(whiteWins).toFixed(1)}%</span>
        <span>Draw {pct(draws).toFixed(1)}%</span>
        <span>Black {pct(blackWins).toFixed(1)}%</span>
      </div>
      {hover && (
        <div className="mt-1 text-xs text-text-secondary">
          {hover}:{" "}
          {segs.find((s) => s.key === hover)!.n.toLocaleString()} games ·{" "}
          {total.toLocaleString()} total
        </div>
      )}
    </div>
  );
}
