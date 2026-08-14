import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { BarChart3, Link2, LineChart, Search, TrendingUp, Users, Wand2 } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { GlassPanel } from "../components/ui/GlassPanel";
import { PageHeader } from "../components/ui/PageHeader";
import { LoadingState } from "../components/ui/LoadingState";
import { EmptyState } from "../components/ui/EmptyState";
import { MetricCard } from "../components/ui/MetricCard";
import { DataTable, Column } from "../components/ui/DataTable";
import { StatusBadge } from "../components/ui/StatusBadge";
import {
  AuthorityTrendChart,
  BacklinkFollowChart,
  DomainRatingChart,
  KeywordPositionChart,
  LinkProfileTrendChart,
  SerpFeatureChart,
  TrafficTrendChart
} from "../components/analytics/AnalyticsCharts";
import { BacklinkGapSection } from "../components/analytics/BacklinkGapSection";
import { KeywordGapSection } from "../components/analytics/KeywordGapSection";
import { OnPageCheckSection } from "../components/analytics/OnPageCheckSection";
import { PositionTrackingSection } from "../components/analytics/PositionTrackingSection";
import { AiEngineVisibilitySection } from "../components/analytics/AiEngineVisibilitySection";
import { useBacklinks, useDomainHistory, useDomainOverview, useKeywordRankings, useWebsites } from "../api/queries";
import type { ApiProblem, BacklinkRecord, KeywordRanking, UUID } from "../api/types";

function NotConfiguredNotice({ detail }: { detail: string }) {
  return (
    <EmptyState
      title="DataForSEO isn't connected yet"
      description={detail || "Add dataforseo_login and dataforseo_password in Settings to pull live keyword, backlink, and domain data."}
    />
  );
}

function is503(error: unknown): error is ApiProblem {
  return Boolean(error && typeof error === "object" && (error as ApiProblem).status === 503);
}

const keywordColumns: Column<KeywordRanking>[] = [
  { key: "keyword", label: "Keyword", sortable: true },
  { key: "position", label: "Position", sortable: true, width: "110px" },
  {
    key: "search_volume",
    label: "Search Volume",
    sortable: true,
    render: (row) => (row.search_volume != null ? row.search_volume.toLocaleString() : "—")
  },
  { key: "cpc", label: "CPC", render: (row) => (row.cpc != null ? `$${row.cpc.toFixed(2)}` : "—") },
  {
    key: "url",
    label: "Ranking URL",
    render: (row) =>
      row.url ? (
        <a href={row.url} target="_blank" rel="noreferrer" className="break-all text-aqua-600 hover:underline">
          {row.url}
        </a>
      ) : (
        "—"
      )
  },
  {
    key: "serp_features",
    label: "SERP Features",
    render: (row) =>
      row.serp_features.length ? (
        <div className="flex flex-wrap gap-1">
          {row.serp_features.map((feature) => (
            <StatusBadge key={feature} value={feature} />
          ))}
        </div>
      ) : (
        "—"
      )
  }
];

