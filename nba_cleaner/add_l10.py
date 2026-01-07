import os
import time
import json
import math
import datetime
import pandas as pd

from nba_api.stats.static import players
from nba_api.stats.endpoints import playergamelog

# ---------- CONFIG ----------
SEASON = "2025-26"
SLEEP_SECONDS = 0.65

INPUT_PATH = "output/nba_board_today.csv"
OUTPUT_PATH = "output/nba_board_today_with_l10.csv"
DEBUG_LOGS_DIR = "output/player_logs_debug"  # optional

# ---------- HELPERS ----------
def canon_name(n: str) -> str:
    n = str(n or "").strip()
    n = " ".join(n.split())
    return n

def find_player_id(name: str):
    """Best-effort match against nba_api player list."""
    name = canon_name(name)

    # exact full_name match (case-insensitive)
    plist = players.get_players()
    low = name.lower()
    for p in plist:
        if p.get("full_name", "").lower() == low:
            return int(p["id"]), p["full_name"]

    # fallback: nba_api built-in fuzzy find
    res = players.find_players_by_full_name(name)
    if res:
        # choose the one that matches best (first is usually best)
        p = res[0]
        return int(p["id"]), p["full_name"]

    return None, name

def normalize_stat(s: str) -> str:
    s = str(s or "").strip().lower()
    s = s.replace(" ", "")
    s = s.replace("points", "pts").replace("rebounds", "rebs").replace("assists", "asts")
    s = s.replace("reb", "rebs").replace("ast", "asts")
    s = s.replace("points+rebounds+assists", "pra")
    s = s.replace("pts+rebs+asts", "pra")
    # common PP display names
    s = s.replace("pts+asts", "pts+asts")
    s = s.replace("pts+rebs", "pts+rebs")
    s = s.replace("rebs+asts", "rebs+asts")
    # just in case
    if s in ["p+r+a", "p+r+a."]:
        s = "pra"
    return s

def l10_from_logs(gl: pd.DataFrame, cutoff_date: datetime.date):
    """
    Returns dict with:
      L10_PTS, L10_REB, L10_AST
      L10_PRA, L10_PR, L10_PA, L10_RA
      GAMES_USED
    """
    if gl is None or gl.empty:
        return None

    # GAME_DATE like "JAN 06, 2026"
    gl = gl.copy()
    gl["__DT"] = pd.to_datetime(gl["GAME_DATE"], errors="coerce").dt.date
    gl = gl[gl["__DT"].notna() & (gl["__DT"] <= cutoff_date)].copy()
    gl = gl.sort_values("__DT", ascending=False).head(10).copy()

    if gl.empty:
        return None

    for c in ["PTS", "REB", "AST"]:
        gl[c] = pd.to_numeric(gl[c], errors="coerce").fillna(0)

    pts = float(gl["PTS"].mean())
    reb = float(gl["REB"].mean())
    ast = float(gl["AST"].mean())

    out = {
        "L10_PTS": round(pts, 2),
        "L10_REB": round(reb, 2),
        "L10_AST": round(ast, 2),
        "L10_PRA": round(pts + reb + ast, 2),
        "L10_PR": round(pts + reb, 2),
        "L10_PA": round(pts + ast, 2),
        "L10_RA": round(reb + ast, 2),
        "GAMES_USED": int(len(gl)),
        "DATES": [d.isoformat() for d in gl["__DT"].tolist()],
        "PTS_LIST": [float(x) for x in gl["PTS"].tolist()],
        "REB_LIST": [float(x) for x in gl["REB"].tolist()],
        "AST_LIST": [float(x) for x in gl["AST"].tolist()],
    }
    return out

def pick_l10_for_row(stat: str, l10: dict):
    if not l10:
        return None
    s = normalize_stat(stat)

    if s in ["pts", "player_points"]:
        return l10["L10_PTS"]
    if s in ["rebs", "player_rebounds"]:
        return l10["L10_REB"]
    if s in ["asts", "player_assists"]:
        return l10["L10_AST"]

    if s in ["pra", "pts+rebs+asts", "player_points_rebounds_assists"]:
        return l10["L10_PRA"]
    if s in ["pts+rebs", "player_points_rebounds"]:
        return l10["L10_PR"]
    if s in ["pts+asts", "player_points_assists"]:
        return l10["L10_PA"]
    if s in ["rebs+asts", "player_rebounds_assists"]:
        return l10["L10_RA"]

    # unknown stat -> None
    return None

