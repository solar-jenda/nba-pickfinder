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

        // Vercel: this is correct (served from /public/data/*)
        const url = "/data/nba_board_today.json";

        const res = await fetch(url, { cache: "no-store" });
        if (!res.ok) throw new Error(`Fetch failed (${res.status}) for ${url}`);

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
