"use client";

import { PageShell } from "@/components/layout/PageShell";
import { useColleges } from "@/hooks/useColleges";

export default function CollegesPage() {
  const colleges = useColleges();

  return (
    <PageShell
      title="Colleges directory"
      description="Public Supabase rows power this grid once the FastAPI repository layer is implemented."
    >
      <div className="text-sm text-muted-foreground">
        Status: {colleges.isFetching ? "loading" : "idle"} · Rows: {colleges.data?.length ?? 0}
      </div>
    </PageShell>
  );
}
