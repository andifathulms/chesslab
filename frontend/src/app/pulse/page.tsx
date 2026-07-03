"use client";

import { useEffect, useState } from "react";
import { api, PulseSnapshot } from "@/lib/api";
import { PulseDashboard } from "@/components/pulse/PulseDashboard";

export default function PulsePage() {
  const [pulse, setPulse] = useState<PulseSnapshot | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    function load() {
      api
        .pulse()
        .then((p) => {
          setPulse(p);
          setError(false);
        })
        .catch(() => setError(true));
    }
    load();
    // Refresh every 60s to keep the live dashboard current.
    const id = setInterval(load, 60_000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">World Chess Pulse</h1>
        <p className="text-text-secondary">
          A live snapshot of what&apos;s happening on Lichess, refreshed hourly.
        </p>
      </div>

      {error ? (
        <p className="text-sm text-text-muted">
          No pulse data yet — the hourly <code className="font-mono-eco">capture_chess_pulse</code>{" "}
          task hasn&apos;t run.
        </p>
      ) : !pulse ? (
        <p className="text-sm text-text-muted">Loading…</p>
      ) : (
        <PulseDashboard pulse={pulse} />
      )}
    </div>
  );
}
