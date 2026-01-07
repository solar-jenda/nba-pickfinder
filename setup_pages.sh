#!/usr/bin/env bash
set -euo pipefail

mkdir -p app/components app/player-search app/value-props app/ai-pairs

cat > app/components/NavBar.tsx <<'TSX'
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const tabs = [
  { href: "/player-search", label: "Player Search" },
  { href: "/value-props", label: "Value Props" },
  { href: "/ai-pairs", label: "AI Pairs" },
];

export default function NavBar() {
  const pathname = usePathname();

  return (
    <div className="sticky top-0 z-50 border-b border-white/10 bg-black/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <div className="text-sm font-semibold tracking-wide text-white">
          <span className="text-white">NBA</span>{" "}
          <span className="text-white/60">Pickfinder</span>
        </div>

        <nav className="flex items-center gap-2">
          {tabs.map((t) => {
            const active = pathname === t.href;
            return (
              <Link
                key={t.href}
                href={t.href}
                className={[
                  "rounded-full px-3 py-1.5 text-sm transition",
                  active
                    ? "bg-white text-black"
                    : "text-white/70 hover:bg-white/10 hover:text-white",
                ].join(" ")}
              >
                {t.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
TSX

cat > app/components/useBoardData.ts <<'TS'
"use client";

import { useEffect, useMemo, useState } from "react";

export type BoardRow = {
  player: string;
  stat: string;
  line: number;
  best_over_odds?: number | null;
  best_under_odds?: number | null;
  l10_avg?: number | null;
  edge?: number | null;
  PLAYER_ID?: number;
  TEAM_ABBREVIATION?: string;
  OPP_TEAM?: string;
};

function toNum(x: any): number | null {
  if (x === null || x === undefined || x === "") return null;
  const n = Number(x);
  return Number.isFinite(n) ? n : null;
}

export function useBoardData() {
  const [rows, setRows] = useState<BoardRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;

    async function run() {
      try {
        setLoading(true);
        setError(null);

        const res = await fetch("/data/nba_board_today.json", { cache: "no-store" });
        if (!res.ok) throw new Error(`Fetch failed: ${res.status}`);

        const raw = await res.json();

        const cleaned: BoardRow[] = (Array.isArray(raw) ? raw : [])
          .map((r: any) => ({
            ...r,
            player: String(r.player ?? r.PLAYER_NAME ?? "").trim(),
            stat: String(r.stat ?? "").trim(),
            line: toNum(r.line) ?? 0,
            best_over_odds: toNum(r.best_over_odds),
            best_under_odds: toNum(r.best_under_odds),
            l10_avg: toNum(r.l10_avg),
            edge: toNum(r.edge),
          }))
          .filter((r: BoardRow) => r.player && r.stat);

        if (!alive) return;
        setRows(cleaned);
      } catch (e: any) {
        if (!alive) return;
        setError(e?.message || "Unknown error");
      } finally {
        if (!alive) return;
        setLoading(false);
      }
    }

    run();
    return () => {
      alive = false;
    };
  }, []);

  const players = useMemo(() => {
    const set = new Set<string>();
    for (const r of rows) set.add(r.player);
    return Array.from(set).sort((a, b) => a.localeCompare(b));
  }, [rows]);

  return { rows, players, loading, error };
}
TS

cat > app/layout.tsx <<'TSX'
import "./globals.css";
import NavBar from "./components/NavBar";

export const metadata = {
  title: "NBA Pickfinder",
  description: "Player Search, Value Props, AI Pairs",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-black text-white">
        <NavBar />
        {children}
      </body>
    </html>
  );
}
TSX

cat > app/page.tsx <<'TSX'
import { redirect } from "next/navigation";
export default function Home() {
  redirect("/player-search");
}
TSX

cat > app/player-search/page.tsx <<'TSX'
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
TSX

# value-props + ai-pairs kept same logic as before, but included as files to avoid zsh paste issues
cat > app/value-props/page.tsx <<'TSX'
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
TSX

cat > app/ai-pairs/page.tsx <<'TSX'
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
TSX

echo "✅ Pages created: /player-search /value-props /ai-pairs"
