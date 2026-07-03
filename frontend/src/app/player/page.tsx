import { PlayerSearch } from "@/components/player/PlayerSearch";

export default function PlayerIndexPage() {
  return (
    <div className="mx-auto max-w-md space-y-4 pt-10 text-center">
      <h1 className="text-2xl font-bold text-text-primary">Player Trajectory</h1>
      <p className="text-text-secondary">
        Enter any Lichess username to see their rating history across all modes.
      </p>
      <PlayerSearch />
    </div>
  );
}
