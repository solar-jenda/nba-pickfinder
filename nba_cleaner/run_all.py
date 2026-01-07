import subprocess
import sys
import os

SCRIPTS = [
    "clean_today.py",
    "add_l10.py",
    "export_for_site.py",
]

def run(cmd):
    print("\n" + "="*70)
    print("RUN:", " ".join(cmd))
    print("="*70)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print("\n❌ FAILED:", " ".join(cmd))
        sys.exit(r.returncode)

def main():
    # Make sure we're running from the nba_cleaner folder
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)

    # Quick sanity checks so you don’t get the “no objects” error
    input_dir = os.path.join(here, "input")
    if not os.path.isdir(input_dir):
        print("❌ Missing input/ folder:", input_dir)
        sys.exit(1)

    csvs = [f for f in os.listdir(input_dir) if f.lower().endswith(".csv")]
    if len(csvs) == 0:
        print("❌ No CSV files found in input/. Put your NBA CSVs in:")
        print("   ", input_dir)
        sys.exit(1)

    print("✅ Found", len(csvs), "CSV(s) in input/")

    for s in SCRIPTS:
        if not os.path.exists(s):
            print(f"❌ Missing script: {s}")
            sys.exit(1)
        run([sys.executable, s])

    print("\n✅ ALL DONE")
    print("Site JSON created at: ../public/data/nba_board_today.json")

if __name__ == "__main__":
    main()
