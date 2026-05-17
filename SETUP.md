# TNEA AI Counselling Assistant — Day 1 Setup

This guide walks through provisioning Supabase + Firebase, applying the SQL schema, loading the Kaggle dataset, and bootstrapping the FastAPI + Next.js shells.

---

## 1. Supabase project & API keys

1. Visit https://supabase.com and sign in.
2. Click **New project**, choose an organization, enter a strong database password, pick the **Mumbai** region (closest to Tamil Nadu for latency), and wait until provisioning completes.
3. Open **Project Settings → API** and copy:
   - **Project URL** → `SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_URL`
   - **anon public** key → `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - **service_role** secret → `SUPABASE_SERVICE_ROLE_KEY` (never expose to browsers or Git)
4. Open **Authentication → Providers → Email** and enable email/password or magic links depending on your UX preference (Day 1 only needs the keys present).

---

## 2. Apply the SQL schema

1. Inside Supabase Studio open **SQL → New query**.
2. Paste the entire contents of `supabase/schema.sql` from this repository.
3. Click **Run**. Confirm tables appear under **Table Editor** (`colleges`, `branches`, `cutoff_history`, etc.).
4. Verify Row Level Security toggles are enabled on each application table (Supabase UI shows a shield icon).

---

## 3. Firebase project & browser SDK config

1. Visit https://console.firebase.google.com and click **Add project**.
2. Disable Google Analytics if you do not need it (optional).
3. Navigate to **Build → Storage → Get started**, accept the default security rules for now (tighten before production).
4. Visit **Project settings → General → Your apps → Web app**, register an app, and copy the Firebase SDK snippet values into `frontend/.env.local`:
   - `NEXT_PUBLIC_FIREBASE_API_KEY`
   - `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN`
   - `NEXT_PUBLIC_FIREBASE_PROJECT_ID`
   - `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET`
   - `NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID`
   - `NEXT_PUBLIC_FIREBASE_APP_ID`
5. Still under **Project settings → Service accounts**, click **Generate new private key** and save the JSON safely on disk. Point `FIREBASE_CREDENTIALS_PATH` in `backend/.env` to this file so FastAPI can mint Firebase Admin credentials.

---

## 4. Google Gemini API key

1. Visit https://aistudio.google.com (or Google AI Studio) and create an API key with access to **Gemini Flash** models.
2. Place the key in `backend/.env` as `GEMINI_API_KEY`.
3. Optionally mirror `NEXT_PUBLIC_GEMINI_API_KEY` only if you intentionally call Gemini directly from the browser (prefer proxying through FastAPI later).

---

## 5. Kaggle credentials for dataset downloads

1. Sign in to https://www.kaggle.com, open **Account → Create New API Token** — this downloads `kaggle.json`.
2. On macOS/Linux move it to `~/.kaggle/kaggle.json` and `chmod 600`.
3. On Windows place it under `%USERPROFILE%\.kaggle\kaggle.json`.
4. Alternatively export environment variables `KAGGLE_USERNAME` and `KAGGLE_KEY` using values from the JSON file.

---

## 6. Python tooling & ETL scripts

All commands assume PowerShell or bash:

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate        # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
pip install -r scripts/requirements_scripts.txt
```

Run scripts **from the `backend` directory** so imports resolve consistently:

1. `python -m scripts.download_dataset` — downloads `aashinap/tnea-cutoff-dataset-2020-2025` via `kagglehub` and prints CSV paths.
2. Copy the downloaded CSV files into `backend/data/raw/`.
3. `python -m scripts.explore_data` — sanity-check columns before cleaning.
4. `python -m scripts.clean_data` — writes normalized CSVs under `backend/data/cleaned/` plus `_all.cleaned.csv`.
5. Populate `backend/.env` with Supabase keys (service role required for bulk upserts).
6. `python -m scripts.seed_database` — upserts colleges/branches/links/cutoffs (safe to rerun).
7. `python -m scripts.verify_seed` — prints counts and sample sanity checks.

---

## 7. FastAPI backend

```bash
cd backend
pip install -r requirements.txt
copy .env.example not applicable # fill backend/.env manually
uvicorn main:app --reload
```

Defaults:

- Swagger UI → http://127.0.0.1:8000/docs
- Health → http://127.0.0.1:8000/health

Set `CORS_ALLOWED_ORIGINS=http://localhost:3000` during local development.

---

## 8. Next.js frontend

```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:3000 — you should see the placeholder landing screen.

---

## 9. Verification checklist

- [ ] Supabase tables exist and RLS policies are enabled.
- [ ] `scripts.verify_seed` prints non-zero counts after seeding.
- [ ] FastAPI `/health` responds with `{ "status": "ok", ... }`.
- [ ] Swagger `/docs` loads all routers.
- [ ] Next.js dev server renders every route under `app/` without build errors.
- [ ] Browser console shows no missing env warnings once `.env.local` is populated.

---

## Operational notes

- Only the Supabase **service role** key may run bulk imports (`seed_database.py`). Rotate it if leaked.
- Firebase Admin credentials must never ship to the frontend — keep them on the FastAPI host only.
- The Gemini key should eventually live exclusively on the backend to prevent quota theft.
