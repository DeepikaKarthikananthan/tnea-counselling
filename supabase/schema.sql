-- =============================================================================
-- TNEA AI Counselling Assistant — complete schema (paste into Supabase SQL Editor)
-- =============================================================================

-- colleges
CREATE TABLE IF NOT EXISTS colleges (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  name_normalized text NOT NULL,
  district text,
  college_type text DEFAULT 'unknown' CHECK (college_type IN ('government','government_aided','private','deemed','unknown')),
  autonomous boolean DEFAULT false,
  naac_grade text,
  established_year integer,
  address text,
  website text,
  phone text,
  hostel_available boolean DEFAULT false,
  placement_percentage numeric(5,2),
  avg_package_lpa numeric(5,2),
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now(),
  CONSTRAINT colleges_name_normalized_key UNIQUE (name_normalized)
);

-- branches
CREATE TABLE IF NOT EXISTS branches (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  name_normalized text NOT NULL,
  short_name text,
  branch_group text CHECK (branch_group IN ('Computer Science','Electronics','Mechanical','Civil','Chemical','Biotechnology','Others')),
  created_at timestamptz DEFAULT now(),
  CONSTRAINT branches_name_normalized_key UNIQUE (name_normalized)
);

-- college_branches
CREATE TABLE IF NOT EXISTS college_branches (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  college_id uuid NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
  branch_id uuid NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  total_seats integer,
  fees_per_year numeric(10,2),
  created_at timestamptz DEFAULT now(),
  CONSTRAINT college_branches_unique UNIQUE (college_id, branch_id)
);

-- cutoff_history
CREATE TABLE IF NOT EXISTS cutoff_history (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  college_id uuid NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
  branch_id uuid NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  year integer NOT NULL CHECK (year >= 2020 AND year <= 2030),
  category text NOT NULL CHECK (category IN ('OC','BC','BCM','MBC','SC','SCA','ST')),
  gender text NOT NULL DEFAULT 'General' CHECK (gender IN ('Boys','Girls','General')),
  cutoff_mark numeric(5,2) CHECK (cutoff_mark >= 0 AND cutoff_mark <= 200),
  created_at timestamptz DEFAULT now(),
  CONSTRAINT cutoff_history_unique UNIQUE (college_id, branch_id, year, category, gender)
);

-- rank_history
CREATE TABLE IF NOT EXISTS rank_history (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  college_id uuid NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
  branch_id uuid NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  year integer NOT NULL CHECK (year >= 2020 AND year <= 2030),
  category text NOT NULL CHECK (category IN ('OC','BC','BCM','MBC','SC','SCA','ST')),
  gender text NOT NULL DEFAULT 'General' CHECK (gender IN ('Boys','Girls','General')),
  last_rank integer,
  created_at timestamptz DEFAULT now(),
  CONSTRAINT rank_history_unique UNIQUE (college_id, branch_id, year, category, gender)
);

-- users
CREATE TABLE IF NOT EXISTS users (
  id uuid PRIMARY KEY,
  email text UNIQUE NOT NULL,
  full_name text,
  phone text,
  category text CHECK (category IN ('OC','BC','BCM','MBC','SC','SCA','ST')),
  gender text CHECK (gender IN ('Boys','Girls')),
  district text,
  cutoff_mark numeric(5,2),
  rank integer,
  preferred_branch text,
  role text DEFAULT 'student' CHECK (role IN ('student','admin')),
  profile_photo_url text,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- saved_colleges
CREATE TABLE IF NOT EXISTS saved_colleges (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  college_id uuid NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
  notes text,
  created_at timestamptz DEFAULT now(),
  CONSTRAINT saved_colleges_unique UNIQUE (user_id, college_id)
);

-- saved_predictions
CREATE TABLE IF NOT EXISTS saved_predictions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  query_type text NOT NULL,
  input_params jsonb NOT NULL DEFAULT '{}',
  result_summary jsonb NOT NULL DEFAULT '[]',
  created_at timestamptz DEFAULT now()
);

-- chat_history
CREATE TABLE IF NOT EXISTS chat_history (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid REFERENCES users(id) ON DELETE SET NULL,
  session_id text NOT NULL,
  role text NOT NULL CHECK (role IN ('user','assistant')),
  content text NOT NULL,
  context_used jsonb DEFAULT '{}',
  created_at timestamptz DEFAULT now()
);

-- counselling_info
CREATE TABLE IF NOT EXISTS counselling_info (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  topic text UNIQUE NOT NULL,
  content_en text NOT NULL,
  content_ta text,
  updated_at timestamptz DEFAULT now()
);

