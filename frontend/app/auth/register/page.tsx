import Link from "next/link";

import { PageShell } from "@/components/layout/PageShell";

export default function RegisterPage() {
  return (
    <PageShell
      title="Create student profile"
      description="Registration triggers Supabase Auth plus the public.users mirror row via database trigger."
    >
      <Link className="text-sm font-medium text-secondary underline" href="/auth/login">
        Already registered?
      </Link>
    </PageShell>
  );
}
