import Link from "next/link";

import { PageShell } from "@/components/layout/PageShell";

export default function DashboardPage() {
  return (
    <PageShell
      title="Student dashboard"
      description="Protected routes will require Supabase session cookies plus optional FastAPI JWT verification."
    >
      <div className="flex flex-col gap-3 text-sm">
        <Link className="font-medium text-primary underline" href="/dashboard/saved-colleges">
          Saved colleges
        </Link>
        <Link className="font-medium text-primary underline" href="/dashboard/saved-predictions">
          Saved predictions
        </Link>
      </div>
    </PageShell>
  );
}