const backlinkColumns: Column<BacklinkRecord>[] = [
  {
    key: "source_url",
    label: "Source",
    render: (row) => (
      <a href={row.source_url} target="_blank" rel="noreferrer" className="break-all text-aqua-600 hover:underline">
        {row.source_url}
      </a>
    )
  },
  { key: "target_url", label: "Target", render: (row) => <span className="break-all">{row.target_url}</span> },
  { key: "anchor_text", label: "Anchor Text", render: (row) => row.anchor_text || "—" },
  {
    key: "domain_rating",
    label: "Domain Rating",
    sortable: true,
    render: (row) => (row.domain_rating != null ? row.domain_rating.toFixed(0) : "—")
  },
  {
    key: "is_dofollow",
    label: "Follow",
    render: (row) => (
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold ${
          row.is_dofollow ? "border-emerald-200 bg-emerald-50 text-emerald-700" : "border-frost-300 bg-frost-100 text-frost-600"
        }`}
      >
        <span className={`h-1.5 w-1.5 rounded-full ${row.is_dofollow ? "bg-emerald-500" : "bg-frost-400"}`} aria-hidden />
        {row.is_dofollow ? "Dofollow" : "Nofollow"}
      </span>
    )
  }
];

export default function Analytics() {
  const [searchParams] = useSearchParams();
  const paramWebId = searchParams.get("website");

  const [websiteId, setWebsiteId] = useState<UUID | undefined>(paramWebId as UUID || undefined);
  const [keywordSearch, setKeywordSearch] = useState("");
  const [backlinkSearch, setBacklinkSearch] = useState("");

  const websites = useWebsites();

  useEffect(() => {
    if (paramWebId) {
      setWebsiteId(paramWebId as UUID);
    } else if (!websiteId && websites.data?.length) {
      setWebsiteId(websites.data[0].id);
    }
  }, [paramWebId, websiteId, websites.data]);

  const overview = useDomainOverview(websiteId);
  const keywords = useKeywordRankings(websiteId);
  const backlinks = useBacklinks(websiteId);
  const history = useDomainHistory(websiteId);

  const selectedWebsite = websites.data?.find((site) => site.id === websiteId);
  const selectedWebsiteRootUrl = selectedWebsite?.root_url;
  const selectedWebsiteName = selectedWebsite?.name;

  const notConfiguredError = [overview.error, keywords.error, backlinks.error, history.error].find(is503) as
    | ApiProblem
    | undefined;

  const filteredKeywords = (keywords.data || []).filter((row) =>
    row.keyword.toLowerCase().includes(keywordSearch.toLowerCase())
  );
  const filteredBacklinks = (backlinks.data || []).filter(
    (row) =>
      row.source_url.toLowerCase().includes(backlinkSearch.toLowerCase()) ||
      row.target_url.toLowerCase().includes(backlinkSearch.toLowerCase())
  );

  return (
    <>
      <PageHeader
        eyebrow="SEO Analytics"
        title="Keyword rankings, backlinks, and domain authority."
        description="Live search-visibility data sourced from DataForSEO, refreshed automatically every 24 hours."
      />

      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} />
      </GlassPanel>

      {!websiteId ? (
        <EmptyState title="Select a website" description="Choose a website above to load its analytics data." />
      ) : (
        <div className="space-y-6">
          {/* AI Search & GEO Engine Playground Section (Always Accessible) */}
          <AiEngineVisibilitySection websiteId={websiteId} rootUrl={selectedWebsiteRootUrl} websiteName={selectedWebsiteName} />

          {notConfiguredError ? (
            <NotConfiguredNotice detail={notConfiguredError.message} />
          ) : (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                <MetricCard
                  label="Authority Score"
                  value={overview.data?.authority_score != null ? Math.round(overview.data.authority_score) : "—"}
                  icon={<TrendingUp aria-hidden className="h-5 w-5" />}
                />
                <MetricCard
                  label="Organic Keywords"
                  value={overview.data?.organic_keywords_count?.toLocaleString() ?? "—"}
                  icon={<Search aria-hidden className="h-5 w-5" />}
                />
                <MetricCard
                  label="Est. Organic Traffic"
                  value={overview.data?.organic_traffic_est != null ? Math.round(overview.data.organic_traffic_est).toLocaleString() : "—"}
                  icon={<BarChart3 aria-hidden className="h-5 w-5" />}
                />
                <MetricCard
                  label="Referring Domains"
                  value={overview.data?.referring_domains?.toLocaleString() ?? "—"}
                  icon={<Users aria-hidden className="h-5 w-5" />}
                />
                <MetricCard
                  label="Total Backlinks"
                  value={overview.data?.total_backlinks?.toLocaleString() ?? "—"}
                  icon={<Link2 aria-hidden className="h-5 w-5" />}
                />
              </div>

              <div>
                <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
                  <LineChart aria-hidden className="h-4 w-4" /> Domain Trends
                </h2>
                {(history.data?.length ?? 0) < 2 ? (
                  <EmptyState
                    title="Not enough history yet"
                    description="Trend charts need at least two snapshots. Since refreshes are gated to once every 24 hours, check back after a couple of days."
                  />
                ) : (
                  <div className="grid gap-4 lg:grid-cols-3">
                    <AuthorityTrendChart history={history.data!} />
                    <TrafficTrendChart history={history.data!} />
                    <LinkProfileTrendChart history={history.data!} />
                  </div>
                )}
              </div>

              <div>
                <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
                  <Wand2 aria-hidden className="h-4 w-4" /> Keyword Rankings
                </h2>
                <div className="mb-4 grid gap-4 lg:grid-cols-2">
                  <KeywordPositionChart keywords={keywords.data || []} />
                  <SerpFeatureChart keywords={keywords.data || []} />
                </div>
                <PositionTrackingSection websiteId={websiteId} keywords={keywords.data || []} />
                <OnPageCheckSection websiteId={websiteId} rootUrl={selectedWebsiteRootUrl} />
                <DataTable
                  columns={keywordColumns}
                  data={filteredKeywords}
                  getRowKey={(row) => row.id}
                  searchPlaceholder="Search keywords"
                  searchValue={keywordSearch}
                  onSearchChange={setKeywordSearch}
                  emptyLabel="No keyword rankings synced yet."
                />
              </div>

              <KeywordGapSection websiteId={websiteId} />

              <div>
                <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
                  <Link2 aria-hidden className="h-4 w-4" /> Backlinks
                </h2>
                <div className="mb-4 grid gap-4 lg:grid-cols-2">
                  <BacklinkFollowChart backlinks={backlinks.data || []} />
                  <DomainRatingChart backlinks={backlinks.data || []} />
                </div>
                <DataTable
                  columns={backlinkColumns}
                  data={filteredBacklinks}
                  getRowKey={(row) => row.id}
                  searchPlaceholder="Search backlinks"
                  searchValue={backlinkSearch}
                  onSearchChange={setBacklinkSearch}
                  emptyLabel="No backlinks synced yet."
                />
              </div>

              <BacklinkGapSection websiteId={websiteId} />
            </>
          )}
        </div>
      )}
    </>
  );
}
