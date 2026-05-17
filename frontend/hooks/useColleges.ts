"use client";

import { useQuery } from "@tanstack/react-query";

import { apiClient } from "@/lib/api";
import type { College } from "@/types";

type CollegeListApiResponse = {
  colleges: Array<{
    id: string;
    name: string;
    name_normalized: string;
    district: string | null;
    college_type: string | null;
    autonomous: boolean | null;
    naac_grade: string | null;
  }>;
};

async function fetchColleges(): Promise<College[]> {
  try {
    const response = await apiClient.get<CollegeListApiResponse>("/api/colleges");
    return (response.data.colleges ?? []).map((c) => ({
      id: c.id,
      college_code: c.name_normalized,
      name: c.name,
      district: c.district,
      college_type: c.college_type,
      autonomous: c.autonomous,
      naac_grade: c.naac_grade,
      established_year: null,
      total_seats: null,
    }));
  } catch {
    return [];
  }
}

export function useColleges() {
  return useQuery({
    queryKey: ["colleges"],
    queryFn: fetchColleges,
    staleTime: 60_000,
  });
}
