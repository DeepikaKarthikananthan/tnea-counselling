export function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t bg-card py-6 text-sm text-muted-foreground">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 md:flex-row md:items-center md:justify-between">
        <p>© {year} TNEA AI Counselling Assistant — Tamil Nadu Engineering Admissions tooling.</p>
        <p className="text-xs">
          Data hosted on Supabase. File uploads use Supabase Storage.
        </p>
      </div>
    </footer>
  );
}
