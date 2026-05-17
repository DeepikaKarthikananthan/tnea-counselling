"use client";

import { PageShell } from "@/components/layout/PageShell";
import { usePrediction } from "@/hooks/usePrediction";

export default function PredictPage() {
  const prediction = usePrediction();

  return (
    <PageShell
      title="Cutoff & rank predictions"
      description="FastAPI will orchestrate eligibility queries against Supabase in upcoming milestones."
    >
      <button
        className="w-fit rounded-md bg-secondary px-4 py-2 text-sm font-medium text-secondary-foreground shadow-sm transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
        disabled={prediction.isPending}
        onClick={() =>
          prediction.mutate({
            cutoff_mark: 180,
            category: "OC",
          })
        }
        type="button"
      >
        Trigger sample prediction call
      </button>
      {prediction.data ? (
        <pre className="max-h-96 overflow-auto rounded-md bg-muted p-4 text-xs">{JSON.stringify(prediction.data, null, 2)}</pre>
      ) : null}
    </PageShell>
  );
}
