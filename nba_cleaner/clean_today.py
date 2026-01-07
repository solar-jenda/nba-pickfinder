import os, re, glob, json, math, time
import pandas as pd
import requests

INPUT_DIR = "input"
OUTPUT_DIR = "output"

PP_URL = "https://api.prizepicks.com/projections?league_id=7&per_page=500&single_stat=true"

# -----------------------------
# Normalizers (THIS is the whole fix)
# -----------------------------

SUFFIX_RE = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b\.?", re.IGNORECASE)

def clean_name(s: str) -> str:
    s = str(s or "").strip().lower()
    s = s.replace("’", "'").replace("`", "'").replace("´", "'")
    s = re.sub(r"[^a-z0-9\s'\-\.]", " ", s)   # drop weird unicode
    s = s.replace(".", " ")
    s = SUFFIX_RE.sub("", s)                 # remove jr/sr/iii etc
    s = re.sub(r"\s+", " ", s).strip()
    return s

def clean_stat(s: str) -> str:
    s = str(s or "").strip().lower()

    # PrizePicks style
    s = s.replace("pts", "points")
    s = s.replace("rebs", "rebounds")
    s = s.replace("asts", "assists")

    s = s.replace("points + rebounds + assists", "pra")
    s = s.replace("points+rebounds+assists", "pra")
    s = s.replace("p+r+a", "pra")

    s = s.replace("points+rebounds", "points+rebounds")
    s = s.replace("points+assists", "points+assists")
    s = s.replace("rebounds+assists", "rebounds+assists")

    s = s.replace("rebs+asts", "rebounds+assists")
    s = s.replace("pts+rebs", "points+rebounds")
    s = s.replace("pts+asts", "points+assists")
    s = s.replace("pts+rebs+asts", "pra")

    # collapse spaces
    s = re.sub(r"\s+", " ", s).strip()

    # single words
    if s in ["points", "rebounds", "assists", "pra"]:
        return s

    # normalize separators
    s = s.replace(" + ", "+").replace(" +", "+").replace("+ ", "+")
    return s

def line_to_key(x) -> str:
    # Force exact same representation on both PP + odds
    # - if it's .0 -> "24"
    # - if it's .5 -> "24.5"
    try:
        v = float(x)
    except Exception:
        return ""
    if math.isnan(v):
        return ""

    # snap to nearest 0.5 to avoid float junk
    v = round(v * 2) / 2.0

    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    # keep one decimal for .5
    return f"{v:.1f}"

def make_key(player, stat, line) -> str:
    return f"{clean_name(player)}|{clean_stat(stat)}|{line_to_key(line)}"

def odds_market_to_stat(market_val: str) -> str:
    s = str(market_val or "").strip().lower()
    MAP = {
        "player_points": "points",
        "player_rebounds": "rebounds",
        "player_assists": "assists",
        "player_points_assists": "points+assists",
        "player_points_rebounds": "points+rebounds",
        "player_rebounds_assists": "rebounds+assists",
        "player_points_rebounds_assists": "pra",
    }
    return MAP.get(s, clean_stat(s))

# -----------------------------
# PrizePicks pull
# -----------------------------

def pull_prizepicks():
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Origin": "https://prizepicks.com",
        "Referer": "https://prizepicks.com/",
    }
    r = requests.get(PP_URL, headers=headers, timeout=30)
    r.raise_for_status()
    d = r.json()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(f"{OUTPUT_DIR}/prizepicks_raw.json", "w") as f:
        json.dump(d, f)

    # build player_id -> name
    player_name = {}
    for inc in d.get("included", []) or []:
        if inc.get("type") == "new_player" or inc.get("type") == "player":
            pid = str(inc.get("id"))
            nm = (inc.get("attributes") or {}).get("name")
            if pid and nm:
                player_name[pid] = nm

    rows = []
    for it in d.get("data", []) or []:
        a = it.get("attributes") or {}

        # prefer standard; fallback later if you want
        odds_type = str(a.get("odds_type") or "").lower()
        if odds_type and odds_type != "standard":
            continue

        # resolve name via relationship
        rel = (it.get("relationships") or {})
        pid = None
        if "new_player" in rel and rel["new_player"].get("data"):
            pid = str(rel["new_player"]["data"].get("id"))
        elif "player" in rel and rel["player"].get("data"):
            pid = str(rel["player"]["data"].get("id"))

        name = player_name.get(pid) if pid else None
        if not name:
            # last resort fallback
            name = a.get("description")

        stat = a.get("stat_display_name") or a.get("stat_type")
        line = a.get("line_score")

        k = make_key(name, stat, line)
        if k:
            rows.append({
                "player": name,
                "stat": clean_stat(stat),
                "line": line_to_key(line),
                "key": k,
            })

    df = pd.DataFrame(rows).drop_duplicates(subset=["key"])
    df.to_csv(f"{OUTPUT_DIR}/prizepicks_lines.csv", index=False)
    return df

