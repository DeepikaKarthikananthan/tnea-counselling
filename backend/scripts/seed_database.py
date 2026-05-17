"""
Load cleaned CSVs into Supabase (colleges, branches, college_branches, cutoff_history, rank_history).

Usage (from backend folder):
    python scripts/seed_database.py
"""

from __future__ import annotations

import math
import os
import sys
import traceback
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv(Path(__file__).parent.parent / ".env")

BACKEND_ROOT = Path(__file__).parent.parent
CLEAN_DIR = BACKEND_ROOT / "data" / "cleaned"
CUTOFFS_PATH = CLEAN_DIR / "cutoffs_cleaned.csv"
RANKS_PATH = CLEAN_DIR / "ranks_cleaned.csv"
BATCH_SIZE = 200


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


def chunked(items: list[Any], size: int) -> Iterable[list[Any]]:
    for idx in range(0, len(items), size):
        yield items[idx : idx + size]


def get_client() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise SystemExit("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in backend/.env")
    return create_client(url, key)


def upsert_batches(
    client: Client,
    table: str,
    rows: list[dict[str, Any]],
    on_conflict: str,
) -> int:
    inserted = 0
    total = len(rows)
    for batch in chunked(rows, BATCH_SIZE):
        try:
            client.table(table).upsert(batch, on_conflict=on_conflict).execute()
            inserted += len(batch)
            if inserted % 2000 == 0 or inserted == total:
                print(f"  [{table}] upserted {inserted}/{total} rows...")
        except Exception as exc:
            print(f"[WARN] Batch upsert failed for {table}: {exc}", file=sys.stderr)
            traceback.print_exc()
    return inserted


def fetch_id_map(
    client: Client,
    table: str,
    key_column: str,
) -> dict[str, str]:
    """Fetch ALL rows from table and return {key_column: id} dict."""
    mapping: dict[str, str] = {}
    page = 0
    page_size = 1000
    while True:
        try:
            response = (
                client.table(table)
                .select(f"id,{key_column}")
                .range(page * page_size, (page + 1) * page_size - 1)
                .execute()
            )
            rows = response.data or []
            for row in rows:
                mapping[str(row[key_column])] = str(row["id"])
            if len(rows) < page_size:
                break
            page += 1
        except Exception as exc:
            print(f"[WARN] Failed fetching from {table}: {exc}", file=sys.stderr)
            break
    return mapping

def clear_tables(client: Client) -> None:
    print("Clearing cutoff_history and rank_history...")
    try:
        client.table("cutoff_history").delete().neq(
            "id", "00000000-0000-0000-0000-000000000000"
        ).execute()
        client.table("rank_history").delete().neq(
            "id", "00000000-0000-0000-0000-000000000000"
        ).execute()
        print("Tables cleared.")
    except Exception as exc:
        print(f"[WARN] Could not clear tables: {exc}")


