"use client";

import { useMemo } from "react";
import { useBoardData, BoardRow } from "../components/useBoardData";

const MIN_VALUE_ODDS = -140;

function valuePick(r: BoardRow) {
  const l10 = r.l10_avg ?? null;
  if (l10 === null) return null;

  const edge = Number((l10 - r.line).toFixed(2));

  const overOK = (r.best_over_odds ?? 999) <= MIN_VALUE_ODDS;
  const underOK = (r.best_under_odds ?? 999) <= MIN_VALUE_ODDS;

  const wantOver = edge > 0;

  if (wantOver && overOK) return { side: "OVER", odds: r.best_over_odds!, edge };
  if (!wantOver && underOK) return { side: "UNDER", odds: r.best_under_odds!, edge };

  if (overOK) return { side: "OVER", odds: r.best_over_odds!, edge };
  if (underOK) return { side: "UNDER", odds: r.best_under_odds!, edge };

  return null;
}

export default function AIPairsPage() {
  const { rows, loading, error } = useBoardData();

  const pairs = useMemo(() => {
    const picks = rows
      .map((r) => {
        const v = valuePick(r);
        if (!v) return null;
        return { ...r, pick_side: v.side, pick_odds: v.odds, edge: v.edge, edge_abs: Math.abs(v.edge) };
      })
      .filter(Boolean) as any[];

    picks.sort((a, b) => b.edge_abs - a.edge_abs);
    const top = picks.slice(0, 30);

    const out: any[] = [];
    for (let i = 0; i < top.length; i++) {
      for (let j = i + 1; j < top.length; j++) {
        const a = top[i];
        const b = top[j];
        if (a.player === b.player) continue;
        const score = Number((a.edge_abs + b.edge_abs).toFixed(2));
        out.push({ a, b, score });
      }
    }

    out.sort((x, y) => y.score - x.score);
    return out.slice(0, 10);
  }, [rows]);

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <h1 className="text-2xl font-bold">AI Pairs</h1>
      <p className="mt-1 text-sm text-white/60">
        Builds 2-pick pairs from strongest value props (min odds ≤ {MIN_VALUE_ODDS}, different players).
      </p>

      <div className="mt-5 rounded-2xl border border-white/10 bg-white/5 p-4">
        {loading && <div className="text-white/60">Loading board…</div>}
        {error && <div className="text-red-400">Error: {error}</div>}

        {!loading && !error && (
          <div className="space-y-3">
            {pairs.map((p, idx) => (
              <div key={idx} className="rounded-xl border border-white/10 bg-black/40 p-4">
                <div className="flex items-center justify-between">
                  <div className="text-sm text-white/60">Pair #{idx + 1}</div>
                  <div className="rounded-full bg-white/10 px-3 py-1 text-sm">
                    Score: <span className="font-semibold text-white">{p.score}</span>
                  </div>
                </div>

                <div className="mt-3 grid gap-3 md:grid-cols-2">
                  {[p.a, p.b].map((r: any, k: number) => (
                    <div key={k} className="rounded-xl bg-white/5 p-3">
                      <div className="text-base font-semibold">{r.player}</div>
                      <div className="mt-1 text-sm text-white/70">
                        {r.stat} — Line {r.line}
                      </div>
                      <div className="mt-2 flex items-center gap-2 text-sm">
                        <span className="rounded-full bg-white px-2 py-1 text-xs font-semibold text-black">
                          {r.pick_side}
                        </span>
                        <span className="text-white/70">Odds {r.pick_odds}</span>
                        <span className="ml-auto font-bold">Edge {r.edge}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}

            {pairs.length === 0 && (
              <div className="text-white/60">
                No pairs found (not enough value props meeting the odds rule).
              </div>
            )}
          </div>
        )}
      </div>
    </main>
  );
}
