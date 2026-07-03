// Displays a PGN move string in monospace. Notation is always SAN (e4, not e2e4).
export function MoveNotation({ pgn }: { pgn: string }) {
  if (!pgn) return null;
  return (
    <span className="font-mono-eco text-sm text-text-secondary">
      ♟ {pgn}
    </span>
  );
}
