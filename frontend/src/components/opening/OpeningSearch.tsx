"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, Opening } from "@/lib/api";
import { ECOBadge } from "@/components/ui/ECOBadge";

export function OpeningSearch() {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Opening[]>([]);
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const timer = useRef<ReturnType<typeof setTimeout>>();

  useEffect(() => {
    if (!q.trim()) {
      setResults([]);
      return;
    }
    clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      try {
        const data = await api.searchOpenings(q);
        setResults(data.results);
        setOpen(true);
      } catch {
        setResults([]);
      }
    }, 250);
    return () => clearTimeout(timer.current);
  }, [q]);

  return (
    <div className="relative w-full">
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        onFocus={() => results.length && setOpen(true)}
        placeholder="Search openings by name or ECO code (e.g. Sicilian, B90)…"
        className="w-full rounded-lg border border-line bg-surface px-4 py-3 text-text-primary outline-none focus:border-board-dark"
      />
      {open && results.length > 0 && (
        <ul className="absolute z-10 mt-1 max-h-80 w-full overflow-auto rounded-lg border border-line bg-surface shadow-lg">
          {results.map((o) => (
            <li key={o.id}>
              <button
                onClick={() => {
                  setOpen(false);
                  router.push(`/opening/${o.id}`);
                }}
                className="flex w-full items-center gap-2 px-3 py-2 text-left hover:bg-surface-muted"
              >
                <ECOBadge code={o.eco_code} />
                <span className="text-sm text-text-primary">
                  {o.name}
                  {o.variation ? `: ${o.variation}` : ""}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
