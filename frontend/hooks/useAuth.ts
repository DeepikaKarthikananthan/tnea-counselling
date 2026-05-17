"use client";

import { useEffect, useMemo, useState } from "react";

import type { UserProfile } from "@/types";
import { getSupabaseBrowserClient } from "@/lib/supabase";

type AuthStatus = "loading" | "signed_out" | "signed_in";

export function useAuth() {
  const client = useMemo(() => getSupabaseBrowserClient(), []);
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [sessionEmail, setSessionEmail] = useState<string | null>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);

  useEffect(() => {
    let active = true;

    void client.auth.getSession().then(({ data }) => {
      if (!active) return;
      const session = data.session;
      if (!session) {
        setStatus("signed_out");
        setSessionEmail(null);
        setProfile(null);
        return;
      }

      setStatus("signed_in");
      setSessionEmail(session.user.email ?? null);

      setProfile({
        id: session.user.id,
        email: session.user.email ?? "",
        full_name:
          typeof session.user.user_metadata?.full_name === "string"
            ? session.user.user_metadata.full_name
            : null,
        category: null,
        gender: null,
        district: null,
        cutoff_mark: null,
        rank: null,
        preferred_branch: null,
        role: "student",
      });
    });

    const listener = client.auth.onAuthStateChange((_event, session) => {
      if (!session) {
        setStatus("signed_out");
        setSessionEmail(null);
        setProfile(null);
        return;
      }
      setStatus("signed_in");
      setSessionEmail(session.user.email ?? null);
    });

    return () => {
      active = false;
      listener.data.subscription.unsubscribe();
    };
  }, [client]);

  return {
    status,
    sessionEmail,
    profile,
    client,
  };
}
