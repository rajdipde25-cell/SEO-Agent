import { useMemo, useState } from "react";
import { Link2 } from "lucide-react";
import { DataTable, Column } from "../ui/DataTable";
import { EmptyState } from "../ui/EmptyState";
import { GlassPanel } from "../ui/GlassPanel";
import { LoadingState } from "../ui/LoadingState";
import { MetricCard } from "../ui/MetricCard";
import { SelectField } from "../ui/Field";
import { StatusBadge } from "../ui/StatusBadge";
import { useBacklinkGap, useCompetitors } from "../../api/queries";
import type { ApiProblem, BacklinkGapItem, UUID } from "../../api/types";

const gapColumns: Column<BacklinkGapItem>[] = [
  { key: "referring_domain", label: "Referring Domain", sortable: true },
  {
    key: "gap_type",
    label: "Status",
    render: (row) => <StatusBadge value={row.gap_type} />
  },
  {
    key: "referring_domain_rank",
    label: "Domain Rank",
    sortable: true,
    render: (row) => row.referring_domain_rank ?? "—"
  },
  {
    key: "our_backlinks",
    label: "Our Backlinks",
    sortable: true,
    render: (row) => row.our_backlinks ?? "None"
  },
  {
    key: "competitor_backlinks",
    label: "Competitor Backlinks",
    sortable: true,
    render: (row) => row.competitor_backlinks ?? "None"
  },
  { key: "spam_score", label: "Spam Score", render: (row) => row.spam_score ?? "—" }
];

function is503(error: unknown): error is ApiProblem {
  return Boolean(error && typeof error === "object" && (error as ApiProblem).status === 503);
}

/** SEMrush's "Backlink Gap" tool: compares this website's referring domains
 * against a competitor's, live (not cached), scoped to one competitor at a
 * time via the dropdown below the header. */
export function BacklinkGapSection({ websiteId }: { websiteId?: UUID }) {
  const competitors = useCompetitors(websiteId);
  const gap = useBacklinkGap(websiteId);
  const [competitorUrl, setCompetitorUrl] = useState<string>("");
  const [search, setSearch] = useState("");

  const selected = useMemo(() => {
    if (!gap.data?.length) return undefined;
    return competitorUrl ? gap.data.find((entry) => entry.competitor_url === competitorUrl) : gap.data[0];
  }, [gap.data, competitorUrl]);

  const filteredItems = (selected?.items || []).filter((item) =>
    item.referring_domain.toLowerCase().includes(search.toLowerCase())
  );

  const counts = useMemo(() => {
    const items = selected?.items || [];
    return {
      missing: items.filter((item) => item.gap_type === "missing").length,
      exclusive: items.filter((item) => item.gap_type === "exclusive").length,
      shared: items.filter((item) => item.gap_type === "shared").length
    };
  }, [selected]);

  if (!websiteId) return null;

  if (!competitors.isLoading && !competitors.data?.length) {
    return (
      <div>
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
          <Link2 aria-hidden className="h-4 w-4" /> Backlink Gap
        </h2>
        <EmptyState
          title="No competitors configured"
          description="Add a competitor on the Competitors page to compare referring domains side by side."
        />
      </div>
    );
  }

  const notConfiguredError = is503(gap.error) ? (gap.error as ApiProblem) : undefined;

  return (
    <div>
      <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
        <Link2 aria-hidden className="h-4 w-4" /> Backlink Gap
      </h2>

      {competitors.isLoading || gap.isLoading ? (
        <LoadingState label="Comparing referring domains" />
      ) : notConfiguredError ? (
        <EmptyState
          title="DataForSEO isn't connected yet"
          description={
            notConfiguredError.message ||
            "Add dataforseo_login and dataforseo_password in Settings to compare backlink profiles against competitors."
          }
        />
      ) : !gap.data?.length ? (
        <EmptyState
          title="No comparison data yet"
          description="DataForSEO didn't return a backlink overlap for the configured competitors. Try again shortly."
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
            <MetricCard label="Link Opportunities" value={counts.missing} hint="Competitor's referring domain, not yours" />
            <MetricCard label="Exclusive to You" value={counts.exclusive} hint="Links to you, not the competitor" />
            <MetricCard label="Shared Referring Domains" value={counts.shared} hint="Link to both sites" />
          </div>

          <DataTable
            columns={gapColumns}
            data={filteredItems}
            getRowKey={(row, index) => `${row.referring_domain}-${index}`}
            searchPlaceholder="Search referring domains"
            searchValue={search}
            onSearchChange={setSearch}
            emptyLabel="No overlapping or gap referring domains found for this competitor."
          />
        </>
      )}
    </div>
  );
}
