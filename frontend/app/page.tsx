import Link from "next/link";

import { Footer } from "@/components/layout/Footer";
import { Navbar } from "@/components/layout/Navbar";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-16">
        <h1 className="font-display text-4xl font-semibold tracking-tight text-primary md:text-5xl">
          TNEA AI Counselling Assistant
        </h1>
        <p className="max-w-2xl text-lg text-muted-foreground">
          Day 1 scaffolding is complete. Upcoming phases will connect Supabase data, predictions, and the Gemini-powered
          chat experience.
        </p>
        <div className="flex flex-wrap gap-3">
          <Link
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground shadow-sm transition hover:opacity-90"
            href="/chat"
          >
            Open chat shell
          </Link>
          <Link className="rounded-md border border-input px-4 py-2 text-sm font-medium shadow-sm" href="/colleges">
            Browse colleges
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
