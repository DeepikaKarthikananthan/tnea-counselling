export interface College {
  id: string;
  college_code: string;
  name: string;
  district: string | null;
  college_type: string | null;
  autonomous: boolean | null;
  naac_grade: string | null;
  established_year: number | null;
  total_seats: number | null;
}

export interface Branch {
  id: string;
  branch_code: string;
  name: string;
  short_name: string | null;
  branch_group: string | null;
  duration_years: number | null;
}

export interface CutoffHistory {
  id: string;
  college_id: string;
  branch_id: string;
  year: number;
  category: string;
  gender: string | null;
  cutoff_mark: number | null;
  total_allotted: number | null;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string | null;
  category: string | null;
  gender: string | null;
  district: string | null;
  cutoff_mark: number | null;
  rank: number | null;
  preferred_branch: string | null;
  role: "student" | "admin";
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface PredictionResult {
  headline: string;
  colleges: College[];
  branches: Branch[];
  metadata: Record<string, string | number | boolean | null>;
}

export interface AnalyticsData {
  label: string;
  value: number;
  trend?: "up" | "down" | "flat";
}