# -----------------------------
# Main
# -----------------------------

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Pulling PrizePicks NBA lines (STANDARD only)...")
    pp = pull_prizepicks()
    print("PrizePicks rows:", len(pp))

    print("Reading odds CSVs...")
    files = glob.glob(f"{INPUT_DIR}/*.csv")
    if not files:
        raise FileNotFoundError(f"No CSVs found in {INPUT_DIR}/")

    dfs = []
    for f in files:
        df = pd.read_csv(f)
        df["__src"] = os.path.basename(f)
        dfs.append(df)
    odds = pd.concat(dfs, ignore_index=True)

    # build odds keys
    odds["player_key"] = odds["description"].map(clean_name)
    odds["stat_key"] = odds["market"].map(odds_market_to_stat)
    odds["line_key"] = odds["point"].map(line_to_key)
    odds["key"] = odds.apply(lambda r: f"{r['player_key']}|{r['stat_key']}|{r['line_key']}", axis=1)

    odds["side"] = odds["label"].astype(str).str.lower()
    odds["odds"] = pd.to_numeric(odds["price"], errors="coerce")
    odds = odds[odds["side"].isin(["over","under"])].dropna(subset=["odds"])

    # DEBUG: show overlap counts
    pp_keys = set(pp["key"].tolist())
    odds_keys = set(odds["key"].tolist())
    overlap = pp_keys.intersection(odds_keys)

    print(f"Odds rows: {len(odds)}")
    print(f"Unique PP keys: {len(pp_keys)} | Unique Odds keys: {len(odds_keys)} | Overlap: {len(overlap)}")

    # If still 0, dump samples so we can instantly see mismatch
    if len(overlap) == 0:
        pd.DataFrame({"pp_key_sample": list(pp_keys)[:50]}).to_csv(f"{OUTPUT_DIR}/DEBUG_pp_keys_sample.csv", index=False)
        pd.DataFrame({"odds_key_sample": list(odds_keys)[:50]}).to_csv(f"{OUTPUT_DIR}/DEBUG_odds_keys_sample.csv", index=False)
        pd.DataFrame({"odds_market_unique": sorted(odds["market"].astype(str).unique().tolist())}).to_csv(
            f"{OUTPUT_DIR}/DEBUG_odds_markets.csv", index=False
        )
        print("WARNING: 0 matches after filtering.")
        print("Wrote debug files:")
        print(" - output/DEBUG_pp_keys_sample.csv")
        print(" - output/DEBUG_odds_keys_sample.csv")
        print(" - output/DEBUG_odds_markets.csv")
        # still write empty board
        pd.DataFrame(columns=["player","stat","line","best_over_odds","best_under_odds"]).to_csv(
            f"{OUTPUT_DIR}/nba_board_today.csv", index=False
        )
        return

    print("Filtering odds to PrizePicks chosen line...")
    odds = odds[odds["key"].isin(pp_keys)].copy()

    print("Selecting best odds (most negative wins)...")
    best = odds.groupby(["key","side"])["odds"].min().reset_index()
    piv = best.pivot(index=["key"], columns="side", values="odds").reset_index()
    piv.columns.name = None
    piv = piv.rename(columns={"over":"best_over_odds","under":"best_under_odds"})

    # unpack key back into columns
    parts = piv["key"].str.split("|", expand=True)
    piv["player"] = parts[0].str.title()
    piv["stat"] = parts[1]
    piv["line"] = parts[2]

    out = piv[["player","stat","line","best_over_odds","best_under_odds"]].copy()
    out.to_csv(f"{OUTPUT_DIR}/nba_board_today.csv", index=False)

    print("DONE.")
    print("Saved:")
    print(" - output/prizepicks_lines.csv")
    print(" - output/nba_board_today.csv")
    print(" - output/prizepicks_raw.json (debug)")

if __name__ == "__main__":
    main()
