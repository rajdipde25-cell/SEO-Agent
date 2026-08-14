import { useMemo, useState } from "react";
import { LineChart as LineChartIcon } from "lucide-react";
import { EmptyState } from "../ui/EmptyState";
import { GlassPanel } from "../ui/GlassPanel";
import { LoadingState } from "../ui/LoadingState";
import { MetricCard } from "../ui/MetricCard";
import { SelectField } from "../ui/Field";
import { useKeywordPositionHistory } from "../../api/queries";
import type { KeywordRanking, UUID } from "../../api/types";
import { KeywordPositionTrendChart } from "./AnalyticsCharts";

/** SEMrush's "Position Tracking" tool: pick a tracked keyword and chart its
 * SERP position over time (see /analytics/{id}/keywords/{keyword}/history).
 * Reuses the keyword list already loaded by useKeywordRankings rather than
 * refetching it. */
export function PositionTrackingSection({ websiteId, keywords }: { websiteId?: UUID; keywords: KeywordRanking[] }) {
  const [selectedKeyword, setSelectedKeyword] = useState<string>("");

  const sortedKeywords = useMemo(() => [...keywords].sort((a, b) => a.position - b.position), [keywords]);
  const activeKeyword = selectedKeyword || sortedKeywords[0]?.keyword || "";

  const history = useKeywordPositionHistory(websiteId, activeKeyword || undefined);

  if (!websiteId || !sortedKeywords.length) return null;

  const points = history.data || [];
  const first = points[0];
  const latest = points[points.length - 1];
  const delta = first && latest ? first.position - latest.position : null;

  return (
    <div className="mb-4">
      <GlassPanel className="mb-4 p-5">
        <SelectField
          label="Keyword"
          value={activeKeyword}
          onChange={(event) => setSelectedKeyword(event.target.value)}
          className="max-w-md"
        >
          {sortedKeywords.map((kw) => (
            <option key={kw.keyword} value={kw.keyword}>
              {kw.keyword}
            </option>
          ))}
        </SelectField>
      </GlassPanel>

      {history.isLoading ? (
        <LoadingState label="Loading position history" />
      ) : points.length < 2 ? (
        <EmptyState
          title="Not enough history yet"
          description="Position trend charts need at least two snapshots. Since refreshes are gated to once every 24 hours, check back after a couple of days."
        />
      ) : (
        <>
          <div className="mb-4 grid gap-4 sm:grid-cols-2">
            <MetricCard
              label="Current Position"
              value={latest.position}
              icon={<LineChartIcon aria-hidden className="h-5 w-5" />}
            />
            <MetricCard
              label="Change Since First Tracked"
              value={delta === null ? "—" : delta === 0 ? "No change" : delta > 0 ? `+${delta}` : `${delta}`}
              hint={delta !== null && delta !== 0 ? (delta > 0 ? "Improved" : "Dropped") : undefined}
            />
          </div>
          <KeywordPositionTrendChart history={points} />
        </>
      )}
    </div>
  );
}
