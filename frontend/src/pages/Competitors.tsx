import { FormEvent, useState } from "react";
import { Plus, TrendingUp } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { Field } from "../components/ui/Field";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { PageHeader } from "../components/ui/PageHeader";
import { useAddCompetitor, useCompetitors } from "../api/queries";
import type { UUID } from "../api/types";

export default function Competitors() {
  const [websiteId, setWebsiteId] = useState<UUID | undefined>();
  const [label, setLabel] = useState("");
  const [url, setUrl] = useState("");
  const competitors = useCompetitors(websiteId);
  const addCompetitor = useAddCompetitor();

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!websiteId || !url.trim()) return;
    await addCompetitor.mutateAsync({ websiteId, competitor_url: url.trim(), label: label.trim() || undefined });
    setUrl("");
    setLabel("");
  };

  return (
    <>
      <PageHeader eyebrow="Competitors" title="Reference sites for comparative scans." description="Manage competitor URLs associated with a website. Benchmarking logic remains in backend audits." />
      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} />
      </GlassPanel>
      <GlassPanel strong className="mb-6 p-5">
        <form className="grid gap-4 md:grid-cols-[1fr_1fr_auto]" onSubmit={submit}>
          <Field label="Label" value={label} onChange={(event) => setLabel(event.target.value)} placeholder="Primary rival" />
          <Field label="Competitor URL" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://competitor.com" />
          <div className="flex items-end">
            <Button className="w-full" variant="primary" disabled={!websiteId || addCompetitor.isPending} icon={<Plus aria-hidden className="h-4 w-4" />}>Add</Button>
          </div>
        </form>
      </GlassPanel>
      {competitors.isLoading ? <LoadingState label="Loading competitors" /> : null}
      {!competitors.isLoading && competitors.data?.length ? (
        <div className="grid gap-4 lg:grid-cols-3">
          {competitors.data.map((competitor) => (
            <GlassPanel key={competitor.id} className="interactive-lift p-5">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-2xl bg-aqua-400/14 text-aqua-500">
                <TrendingUp aria-hidden className="h-5 w-5" />
              </div>
              <h2 className="text-lg font-semibold text-frost-900">{competitor.label || "Competitor"}</h2>
              <p className="mt-2 break-all text-sm text-frost-600">{competitor.competitor_url}</p>
            </GlassPanel>
          ))}
        </div>
      ) : null}
      {!competitors.isLoading && !competitors.data?.length ? (
        <EmptyState
          title="No competitors configured"
          description="Add competitor URLs above to support comparative benchmarking audits."
          action={
            <Button
              variant="primary"
              icon={<Plus aria-hidden className="h-4 w-4" />}
              onClick={() => {
                const el = document.querySelector("input[placeholder*='competitor']") as HTMLInputElement;
                el?.focus();
              }}
            >
              Add First Competitor
            </Button>
          }
        />
      ) : null}
    </>
  );
}
