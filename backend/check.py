import os
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client

load_dotenv(Path(".env"))
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))

# Count each category directly
for cat in ["OC", "BC", "BCM", "MBC", "SC", "SCA", "ST"]:
    r = client.table("cutoff_history")\
        .select("id", count="exact")\
        .eq("category", cat)\
        .execute()
    print(f"{cat}: {r.count} rows")

# Count each year directly
for yr in [2020, 2021, 2022, 2023, 2024, 2025]:
    r = client.table("cutoff_history")\
        .select("id", count="exact")\
        .eq("year", yr)\
        .execute()
    print(f"{yr}: {r.count} rows")