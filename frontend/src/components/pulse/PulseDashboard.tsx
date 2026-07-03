"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PulseSnapshot } from "@/lib/api";

export function PulseDashboard({ pulse }: { pulse: PulseSnapshot }) {
  const dist = Object.entries(pulse.rating_distribution)
    .map(([bucket, count]) => ({ bucket, count }))
    .sort((a, b) => Number(a.bucket) - Number(b.bucket));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
        <div className="card p-4">
          <div className="font-mono-eco text-3xl font-medium text-text-primary">
            {pulse.games_per_minute}
          </div>
          <div className="text-sm text-text-muted">Featured games / channels</div>
        </div>
        <div className="card p-4">
          <div className="font-mono-eco text-3xl font-medium text-text-primary">
            {Object.keys(pulse.time_control_breakdown).length}
          </div>
          <div className="text-sm text-text-muted">Active time controls</div>
        </div>
        <div className="card p-4">
          <div className="text-sm text-text-muted">Captured</div>
          <div className="text-sm text-text-secondary">
            {new Date(pulse.captured_at).toLocaleString()}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h2 className="mb-3 text-sm font-semibold text-text-secondary">
          Live rating distribution
        </h2>
        {dist.length ? (
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={dist}>
              <CartesianGrid stroke="#DDD0B8" strokeDasharray="3 3" />
              <XAxis dataKey="bucket" tick={{ fontSize: 11, fill: "#6B5B40" }} />
              <YAxis tick={{ fontSize: 11, fill: "#6B5B40" }} />
              <Tooltip contentStyle={{ fontSize: 12, borderColor: "#DDD0B8" }} />
              <Bar dataKey="count" fill="var(--trend-up)" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-sm text-text-muted">No distribution data.</p>
        )}
      </div>

      {pulse.top_openings.length > 0 && (
        <div className="card p-5">
          <h2 className="mb-3 text-sm font-semibold text-text-secondary">
            Top openings right now
          </h2>
          <ul className="space-y-1">
            {pulse.top_openings.map((o) => (
              <li key={o.eco} className="flex justify-between text-sm">
                <span>
                  <span className="font-mono-eco text-text-secondary">{o.eco}</span>{" "}
                  {o.name}
                </span>
                <span className="text-text-muted">{o.count}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
