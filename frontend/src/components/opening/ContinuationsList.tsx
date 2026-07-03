import { Opening, WinRate } from "@/lib/api";
import { ECOBadge } from "@/components/ui/ECOBadge";
import Link from "next/link";

// Reuses matchup peers as "related lines" from this position.
export function ContinuationsList({
  items,
}: {
  items: (Opening & { latest: WinRate | null })[];
}) {
  if (!items.length) {
    return <p className="text-sm text-text-muted">No related lines indexed yet.</p>;
  }
  return (
    <ul className="space-y-2">
      {items.map((o) => {
        const wr = o.latest?.white_pct;
        return (
          <li key={o.id}>
            <Link
              href={`/opening/${o.id}`}
              className="flex items-center justify-between rounded-md px-2 py-1.5 hover:bg-surface-muted"
            >
              <span className="flex items-center gap-2">
                <ECOBadge code={o.eco_code} />
                <span className="text-sm">
                  {o.name}
                  {o.variation ? `: ${o.variation}` : ""}
                </span>
              </span>
              {wr != null && (
                <span className="font-mono-eco text-xs text-text-secondary">
                  W {wr}%
                </span>
              )}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
