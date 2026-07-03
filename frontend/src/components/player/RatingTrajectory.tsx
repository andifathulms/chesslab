"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PlayerProfile } from "@/lib/api";

const MODES = [
  { key: "bullet", color: "#FF5722" },
  { key: "blitz", color: "#2196F3" },
  { key: "rapid", color: "#4A9E4A" },
  { key: "classical", color: "#B58863" },
];

// Lichess rating-history points are [year, month(0-idx), day, rating].
function toSeries(points: [number, number, number, number][]) {
  return points.map(([y, m, d, rating]) => ({
    ts: Date.UTC(y, m, d),
    rating,
  }));
}

export function RatingTrajectory({
  history,
}: {
  history: PlayerProfile["rating_history"];
}) {
  // Merge all modes onto a shared timestamp axis.
  const byTs: Record<number, any> = {};
  for (const { key } of MODES) {
    const pts = history[key];
    if (!pts) continue;
    for (const p of toSeries(pts)) {
      byTs[p.ts] = byTs[p.ts] || { ts: p.ts };
      byTs[p.ts][key] = p.rating;
    }
  }
  const data = Object.values(byTs).sort((a: any, b: any) => a.ts - b.ts);
  if (!data.length) {
    return <p className="text-sm text-text-muted">No rating history available.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: -8 }}>
        <CartesianGrid stroke="#DDD0B8" strokeDasharray="3 3" />
        <XAxis
          dataKey="ts"
          type="number"
          domain={["dataMin", "dataMax"]}
          tickFormatter={(ts) => new Date(ts).getFullYear().toString()}
          tick={{ fontSize: 11, fill: "#6B5B40" }}
        />
        <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11, fill: "#6B5B40" }} />
        <Tooltip
          labelFormatter={(ts) => new Date(ts).toLocaleDateString()}
          contentStyle={{ fontSize: 12, borderColor: "#DDD0B8" }}
        />
        <Legend />
        {MODES.map((m) => (
          <Line
            key={m.key}
            type="monotone"
            dataKey={m.key}
            stroke={m.color}
            strokeWidth={2}
            dot={false}
            connectNulls
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
