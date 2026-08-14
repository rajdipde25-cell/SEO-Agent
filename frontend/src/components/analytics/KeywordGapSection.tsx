import { useMemo, useState } from "react";
import { Swords } from "lucide-react";
import { DataTable, Column } from "../ui/DataTable";
import { EmptyState } from "../ui/EmptyState";
import { GlassPanel } from "../ui/GlassPanel";
import { LoadingState } from "../ui/LoadingState";
import { MetricCard } from "../ui/MetricCard";
import { SelectField } from "../ui/Field";
import { StatusBadge } from "../ui/StatusBadge";
import { useCompetitors, useKeywordGap } from "../../api/queries";
import type { ApiProblem, KeywordGapItem, UUID } from "../../api/types";

const gapColumns: Column<KeywordGapItem>[] = [
  { key: "keyword", label: "Keyword", sortable: true },
  {
    key: "gap_type",
    label: "Status",
    render: (row) => <StatusBadge value={row.gap_type} />
  },
  {
    key: "our_position",
    label: "Our Position",
    sortable: true,
    render: (row) => row.our_position ?? "Not ranking"
  },
  {
    key: "competitor_position",
    label: "Competitor Position",
    sortable: true,
    render: (row) => row.competitor_position ?? "Not ranking"
  },
  {
    key: "search_volume",
    label: "Search Volume",
    sortable: true,
    render: (row) => (row.search_volume != null ? row.search_volume.toLocaleString() : "—")
  },
  { key: "cpc", label: "CPC", render: (row) => (row.cpc != null ? `$${row.cpc.toFixed(2)}` : "—") }
];

function is503(error: unknown): error is ApiProblem {
  return Boolean(error && typeof error === "object" && (error as ApiProblem).status === 503);
}

/** SEMrush's "Keyword Gap" tool: compares this website's organic keywords
 * against a competitor's, live (not cached), scoped to one competitor at a
 * time via the dropdown below the header. */
export function KeywordGapSection({ websiteId }: { websiteId?: UUID }) {
  const competitors = useCompetitors(websiteId);
  const gap = useKeywordGap(websiteId);
  const [competitorUrl, setCompetitorUrl] = useState<string>("");
  const [search, setSearch] = useState("");

  const selected = useMemo(() => {
    if (!gap.data?.length) return undefined;
    return competitorUrl ? gap.data.find((entry) => entry.competitor_url === competitorUrl) : gap.data[0];
  }, [gap.data, competitorUrl]);

  const filteredItems = (selected?.items || []).filter((item) =>
    item.keyword.toLowerCase().includes(search.toLowerCase())
  );

  const counts = useMemo(() => {
    const items = selected?.items || [];
    return {
      missing: items.filter((item) => item.gap_type === "missing").length,
      weaker: items.filter((item) => item.gap_type === "weaker").length,
      stronger: items.filter((item) => item.gap_type === "stronger").length
    };
  }, [selected]);

  if (!websiteId) return null;

  if (!competitors.isLoading && !competitors.data?.length) {
    return (
      <div>
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
          <Swords aria-hidden className="h-4 w-4" /> Keyword Gap
        </h2>
        <EmptyState
          title="No competitors configured"
          description="Add a competitor on the Competitors page to compare keyword rankings side by side."
        />
      </div>
    );
  }

  const notConfiguredError = is503(gap.error) ? (gap.error as ApiProblem) : undefined;

  return (
    <div>
      <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
        <Swords aria-hidden className="h-4 w-4" /> Keyword Gap
      </h2>

      {competitors.isLoading || gap.isLoading ? (
        <LoadingState label="Comparing keyword rankings" />
      ) : notConfiguredError ? (
        <EmptyState
          title="DataForSEO isn't connected yet"
          description={
            notConfiguredError.message ||
            "Add dataforseo_login and dataforseo_password in Settings to compare keyword rankings against competitors."
          }
        />
      ) : !gap.data?.length ? (
        <EmptyState
          title="No comparison data yet"
          description="DataForSEO didn't return a keyword overlap for the configured competitors. Try again shortly."
        />
      ) : (
        <>
          <GlassPanel className="mb-4 p-5">
            <SelectField
              label="Competitor"
              value={selected?.competitor_url || ""}
              onChange={(event) => setCompetitorUrl(event.target.value)}
              className="max-w-md"
            >
              {gap.data.map((entry) => (
                <option key={entry.competitor_url} value={entry.competitor_url}>
                  {entry.competitor_url}
                </option>
              ))}
            </SelectField>
          </GlassPanel>

          <div className="mb-4 grid gap-4 sm:grid-cols-3">
            <MetricCard label="Missing Keywords" value={counts.missing} hint="Competitor ranks, you don't" />
            <MetricCard label="Weaker Positions" value={counts.weaker} hint="Competitor outranks you" />
            <MetricCard label="Stronger Positions" value={counts.stronger} hint="You outrank the competitor" />
          </div>

          <DataTable
            columns={gapColumns}
            data={filteredItems}
            getRowKey={(row, index) => `${row.keyword}-${index}`}
            searchPlaceholder="Search keywords"
            searchValue={search}
            onSearchChange={setSearch}
            emptyLabel="No overlapping or gap keywords found for this competitor."
          />
        </>
      )}
    </div>
  );
}
