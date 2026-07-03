export function ECOBadge({ code }: { code: string }) {
  return (
    <span className="font-mono-eco inline-block rounded bg-board-dark px-1.5 py-0.5 text-xs font-medium text-white">
      {code}
    </span>
  );
}
