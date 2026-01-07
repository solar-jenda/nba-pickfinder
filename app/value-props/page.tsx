"use client";

import { useMemo } from "react";
import { useBoardData, BoardRow } from "../components/useBoardData";

const MIN_VALUE_ODDS = -140;

function pickValueSide(r: BoardRow) {
  const line = r.line;
  const l10 = r.l10_avg ?? null;
  if (l10 === null) return null;

  const edge = Number((l10 - line).toFixed(2));
  const wantOver = edge > 0;

  const overOK = (r.best_over_odds ?? 999) <= MIN_VALUE_ODDS;
  const underOK = (r.best_under_odds ?? 999) <= MIN_VALUE_ODDS;

  if (wantOver && overOK) return { side: "OVER", odds: r.best_over_odds!, edge };
  if (!wantOver && underOK) return { side: "UNDER", odds: r.best_under_odds!, edge };

  if (overOK) return { side: "OVER", odds: r.best_over_odds!, edge };
  if (underOK) return { side: "UNDER", odds: r.best_under_odds!, edge };

  return null;
}

export default function ValuePropsPage() {
  const { rows, loading, error } = useBoardData();

  const top5 = useMemo(() => {
    const candidates = rows
      .map((r) => {
        const v = pickValueSide(r);
        if (!v) return null;
        return { ...r, value_side: v.side, value_odds: v.odds, edge: v.edge };
      })
      .filter(Boolean) as any[];

    candidates.sort((a, b) => Math.abs(b.edge) - Math.abs(a.edge));
    return candidates.slice(0, 5);
  }, [rows]);

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <h1 className="text-2xl font-bold">Value Props</h1>
      <p className="mt-1 text-sm text-white/60">
        Top 5 props where at least one side has odds ≤ <span className="text-white/80">{MIN_VALUE_ODDS}</span>.
      </p>

      <div className="mt-5 rounded-2xl border border-white/10 bg-white/5 p-4">
        {loading && <div className="text-white/60">Loading board…</div>}
        {error && <div className="text-red-400">Error: {error}</div>}

        {!loading && !error && (
          <div className="overflow-x-auto rounded-xl border border-white/10">
            <table className="min-w-full text-sm">
              <thead className="bg-white/5 text-white/70">
                <tr>
                  <th className="px-4 py-3 text-left">Player</th>
                  <th className="px-4 py-3 text-left">Stat</th>
                  <th className="px-4 py-3 text-left">Line</th>
                  <th className="px-4 py-3 text-left">L10 Avg</th>
                  <th className="px-4 py-3 text-left">Pick</th>
                  <th className="px-4 py-3 text-left">Odds</th>
                  <th className="px-4 py-3 text-left">Edge</th>
                </tr>
              </thead>
              <tbody>
                {top5.map((r, idx) => (
                  <tr key={idx} className="border-t border-white/10">
                    <td className="px-4 py-3 font-semibold">{r.player}</td>
                    <td className="px-4 py-3">{r.stat}</td>
                    <td className="px-4 py-3">{r.line}</td>
                    <td className="px-4 py-3">{r.l10_avg ?? "—"}</td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-white/10 px-2 py-1 text-xs">
                        {r.value_side}
                      </span>
                    </td>
                    <td className="px-4 py-3">{r.value_odds}</td>
                    <td className="px-4 py-3 font-bold">{r.edge}</td>
                  </tr>
                ))}

                {top5.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-white/60">
                      No value props match the ≤ {MIN_VALUE_ODDS} odds rule.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </main>
  );
}
