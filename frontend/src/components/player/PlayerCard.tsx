import { PlayerProfile } from "@/lib/api";

function Stat({ label, value }: { label: string; value: number | null }) {
  return (
    <div className="rounded-lg bg-surface-muted px-3 py-2 text-center">
      <div className="font-mono-eco text-lg font-medium text-text-primary">
        {value ?? "—"}
      </div>
      <div className="text-xs text-text-muted">{label}</div>
    </div>
  );
}

export function PlayerCard({ player }: { player: PlayerProfile }) {
  return (
    <div className="card p-5">
      <div className="mb-4 flex items-center gap-3">
        {player.title && (
          <span className="rounded bg-board-dark px-2 py-0.5 text-xs font-bold text-white">
            {player.title}
          </span>
        )}
        <h1 className="text-xl font-bold text-text-primary">
          {player.lichess_username}
        </h1>
        {player.country && (
          <span className="text-sm text-text-muted">{player.country}</span>
        )}
      </div>
      <div className="grid grid-cols-4 gap-2">
        <Stat label="Bullet" value={player.bullet_rating} />
        <Stat label="Blitz" value={player.blitz_rating} />
        <Stat label="Rapid" value={player.rapid_rating} />
        <Stat label="Classical" value={player.classical_rating} />
      </div>
      <div className="mt-3 flex gap-6 text-sm text-text-secondary">
        <span>{player.total_games.toLocaleString()} games</span>
        {player.win_rate != null && (
          <span>Win rate {(player.win_rate * 100).toFixed(1)}%</span>
        )}
      </div>
    </div>
  );
}
