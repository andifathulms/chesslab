"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export function PlayerSearch() {
  const [username, setUsername] = useState("");
  const router = useRouter();

  function submit(e: React.FormEvent) {
    e.preventDefault();
    const u = username.trim();
    if (u) router.push(`/player/${encodeURIComponent(u)}`);
  }

  return (
    <form onSubmit={submit} className="flex gap-2">
      <input
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        placeholder="Lichess username…"
        className="flex-1 rounded-lg border border-line bg-surface px-4 py-2.5 outline-none focus:border-board-dark"
      />
      <button
        type="submit"
        className="rounded-lg bg-board-dark px-4 py-2.5 text-sm font-medium text-white hover:opacity-90"
      >
        Look up
      </button>
    </form>
  );
}