# ---------- MAIN ----------
def main():
    cutoff_env = os.environ.get("CUTOFF", "").strip()
    if cutoff_env:
        cutoff_date = datetime.date.fromisoformat(cutoff_env)
    else:
        cutoff_date = datetime.date.today()

    print(f"Using cutoff date: {cutoff_date} (YYYY-MM-DD)")
    print(f"Season: {SEASON}")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"Missing {INPUT_PATH}. Run clean_today.py first.")

    board = pd.read_csv(INPUT_PATH)

    if board.empty:
        raise ValueError("nba_board_today.csv is empty.")

    # required columns
    if "player" not in board.columns or "stat" not in board.columns:
        raise ValueError(f"{INPUT_PATH} must include columns: player, stat (and line if you want edge)")

    board["player"] = board["player"].map(canon_name)
    board["stat"] = board["stat"].astype(str)

    # Build unique player list
    uniq_players = sorted(board["player"].dropna().unique().tolist())
    print(f"Players to fetch: {len(uniq_players)}")

    os.makedirs(DEBUG_LOGS_DIR, exist_ok=True)

    # Fetch logs per player and compute L10 dict
    l10_map = {}
    id_map = {}
    for i, name in enumerate(uniq_players, 1):
        pid, display = find_player_id(name)
        id_map[name] = {"PLAYER_ID": pid, "PLAYER_NAME": display}

        if not pid:
            l10_map[name] = None
            continue

        try:
            gl = playergamelog.PlayerGameLog(player_id=pid, season=SEASON).get_data_frames()[0]
        except Exception as e:
            print(f"[{i}/{len(uniq_players)}] {display} -> ERROR pulling logs: {e}")
            l10_map[name] = None
            time.sleep(SLEEP_SECONDS)
            continue

        l10 = l10_from_logs(gl, cutoff_date)
        l10_map[name] = l10

        # optional debug dump per player (so you can verify a guy quickly)
        if l10:
            dbg = {
                "player": display,
                "player_id": pid,
                "cutoff": cutoff_date.isoformat(),
                "games_used": l10["GAMES_USED"],
                "dates": l10["DATES"],
                "pts": l10["PTS_LIST"],
                "reb": l10["REB_LIST"],
                "ast": l10["AST_LIST"],
                "l10_pts": l10["L10_PTS"],
                "l10_reb": l10["L10_REB"],
                "l10_ast": l10["L10_AST"],
                "l10_pra": l10["L10_PRA"],
                "l10_pr": l10["L10_PR"],
                "l10_pa": l10["L10_PA"],
                "l10_ra": l10["L10_RA"],
            }
            with open(os.path.join(DEBUG_LOGS_DIR, f"{pid}.json"), "w") as f:
                json.dump(dbg, f, indent=2)

        if i % 10 == 0 or i == len(uniq_players):
            print(f"[{i}/{len(uniq_players)}] pid {pid} done")

        time.sleep(SLEEP_SECONDS)

    # Attach clean display name + ID
    board["PLAYER_ID"] = board["player"].map(lambda n: id_map.get(n, {}).get("PLAYER_ID"))
    board["PLAYER_NAME"] = board["player"].map(lambda n: id_map.get(n, {}).get("PLAYER_NAME", n))

    # L10 columns for basic stats
    board["L10_PTS"] = board["player"].map(lambda n: (l10_map.get(n) or {}).get("L10_PTS"))
    board["L10_REB"] = board["player"].map(lambda n: (l10_map.get(n) or {}).get("L10_REB"))
    board["L10_AST"] = board["player"].map(lambda n: (l10_map.get(n) or {}).get("L10_AST"))
    board["L10_GAMES"] = board["player"].map(lambda n: (l10_map.get(n) or {}).get("GAMES_USED"))

    # Stat-specific L10 avg (this is what your site should use)
    board["l10_avg"] = board.apply(lambda r: pick_l10_for_row(r.get("stat"), l10_map.get(r.get("player"))), axis=1)

    # If line exists, compute edge
    if "line" in board.columns:
        board["line"] = pd.to_numeric(board["line"], errors="coerce")
        board["edge"] = (pd.to_numeric(board["l10_avg"], errors="coerce") - board["line"]).round(2)

    board.to_csv(OUTPUT_PATH, index=False)
    print("DONE. Saved:", OUTPUT_PATH)

if __name__ == "__main__":
    main()
