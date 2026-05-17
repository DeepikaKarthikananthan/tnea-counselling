"use client";

import { useMutation } from "@tanstack/react-query";

import { apiClient } from "@/lib/api";
import type { PredictionResult } from "@/types";

type PredictionPayload = {
  cutoff_mark: number;
  category?: string;
  year?: number;
  district?: string;
  branch?: string;
};

type PredictionApiResponse = {
  results: Array<Record<string, unknown>>;
  query_summary: string;
};

async function postPrediction(payload: PredictionPayload): Promise<PredictionResult> {
  const response = await apiClient.post<PredictionApiResponse>("/api/predict", {
    cutoff_mark: payload.cutoff_mark,
    category: payload.category ?? "OC",
    year: payload.year ?? 2025,
    district: payload.district,
    branch: payload.branch,
  });
  const body = response.data;
  return {
    headline: body.query_summary,
    colleges: [],
    branches: [],
    metadata: { result_count: body.results?.length ?? 0 },
  };
}

export function usePrediction() {
  return useMutation({
    mutationKey: ["prediction"],
    mutationFn: postPrediction,
  });
}
