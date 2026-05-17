import { PageShell } from "@/components/layout/PageShell";

type CollegeDetailProps = {
  params: Promise<{ id: string }>;
};

export default async function CollegeDetailPage(props: CollegeDetailProps) {
  const params = await props.params;

  return (
    <PageShell
      title={`College ${params.id}`}
      description="Dynamic route placeholder — SSR fetch via FastAPI + Supabase joins will populate this view."
    />
  );
}
