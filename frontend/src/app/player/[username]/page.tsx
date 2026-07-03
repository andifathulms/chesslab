"use client";

import { useEffect, useState } from "react";
import { api, PlayerProfile } from "@/lib/api";
import { PlayerCard } from "@/components/player/PlayerCard";
import { RatingTrajectory } from "@/components/player/RatingTrajectory";
import { PlayerSearch } from "@/components/player/PlayerSearch";

export default function PlayerPage({
  params,
}: {
  params: { username: string };
}) {
  const [player, setPlayer] = useState<PlayerProfile | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setPlayer(null);
    setError(null);
    api
      .player(params.username)
      .then(setPlayer)
      .catch(() => setError("Could not load this player from Lichess."));
  }, [params.username]);

  return (
    <div className="space-y-5">
      <div className="max-w-md">
        <PlayerSearch />
      </div>

      {error && <p className="text-sm text-trend-down">{error}</p>}
      {!player && !error && <p className="text-sm text-text-muted">Loading…</p>}

      {player && (
        <>
          <PlayerCard player={player} />
          <div className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-text-secondary">
              Rating trajectory
            </h2>
            <RatingTrajectory history={player.rating_history} />
          </div>
        </>
      )}
    </div>
  );
}
