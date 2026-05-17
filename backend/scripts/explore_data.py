"""
Explore raw TNEA xlsx files before cleaning.

Usage (from backend folder):
    python scripts/explore_data.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

DATA_DIR = Path(__file__).parent.parent / "data" / "raw" / "TNEA_counselling_dataset"
EXPECTED_COLS = ["College Name", "Branch", "OC", "BC", "BCM", "MBC", "SC", "SCA", "ST"]
CATEGORY_COLS = ["OC", "BC", "BCM", "MBC", "SC", "SCA", "ST"]


def extract_year(filename: str) -> int | None:
    match = re.search(r"(20[2-3][0-9])", filename)
    return int(match.group(1)) if match else None


def describe_file(path: Path) -> None:
    print("=" * 80)
    print(f"FILE: {path.name}")
    year = extract_year(path.name)
    kind = "cutoffs" if "cutoff" in path.name.lower() else "ranks" if "rank" in path.name.lower() else "unknown"
    print(f"  Inferred year: {year}")
    print(f"  Kind: {kind}")

    df = pd.read_excel(path)
    print(f"\n  Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"  Columns: {list(df.columns)}")

    missing = [c for c in EXPECTED_COLS if c not in df.columns]
    if missing:
        print(f"  [WARN] Missing expected columns: {missing}")
    else:
        print("  [OK] All expected columns present")

    print("\n  First 5 rows:")
    print(df.head(5).to_string(index=False))

    print("\n  Null counts:")
    print(df.isna().sum().to_string())

    if "Branch" in df.columns:
        branches = df["Branch"].dropna().astype(str).str.strip().unique()
        print(f"\n  Unique branches: {len(branches)} (sample: {sorted(branches)[:10]})")

    if "College Name" in df.columns:
        colleges = df["College Name"].dropna().astype(str).str.strip().unique()
        print(f"  Unique colleges: {len(colleges)}")

    for cat in CATEGORY_COLS:
        if cat not in df.columns:
            continue
        non_null = df[cat].notna().sum()
        print(f"  Category {cat}: {non_null} non-null values")


def main() -> None:
    if not DATA_DIR.exists():
        print(f"Data directory not found: {DATA_DIR}", file=sys.stderr)
        print("Place 12 xlsx files under backend/data/raw/TNEA_counselling_dataset/", file=sys.stderr)
        sys.exit(1)

    xlsx_files = sorted(DATA_DIR.glob("*.xlsx"))
    if not xlsx_files:
        print(f"No .xlsx files in {DATA_DIR}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(xlsx_files)} xlsx file(s) in {DATA_DIR}\n")
    for path in xlsx_files:
        describe_file(path)

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    cutoff_files = [p for p in xlsx_files if "cutoff" in p.name.lower()]
    rank_files = [p for p in xlsx_files if "rank" in p.name.lower()]
    print(f"  Cutoff files: {len(cutoff_files)}")
    print(f"  Rank files:   {len(rank_files)}")


if __name__ == "__main__":
    main()
