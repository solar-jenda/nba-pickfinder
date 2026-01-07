import os
import json
import pandas as pd

# INPUT (from your python pipeline)
# Change this if your output file name is different
IN_CSV = os.path.join("output", "nba_board_today_with_l10.csv")

# OUTPUT (for Next.js site)
OUT_JSON = os.path.join("..", "public", "data", "nba_board_today.json")


def title_name(s: str) -> str:
    """Make names look professional: 'aaron gordon' -> 'Aaron Gordon'"""
    s = str(s or "").strip()
    if not s:
        return s
    # title() is fine here; special cases (McCollum, O'Neale) still come out acceptable.
    return s.title()


def compute_l10_avg(row) -> float:
    """
    l10_avg should be the average for the prop on that row:
      - Points -> L10_PTS
      - Rebounds -> L10_REB
      - Assists -> L10_AST
      - Points + Rebounds -> L10_PTS + L10_REB
      - Points + Assists -> L10_PTS + L10_AST
      - Rebounds + Assists -> L10_REB + L10_AST
      - PRA -> L10_PTS + L10_REB + L10_AST
    """
    stat = str(row.get("stat") or "").strip().lower()

    pts = row.get("L10_PTS")
    reb = row.get("L10_REB")
    ast = row.get("L10_AST")

    # If any are missing, treat as 0 for combos (so it still works)
    pts = float(pts) if pd.notnull(pts) else 0.0
    reb = float(reb) if pd.notnull(reb) else 0.0
    ast = float(ast) if pd.notnull(ast) else 0.0

    # Normalize a few possible names
    if stat in ["points", "pts", "player_points"]:
        return round(pts, 2)
    if stat in ["rebounds", "rebs", "player_rebounds"]:
        return round(reb, 2)
    if stat in ["assists", "asts", "player_assists"]:
        return round(ast, 2)

    if stat in ["points + rebounds", "points+rebounds", "pts+rebs", "p+r", "points_rebounds"]:
        return round(pts + reb, 2)
    if stat in ["points + assists", "points+assists", "pts+asts", "p+a", "points_assists"]:
        return round(pts + ast, 2)
    if stat in ["rebounds + assists", "rebounds+assists", "rebs+asts", "r+a", "rebounds_assists"]:
        return round(reb + ast, 2)

    if stat in ["pra", "pts+rebs+asts", "points+rebounds+assists"]:
        return round(pts + reb + ast, 2)

    # Fallback: if you already had a computed column from earlier scripts, use it
    for col in ["L10_AVG_FOR_STAT", "l10_avg", "L10_AVG"]:
        if col in row and pd.notnull(row.get(col)):
            try:
                return round(float(row.get(col)), 2)
            except:
                pass

    return None


def main():
    if not os.path.exists(IN_CSV):
        raise FileNotFoundError(f"Missing {IN_CSV}. Run clean_today.py then add_l10.py first.")

    df = pd.read_csv(IN_CSV)

    # Ensure columns exist / consistent
    if "player" in df.columns:
        df["player"] = df["player"].map(title_name)

    # Convert numeric columns safely
    for c in ["line", "best_over_odds", "best_under_odds", "L10_PTS", "L10_REB", "L10_AST"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Build l10_avg the RIGHT way (based on prop)
    df["l10_avg"] = df.apply(compute_l10_avg, axis=1)

    # Compute edge only when we have both numbers
    if "line" in df.columns:
        df["edge"] = (df["l10_avg"] - df["line"]).round(2)
    else:
        df["edge"] = None

    # Clean NaNs -> None for JSON
    rows = df.where(pd.notnull(df), None).to_dict(orient="records")

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump(rows, f, indent=2)

    print("DONE ✅")
    print("Created:", os.path.abspath(OUT_JSON))
    print("Rows:", len(rows))


if __name__ == "__main__":
    main()
