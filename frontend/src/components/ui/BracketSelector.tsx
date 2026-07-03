"use client";

const BRACKETS = [
  { value: 1200, label: "1200" },
  { value: 1600, label: "1600" },
  { value: 2000, label: "2000" },
  { value: 2500, label: "2500+" },
];

export function BracketSelector({
  value,
  onChange,
}: {
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="inline-flex overflow-hidden rounded-lg border border-line">
      {BRACKETS.map((b) => (
        <button
          key={b.value}
          onClick={() => onChange(b.value)}
          className={`px-3 py-1.5 text-sm font-medium transition ${
            value === b.value
              ? "bg-board-dark text-white"
              : "bg-surface text-text-secondary hover:bg-surface-muted"
          }`}
        >
          {b.label}
        </button>
      ))}
    </div>
  );
}