def main() -> None:
    if not CUTOFFS_PATH.exists():
        raise SystemExit(f"Missing {CUTOFFS_PATH}. Run: python scripts/clean_data.py")

    client = get_client()

    # Step 0 — Clear existing history so we start fresh
    clear_tables(client)

    # Step 1 — Load CSVs
    print(f"\nReading {CUTOFFS_PATH}...")
    cutoffs_df = pd.read_csv(CUTOFFS_PATH)
    print(f"Cutoffs rows loaded: {len(cutoffs_df)}")

    ranks_df = None
    if RANKS_PATH.exists():
        print(f"Reading {RANKS_PATH}...")
        ranks_df = pd.read_csv(RANKS_PATH)
        print(f"Ranks rows loaded: {len(ranks_df)}")

    # Step 2 — Seed colleges
    college_rows: dict[str, dict[str, Any]] = {}
    for _, row in cutoffs_df.drop_duplicates(subset=["name_normalized"]).iterrows():
        norm = str(row["name_normalized"]).strip()
        if norm and norm != "nan":
            college_rows[norm] = {
                "name": str(row["college_name"]).strip(),
                "name_normalized": norm,
                "college_type": "unknown",
                "autonomous": False,
                "hostel_available": False,
            }
    college_payload = list(college_rows.values())
    print(f"\nUpserting {len(college_payload)} colleges...")
    upsert_batches(client, "colleges", college_payload, on_conflict="name_normalized")

    # Step 3 — Seed branches
    branch_rows: dict[str, dict[str, Any]] = {}
    for _, row in cutoffs_df.drop_duplicates(subset=["branch_name_normalized"]).iterrows():
        norm = str(row["branch_name_normalized"]).strip()
        if norm and norm != "nan":
            name = str(row["branch_name"]).strip()
            branch_rows[norm] = {
                "name": name,
                "name_normalized": norm,
                "branch_group": classify_branch(name),
            }
    branch_payload = list(branch_rows.values())
    print(f"Upserting {len(branch_payload)} branches...")
    upsert_batches(client, "branches", branch_payload, on_conflict="name_normalized")

    # Step 4 — Fetch ID maps
    print("\nFetching college and branch IDs from Supabase...")
    college_map = fetch_id_map(client, "colleges", "name_normalized")
    branch_map = fetch_id_map(client, "branches", "name_normalized")
    print(f"Fetched {len(college_map)} college IDs, {len(branch_map)} branch IDs")

    # Step 5 — Seed college_branches
    link_keys: set[tuple[str, str]] = set()
    for _, row in cutoffs_df.iterrows():
        c_norm = str(row["name_normalized"])
        b_norm = str(row["branch_name_normalized"])
        if c_norm in college_map and b_norm in branch_map:
            link_keys.add((college_map[c_norm], branch_map[b_norm]))
    link_payload = [{"college_id": cid, "branch_id": bid} for cid, bid in link_keys]
    print(f"Upserting {len(link_payload)} college_branch links...")
    upsert_batches(client, "college_branches", link_payload, on_conflict="college_id,branch_id")

    # Step 6 — Seed cutoff_history (SKIP rows where cutoff_mark is null)
    print(f"\nBuilding cutoff_history records...")
    cutoffs_df = cutoffs_df.dropna(subset=["cutoff_mark"])
    print(f"Rows with valid cutoff_mark: {len(cutoffs_df)}")

    cutoff_payload: list[dict[str, Any]] = []
    skipped_cutoffs = 0
    for row in cutoffs_df.itertuples(index=False):
        college_id = college_map.get(str(row.name_normalized).strip())
        branch_id = branch_map.get(str(row.branch_name_normalized).strip())
        if not college_id or not branch_id:
            skipped_cutoffs += 1
            continue
        mark = safe_float(row.cutoff_mark)
        if mark is None:
            skipped_cutoffs += 1
            continue
        cutoff_payload.append({
            "college_id": college_id,
            "branch_id": branch_id,
            "year": safe_int(row.year),
            "category": str(row.category).strip().upper(),
            "gender": str(row.gender).strip() if pd.notna(row.gender) else "General",
            "cutoff_mark": mark,
        })

    print(f"Valid cutoff records to insert: {len(cutoff_payload)} (skipped: {skipped_cutoffs})")
    print(f"Upserting cutoff_history...")
    upsert_batches(
        client, "cutoff_history", cutoff_payload,
        on_conflict="college_id,branch_id,year,category,gender"
    )

    # Step 7 — Seed rank_history (SKIP rows where last_rank is null)
    if ranks_df is not None and not ranks_df.empty:
        print(f"\nBuilding rank_history records...")
        ranks_df = ranks_df.dropna(subset=["last_rank"])
        print(f"Rows with valid last_rank: {len(ranks_df)}")

        rank_payload: list[dict[str, Any]] = []
        skipped_ranks = 0
        for row in ranks_df.itertuples(index=False):
            college_id = college_map.get(str(row.name_normalized).strip())
            branch_id = branch_map.get(str(row.branch_name_normalized).strip())
            if not college_id or not branch_id:
                skipped_ranks += 1
                continue
            rank_val = safe_int(row.last_rank)
            if rank_val is None:
                skipped_ranks += 1
                continue
            rank_payload.append({
                "college_id": college_id,
                "branch_id": branch_id,
                "year": safe_int(row.year),
                "category": str(row.category).strip().upper(),
                "gender": str(row.gender).strip() if pd.notna(row.gender) else "General",
                "last_rank": rank_val,
            })

        print(f"Valid rank records to insert: {len(rank_payload)} (skipped: {skipped_ranks})")
        print(f"Upserting rank_history...")
        upsert_batches(
            client, "rank_history", rank_payload,
            on_conflict="college_id,branch_id,year,category,gender"
        )

    print("\n" + "=" * 60)
    print(f"Seed pipeline finished.")
    print(f"  Colleges : {len(college_payload)}")
    print(f"  Branches : {len(branch_payload)}")
    print(f"  Cutoffs  : {len(cutoff_payload)}")
    if ranks_df is not None:
        print(f"  Ranks    : {len(rank_payload)}")
    print("=" * 60)


def classify_branch(name: str) -> str:
    n = name.lower()
    if any(x in n for x in ["computer", "cse", "information", "software", "data science", "artificial intelligence"]):
        return "Computer Science"
    elif any(x in n for x in ["electronics", "ece", "eee", "electrical", "vlsi", "communication"]):
        return "Electronics"
    elif any(x in n for x in ["mechanical", "automobile", "production", "manufacturing"]):
        return "Mechanical"
    elif any(x in n for x in ["civil", "structural", "construction"]):
        return "Civil"
    elif any(x in n for x in ["chemical", "petroleum", "plastics"]):
        return "Chemical"
    elif any(x in n for x in ["bio", "biotech", "genetic"]):
        return "Biotechnology"
    return "Others"


if __name__ == "__main__":
    main()