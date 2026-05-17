import type { ReactNode } from "react";

import { Footer } from "@/components/layout/Footer";
import { Navbar } from "@/components/layout/Navbar";

type PageShellProps = {
  title: string;
  description?: string;
  children?: ReactNode;
};

export function PageShell({ title, description, children }: PageShellProps) {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-4 px-4 py-12">
        <h1 className="font-display text-3xl font-semibold text-primary">{title}</h1>
        {description ? <p className="text-muted-foreground">{description}</p> : null}
        {children}
      </main>
      <Footer />
    </div>
  );
}