-- INDEXES
CREATE INDEX IF NOT EXISTS idx_cutoff_college ON cutoff_history(college_id);
CREATE INDEX IF NOT EXISTS idx_cutoff_branch ON cutoff_history(branch_id);
CREATE INDEX IF NOT EXISTS idx_cutoff_year ON cutoff_history(year);
CREATE INDEX IF NOT EXISTS idx_cutoff_category ON cutoff_history(category);
CREATE INDEX IF NOT EXISTS idx_cutoff_mark ON cutoff_history(cutoff_mark);
CREATE INDEX IF NOT EXISTS idx_cutoff_composite ON cutoff_history(college_id, branch_id, year);
CREATE INDEX IF NOT EXISTS idx_cutoff_cat_year_mark ON cutoff_history(category, year, cutoff_mark);
CREATE INDEX IF NOT EXISTS idx_rank_college ON rank_history(college_id);
CREATE INDEX IF NOT EXISTS idx_rank_branch ON rank_history(branch_id);
CREATE INDEX IF NOT EXISTS idx_rank_year ON rank_history(year);
CREATE INDEX IF NOT EXISTS idx_rank_category ON rank_history(category);
CREATE INDEX IF NOT EXISTS idx_colleges_district ON colleges(district);
CREATE INDEX IF NOT EXISTS idx_colleges_type ON colleges(college_type);
CREATE INDEX IF NOT EXISTS idx_colleges_normalized ON colleges(name_normalized);
CREATE INDEX IF NOT EXISTS idx_branches_normalized ON branches(name_normalized);
CREATE INDEX IF NOT EXISTS idx_branches_group ON branches(branch_group);
CREATE INDEX IF NOT EXISTS idx_cb_college ON college_branches(college_id);
CREATE INDEX IF NOT EXISTS idx_cb_branch ON college_branches(branch_id);
CREATE INDEX IF NOT EXISTS idx_chat_user ON chat_history(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_session ON chat_history(session_id);
CREATE INDEX IF NOT EXISTS idx_saved_colleges_user ON saved_colleges(user_id);
CREATE INDEX IF NOT EXISTS idx_saved_predictions_user ON saved_predictions(user_id);

-- UPDATED_AT TRIGGER
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ language 'plpgsql';

DROP TRIGGER IF EXISTS update_colleges_updated_at ON colleges;
CREATE TRIGGER update_colleges_updated_at
  BEFORE UPDATE ON colleges
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_users_updated_at ON users;
CREATE TRIGGER update_users_updated_at
  BEFORE UPDATE ON users
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ROW LEVEL SECURITY
ALTER TABLE colleges ENABLE ROW LEVEL SECURITY;
ALTER TABLE branches ENABLE ROW LEVEL SECURITY;
ALTER TABLE college_branches ENABLE ROW LEVEL SECURITY;
ALTER TABLE cutoff_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE rank_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE counselling_info ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE saved_colleges ENABLE ROW LEVEL SECURITY;
ALTER TABLE saved_predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_history ENABLE ROW LEVEL SECURITY;

-- Public read policies
DROP POLICY IF EXISTS "public_read_colleges" ON colleges;
CREATE POLICY "public_read_colleges" ON colleges FOR SELECT USING (true);

DROP POLICY IF EXISTS "public_read_branches" ON branches;
CREATE POLICY "public_read_branches" ON branches FOR SELECT USING (true);

DROP POLICY IF EXISTS "public_read_college_branches" ON college_branches;
CREATE POLICY "public_read_college_branches" ON college_branches FOR SELECT USING (true);

DROP POLICY IF EXISTS "public_read_cutoff_history" ON cutoff_history;
CREATE POLICY "public_read_cutoff_history" ON cutoff_history FOR SELECT USING (true);

DROP POLICY IF EXISTS "public_read_rank_history" ON rank_history;
CREATE POLICY "public_read_rank_history" ON rank_history FOR SELECT USING (true);

DROP POLICY IF EXISTS "public_read_counselling_info" ON counselling_info;
CREATE POLICY "public_read_counselling_info" ON counselling_info FOR SELECT USING (true);

-- User own data policies
DROP POLICY IF EXISTS "users_own_row_select" ON users;
CREATE POLICY "users_own_row_select" ON users FOR SELECT USING (auth.uid() = id);

DROP POLICY IF EXISTS "users_own_row_update" ON users;
CREATE POLICY "users_own_row_update" ON users FOR UPDATE USING (auth.uid() = id);

DROP POLICY IF EXISTS "users_insert_own" ON users;
CREATE POLICY "users_insert_own" ON users FOR INSERT WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "saved_colleges_own_select" ON saved_colleges;
CREATE POLICY "saved_colleges_own_select" ON saved_colleges FOR SELECT USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "saved_colleges_own_insert" ON saved_colleges;
CREATE POLICY "saved_colleges_own_insert" ON saved_colleges FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "saved_colleges_own_delete" ON saved_colleges;
CREATE POLICY "saved_colleges_own_delete" ON saved_colleges FOR DELETE USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "saved_predictions_own_select" ON saved_predictions;
CREATE POLICY "saved_predictions_own_select" ON saved_predictions FOR SELECT USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "saved_predictions_own_insert" ON saved_predictions;
CREATE POLICY "saved_predictions_own_insert" ON saved_predictions FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "saved_predictions_own_delete" ON saved_predictions;
CREATE POLICY "saved_predictions_own_delete" ON saved_predictions FOR DELETE USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "chat_history_own_select" ON chat_history;
CREATE POLICY "chat_history_own_select" ON chat_history FOR SELECT USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "chat_history_own_insert" ON chat_history;
CREATE POLICY "chat_history_own_insert" ON chat_history FOR INSERT WITH CHECK (auth.uid() = user_id OR user_id IS NULL);

-- Service role bypass (backend uses service_role key, bypasses RLS automatically)
