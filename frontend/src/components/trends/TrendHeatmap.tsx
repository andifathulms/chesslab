"use client";

import * as d3 from "d3";
import { useRouter } from "next/navigation";
import { TrendRow } from "@/lib/api";

// D3 diverging color scale for month-over-month % change.
// Negative = declining (red), 0 = stable (yellow), positive = rising (green).
const color = d3.scaleDiverging(d3.interpolateRdYlGn).domain([-50, 0, 50]);

export function TrendHeatmap({
  months,
  rows,
}: {
  months: string[];
  rows: TrendRow[];
}) {
  const router = useRouter();
  if (!rows.length) {
    return (
      <p className="text-sm text-text-muted">
        No trend data yet — run the Opening Explorer sync to populate snapshots.
      </p>
    );
  }
  return (
    <div className="overflow-x-auto">
      <table className="border-separate border-spacing-0.5">
        <thead>
          <tr>
            <th className="sticky left-0 bg-board-cream px-2 text-left text-xs font-semibold text-text-secondary">
              Opening
            </th>
            {months.map((m) => (
              <th
                key={m}
                className="px-1 text-center text-[10px] font-medium text-text-muted"
              >
                {m.slice(2)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.opening.id}>
              <td
                className="sticky left-0 cursor-pointer whitespace-nowrap bg-board-cream px-2 text-xs hover:underline"
                onClick={() => router.push(`/opening/${row.opening.id}`)}
              >
                <span className="font-mono-eco text-text-secondary">
                  {row.opening.eco_code}
                </span>{" "}
                {row.opening.name}
              </td>
              {months.map((m) => {
                const cell = row.cells.find((c) => c.month === m);
                const v = cell?.pct_change;
                const bg =
                  v == null ? "var(--surface-muted)" : (color(v) as string);
                return (
                  <td
                    key={m}
                    title={
                      cell
                        ? `${row.opening.name} · ${m} · ${
                            v == null ? "n/a" : v + "%"
                          }`
                        : ""
                    }
                    className="h-7 w-7 cursor-pointer rounded-sm"
                    style={{ background: bg }}
                    onClick={() => router.push(`/opening/${row.opening.id}`)}
                  />
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mt-4 flex items-center gap-3 text-xs text-text-muted">
        <span>Declining</span>
        <div
          className="h-3 w-40 rounded"
          style={{
            background:
              "linear-gradient(to right, #d73027, #fee08b, #1a9850)",
          }}
        />
        <span>Rising</span>
      </div>
    </div>
  );
}
