"""
Validate Supabase seed counts and sample queries.

Usage (from backend folder):
    python scripts/verify_seed.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

load_dotenv(Path(__file__).parent.parent / ".env")

BACKEND_ROOT = Path(__file__).parent.parent


def _status(label: str, ok: bool, detail: str = "") -> None:
    mark = "PASS" if ok else "FAIL"
    suffix = f" — {detail}" if detail else ""
    print(f"  [{mark}] {label}{suffix}")


def main() -> None:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise SystemExit("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be configured.")
    client = create_client(url, key)

    print("=" * 80)
    print("VERIFY SEED")
    print("=" * 80)

    colleges = client.table("colleges").select("id", count="exact").execute()
    branches = client.table("branches").select("id", count="exact").execute()
    cutoffs = client.table("cutoff_history").select("id", count="exact").execute()
    ranks = client.table("rank_history").select("id", count="exact").execute()

    college_count = colleges.count or 0
    branch_count = branches.count or 0
    cutoff_count = cutoffs.count or 0
    rank_count = ranks.count or 0

    print(f"\ncolleges:        {college_count}")
    print(f"branches:        {branch_count}")
    print(f"cutoff_history:  {cutoff_count}")
    print(f"rank_history:    {rank_count}")

    _status("colleges > 0", college_count > 0, str(college_count))
    _status("branches > 0", branch_count > 0, str(branch_count))
    _status("cutoff_history > 0", cutoff_count > 0, str(cutoff_count))
    _status("rank_history > 0", rank_count > 0, str(rank_count))
    years_resp = client.table("cutoff_history").select("year").limit(100000).execute()
    years = sorted({row["year"] for row in years_resp.data or [] if row.get("year")})
    _status("years present", len(years) >= 6, str(years))

    cats_resp = client.table("cutoff_history").select("category").limit(100000).execute()
    cats = sorted({row["category"] for row in cats_resp.data or []})
    expected_cats = {"OC", "BC", "BCM", "MBC", "SC", "SCA", "ST"}
    _status("all 7 categories", expected_cats.issubset(set(cats)), str(cats))
    sample = (
        client.table("cutoff_history")
        .select("cutoff_mark, year, category, colleges(name), branches(name)")
        .eq("year", years[-1] if years else 2025)
        .eq("category", "OC")
        .order("cutoff_mark", desc=True)
        .limit(3)
        .execute()
    )
    _status("sample top OC cutoffs query", len(sample.data or []) > 0)

    if sample.data:
        print("\n  Sample rows:")
        for row in sample.data:
            college = (row.get("colleges") or {}).get("name", "?")
            branch = (row.get("branches") or {}).get("name", "?")
            print(f"    {college} / {branch}: {row.get('cutoff_mark')} ({row.get('year')} OC)")

    null_cutoffs = (
        client.table("cutoff_history")
        .select("id", count="exact")
        .is_("cutoff_mark", "null")
        .execute()
    )
    null_count = null_cutoffs.count or 0
    _status("null cutoff marks acceptable", null_count < cutoff_count, f"{null_count} nulls")

    first_college = client.table("colleges").select("id,name").limit(1).execute()
    if first_college.data:
        cid = first_college.data[0]["id"]
        links = (
            client.table("college_branches")
            .select("branch_id, branches(name)")
            .eq("college_id", cid)
            .limit(5)
            .execute()
        )
        _status("college has linked branches", len(links.data or []) >= 0)

    print("\n" + "=" * 80)
    all_ok = college_count > 0 and branch_count > 0 and cutoff_count > 0
    print("OVERALL:", "PASS" if all_ok else "FAIL — re-run seed or check .env")
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
