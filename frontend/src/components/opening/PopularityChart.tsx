"use client";

import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { HistoryPoint } from "@/lib/api";

// 24-month popularity (total games per month) — Recharts line chart.
export function PopularityChart({ history }: { history: HistoryPoint[] }) {
  if (!history.length) {
    return <p className="text-sm text-text-muted">No trend data yet.</p>;
  }
  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={history} margin={{ top: 8, right: 12, bottom: 0, left: -8 }}>
        <CartesianGrid stroke="#DDD0B8" strokeDasharray="3 3" />
        <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#6B5B40" }} />
        <YAxis tick={{ fontSize: 11, fill: "#6B5B40" }} />
        <Tooltip
          formatter={(v: number) => [v.toLocaleString(), "Games"]}
          contentStyle={{ fontSize: 12, borderColor: "#DDD0B8" }}
        />
        <Line
          type="monotone"
          dataKey="total"
          stroke="var(--trend-up)"
          strokeWidth={2}
          dot={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}
