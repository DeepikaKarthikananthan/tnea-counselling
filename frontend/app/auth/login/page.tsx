import Link from "next/link";

import { PageShell } from "@/components/layout/PageShell";

export default function LoginPage() {
  return (
    <PageShell
      title="Login"
      description="Supabase Auth handles credentials — hook up magic links or OAuth in the auth milestone."
    >
      <Link className="text-sm font-medium text-secondary underline" href="/auth/register">
        Need an account?
      </Link>
    </PageShell>
  );
}
