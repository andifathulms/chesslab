"use client";

const PHASES = ["ALL", "OPENING", "MIDDLEGAME", "ENDGAME"];
const PIECES = [
  ["ALL", "All"],
  ["P", "♙ Pawn"],
  ["N", "♘ Knight"],
  ["B", "♗ Bishop"],
  ["R", "♖ Rook"],
  ["Q", "♕ Queen"],
  ["K", "♔ King"],
];
const BRACKETS = [
  [0, "All"],
  [1200, "1200"],
  [1600, "1600"],
  [2000, "2000"],
  [2500, "2500+"],
] as const;

function Pills({
  options,
  value,
  onChange,
}: {
  options: (readonly [string | number, string])[];
  value: string | number;
  onChange: (v: any) => void;
}) {
  return (
    <div className="flex flex-wrap gap-1">
      {options.map(([v, label]) => (
        <button
          key={v}
          onClick={() => onChange(v)}
          className={`rounded-md px-2.5 py-1 text-xs font-medium ${
            value === v
              ? "bg-board-dark text-white"
              : "bg-surface text-text-secondary hover:bg-surface-muted"
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

export function BlunderFilters({
  bracket,
  phase,
  piece,
  onBracket,
  onPhase,
  onPiece,
}: {
  bracket: number;
  phase: string;
  piece: string;
  onBracket: (v: number) => void;
  onPhase: (v: string) => void;
  onPiece: (v: string) => void;
}) {
  return (
    <div className="space-y-3">
      <div>
        <p className="mb-1 text-xs font-semibold text-text-secondary">Rating</p>
        <Pills options={BRACKETS as any} value={bracket} onChange={onBracket} />
      </div>
      <div>
        <p className="mb-1 text-xs font-semibold text-text-secondary">Phase</p>
        <Pills
          options={PHASES.map((p) => [p, p[0] + p.slice(1).toLowerCase()])}
          value={phase}
          onChange={onPhase}
        />
      </div>
      <div>
        <p className="mb-1 text-xs font-semibold text-text-secondary">Piece</p>
        <Pills options={PIECES as any} value={piece} onChange={onPiece} />
      </div>
    </div>
  );
}
