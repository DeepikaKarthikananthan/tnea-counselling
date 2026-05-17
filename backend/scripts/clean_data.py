"""
Normalize raw TNEA xlsx files into long-format CSVs for seeding.

Melts category columns (OC, BC, ...) into rows. Year from filename. Gender = General.

Usage (from backend folder):
    python scripts/clean_data.py
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

DATA_DIR = Path(__file__).parent.parent / "data" / "raw" / "TNEA_counselling_dataset"
CLEAN_DIR = Path(__file__).parent.parent / "data" / "cleaned"

CATEGORY_COLS = ["OC", "BC", "BCM", "MBC", "SC", "SCA", "ST"]
ID_COLS = ["College Name", "Branch"]


def normalize_name(value: object) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    if not text:
        return None
    return re.sub(r"\s+", " ", text.lower())


def safe_float(val: object) -> float | None:
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    try:
        numeric = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(numeric):
        return None
    if numeric < 0 or numeric > 200:
        return None
    return numeric


def safe_int(val: object) -> int | None:
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return None


def extract_year(filename: str) -> int | None:
    match = re.search(r"(20[2-3][0-9])", filename)
    return int(match.group(1)) if match else None


def melt_cutoff_file(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path)
    year = extract_year(path.name)
    if year is None:
        raise ValueError(f"Cannot infer year from filename: {path.name}")

    rename_map = {}
    for col in df.columns:
        stripped = str(col).strip()
        if stripped in CATEGORY_COLS or stripped in ID_COLS:
            rename_map[col] = stripped
    df = df.rename(columns=rename_map)

    missing = [c for c in ID_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name} missing columns: {missing}")

    present_cats = [c for c in CATEGORY_COLS if c in df.columns]
    long_df = df.melt(
        id_vars=ID_COLS,
        value_vars=present_cats,
        var_name="category",
        value_name="cutoff_mark",
    )
    long_df["year"] = year
    long_df["gender"] = "General"
    long_df["college_name"] = long_df["College Name"].astype(str).str.strip()
    long_df["branch_name"] = long_df["Branch"].astype(str).str.strip()
    long_df["name_normalized"] = long_df["college_name"].map(normalize_name)
    long_df["branch_name_normalized"] = long_df["branch_name"].map(normalize_name)
    long_df["cutoff_mark"] = long_df["cutoff_mark"].map(safe_float)
    long_df["category"] = long_df["category"].astype(str).str.upper().str.strip()

    result = long_df[
        [
            "college_name",
            "name_normalized",
            "branch_name",
            "branch_name_normalized",
            "year",
            "category",
            "gender",
            "cutoff_mark",
        ]
    ]
    result = result.dropna(subset=["name_normalized", "branch_name_normalized", "year"])
    result = result.drop_duplicates(
        subset=["name_normalized", "branch_name_normalized", "year", "category", "gender"]
    )
    return result


def melt_rank_file(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path)
    year = extract_year(path.name)
    if year is None:
        raise ValueError(f"Cannot infer year from filename: {path.name}")

    rename_map = {col: str(col).strip() for col in df.columns}
    df = df.rename(columns=rename_map)

    present_cats = [c for c in CATEGORY_COLS if c in df.columns]
    long_df = df.melt(
        id_vars=ID_COLS,
        value_vars=present_cats,
        var_name="category",
        value_name="last_rank",
    )
    long_df["year"] = year
    long_df["gender"] = "General"
    long_df["college_name"] = long_df["College Name"].astype(str).str.strip()
    long_df["branch_name"] = long_df["Branch"].astype(str).str.strip()
    long_df["name_normalized"] = long_df["college_name"].map(normalize_name)
    long_df["branch_name_normalized"] = long_df["branch_name"].map(normalize_name)
    long_df["last_rank"] = long_df["last_rank"].map(safe_int)
    long_df["category"] = long_df["category"].astype(str).str.upper().str.strip()

    result = long_df[
        [
            "college_name",
            "name_normalized",
            "branch_name",
            "branch_name_normalized",
            "year",
            "category",
            "gender",
            "last_rank",
        ]
    ]
    result = result.dropna(subset=["name_normalized", "branch_name_normalized", "year"])
    result = result.drop_duplicates(
        subset=["name_normalized", "branch_name_normalized", "year", "category", "gender"]
    )
    return result


def main() -> None:
    if not DATA_DIR.exists():
        print(f"Data directory not found: {DATA_DIR}", file=sys.stderr)
        sys.exit(1)

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    cutoff_frames: list[pd.DataFrame] = []
    rank_frames: list[pd.DataFrame] = []

    for path in sorted(DATA_DIR.glob("*.xlsx")):
        name_lower = path.name.lower()
        if "ranks" in name_lower:
            part = melt_rank_file(path)
            rank_frames.append(part)
            print(f"Processed ranks:   {path.name} → {len(part)} rows")
        elif "cutoffs" in name_lower:
            part = melt_cutoff_file(path)
            cutoff_frames.append(part)
            print(f"Processed cutoffs: {path.name} → {len(part)} rows")
        else:
            print(f"[SKIP] Unrecognized file type: {path.name}")

    if not cutoff_frames:
        print("No cutoff files processed.", file=sys.stderr)
        sys.exit(1)

    cutoffs = pd.concat(cutoff_frames, ignore_index=True)
    cutoffs_path = CLEAN_DIR / "cutoffs_cleaned.csv"
    cutoffs.to_csv(cutoffs_path, index=False)
    print(f"\nWrote {cutoffs_path} ({len(cutoffs)} rows)")

    if rank_frames:
        ranks = pd.concat(rank_frames, ignore_index=True)
        ranks_path = CLEAN_DIR / "ranks_cleaned.csv"
        ranks.to_csv(ranks_path, index=False)
        print(f"Wrote {ranks_path} ({len(ranks)} rows)")
    else:
        print("No rank files processed.")


if __name__ == "__main__":
    main()
