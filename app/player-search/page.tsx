"use client";

import { useMemo, useState } from "react";
import { useBoardData, BoardRow } from "../components/useBoardData";

function StatPill({ stat }: { stat: string }) {
  return (
    <span className="rounded-full bg-white/10 px-2 py-1 text-xs text-white/80">
      {stat}
    </span>
  );
}

export default function PlayerSearchPage() {
  const { rows, players, loading, error } = useBoardData();
  const [q, setQ] = useState("");
  const [selected, setSelected] = useState<string | null>(null);

  const suggestions = useMemo(() => {
    const s = q.trim().toLowerCase();
    if (!s) return [];
    return players.filter((p) => p.toLowerCase().includes(s)).slice(0, 10);
  }, [q, players]);

  const playerRows: BoardRow[] = useMemo(() => {
    if (!selected) return [];
    return rows
      .filter((r) => r.player === selected)
      .sort((a, b) => a.stat.localeCompare(b.stat));
  }, [rows, selected]);

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <h1 className="text-2xl font-bold">Player Search</h1>
      <p className="mt-1 text-sm text-white/60">
        Start typing (ex: <span className="text-white/80">ant</span>) → pick a player → see all props.
      </p>

      <div className="mt-5 relative max-w-xl">
        <input
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setSelected(null);
          }}
          placeholder="Search player…"
          className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-white placeholder:text-white/40 outline-none focus:border-white/25"
        />

        {q.trim() && suggestions.length > 0 && !selected && (
          <div className="absolute mt-2 w-full overflow-hidden rounded-xl border border-white/10 bg-black shadow-lg">
            {suggestions.map((p) => (
              <button
                key={p}
                onClick={() => {
                  setSelected(p);
                  setQ(p);
                }}
                className="flex w-full items-center justify-between px-4 py-3 text-left text-sm text-white/85 hover:bg-white/10"
              >
                <span>{p}</span>
                <span className="text-xs text-white/40">select</span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="mt-6 rounded-2xl border border-white/10 bg-white/5 p-4">
        {loading && <div className="text-white/60">Loading board…</div>}
        {error && <div className="text-red-400">Error: {error}</div>}

        {!loading && !error && !selected && (
          <div className="text-white/60">Pick a player to view props.</div>
        )}

        {!loading && !error && selected && (
          <>
            <div className="flex items-center justify-between">
              <div>
                <div className="text-lg font-semibold">{selected}</div>
                <div className="text-sm text-white/60">
                  Props found: {playerRows.length}
                </div>
              </div>

              <button
                onClick={() => {
                  setSelected(null);
                  setQ("");
                }}
                className="rounded-xl bg-white px-3 py-2 text-sm font-semibold text-black hover:opacity-90"
              >
                Clear
              </button>
            </div>

            <div className="mt-4 overflow-x-auto rounded-xl border border-white/10">
              <table className="min-w-full text-sm">
                <thead className="bg-white/5 text-white/70">
                  <tr>
                    <th className="px-4 py-3 text-left">Stat</th>
                    <th className="px-4 py-3 text-left">Line</th>
                    <th className="px-4 py-3 text-left">Best Over</th>
                    <th className="px-4 py-3 text-left">Best Under</th>
                    <th className="px-4 py-3 text-left">L10 Avg</th>
                    <th className="px-4 py-3 text-left">Edge</th>
                  </tr>
                </thead>
                <tbody>
                  {playerRows.map((r, idx) => (
                    <tr key={idx} className="border-t border-white/10">
                      <td className="px-4 py-3"><StatPill stat={r.stat} /></td>
                      <td className="px-4 py-3">{r.line}</td>
                      <td className="px-4 py-3">{r.best_over_odds ?? "—"}</td>
                      <td className="px-4 py-3">{r.best_under_odds ?? "—"}</td>
                      <td className="px-4 py-3">{r.l10_avg ?? "—"}</td>
                      <td className="px-4 py-3 font-bold">{r.edge ?? "—"}</td>
                    </tr>
                  ))}

                  {playerRows.length === 0 && (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-white/60">
                        No props found for this player (today’s board).
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
