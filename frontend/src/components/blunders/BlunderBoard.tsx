"use client";

import * as d3 from "d3";
import { BlunderSquare } from "@/lib/api";

const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
const SIZE = 56;

// 8×8 SVG board. Each square colored by blunder_rate via interpolateOrRd.
// a1 at bottom-left (standard orientation): rank 8 at top, files a–h left→right.
export function BlunderBoard({
  squares,
}: {
  squares: Record<string, BlunderSquare>;
}) {
  const rates = Object.values(squares).map((s) => s.blunder_rate);
  const max = rates.length ? Math.max(...rates) : 1;
  const color = d3.scaleSequential(d3.interpolateOrRd).domain([0, max || 1]);

  const cells = [];
  for (let row = 0; row < 8; row++) {
    const rank = 8 - row; // top row is rank 8
    for (let col = 0; col < 8; col++) {
      const name = `${FILES[col]}${rank}`;
      const data = squares[name];
      const rate = data?.blunder_rate ?? 0;
      cells.push(
        <g key={name} transform={`translate(${col * SIZE}, ${row * SIZE})`}>
          <rect
            width={SIZE}
            height={SIZE}
            fill={data ? (color(rate) as string) : "var(--blunder-cool)"}
            stroke="#DDD0B8"
          >
            <title>
              {name}: {(rate * 100).toFixed(2)}% ({data?.blunder_count ?? 0} blunders)
            </title>
          </rect>
          <text
            x={4}
            y={12}
            fontSize={9}
            className="font-mono-eco"
            fill={rate > max * 0.6 ? "#fff" : "#6B5B40"}
          >
            {name}
          </text>
          {data && rate > 0 && (
            <text
              x={SIZE / 2}
              y={SIZE / 2 + 4}
              fontSize={11}
              textAnchor="middle"
              fill={rate > max * 0.6 ? "#fff" : "#1A1008"}
            >
              {(rate * 100).toFixed(1)}
            </text>
          )}
        </g>
      );
    }
  }

  return (
    <svg
      width={SIZE * 8}
      height={SIZE * 8}
      viewBox={`0 0 ${SIZE * 8} ${SIZE * 8}`}
      className="max-w-full rounded-lg border border-line"
    >
      {cells}
    </svg>
  );
}
