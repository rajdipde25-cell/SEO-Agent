import { memo, useMemo } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import type { BacklinkRecord, DomainMetricHistory, KeywordPositionHistory, KeywordRanking } from "../../api/types";
import { GlassPanel } from "../ui/GlassPanel";

const AQUA = "#3aaeba";
const VIOLET = "#8b7bd8";
const AMBER = "#e0a63a";
const ROSE = "#d8697b";
const AXIS_TICK = { fill: "#5f7b8a", fontSize: 11 };
const TOOLTIP_STYLE = {
  borderRadius: 18,
  border: "1px solid rgba(105,137,153,0.22)",
  background: "rgba(255,255,255,0.92)",
  backdropFilter: "blur(18px)",
  fontSize: 12
};

function ChartFrame({ eyebrow, title, children }: { eyebrow: string; title: string; children: React.ReactNode }) {
  return (
    <GlassPanel className="h-80 p-5">
      <div className="mb-4">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">{eyebrow}</p>
        <h2 className="mt-2 text-lg font-semibold text-frost-900">{title}</h2>
      </div>
      <ResponsiveContainer width="100%" height="78%">
        {children as any}
      </ResponsiveContainer>
    </GlassPanel>
  );
}

function formatDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

/** Authority score over time (0-100), sourced from /analytics/{id}/history. */
export const AuthorityTrendChart = memo(function AuthorityTrendChart({ history }: { history: DomainMetricHistory[] }) {
  const data = history.map((snap) => ({ date: formatDate(snap.snapshot_at), score: snap.authority_score ?? null }));

  return (
    <ChartFrame eyebrow="Domain Trend" title="Authority score over time">
      <AreaChart data={data} margin={{ left: -20, right: 10, top: 10, bottom: 0 }}>
        <defs>
          <linearGradient id="authorityFill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="5%" stopColor={AQUA} stopOpacity={0.32} />
            <stop offset="95%" stopColor={AQUA} stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
        <XAxis dataKey="date" tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <YAxis tick={AXIS_TICK} tickLine={false} axisLine={false} domain={[0, 100]} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Area type="monotone" dataKey="score" name="Authority" stroke={AQUA} strokeWidth={2} fill="url(#authorityFill)" connectNulls />
      </AreaChart>
    </ChartFrame>
  );
});

/** Estimated organic traffic + organic keyword count over time, dual-line. */
export const TrafficTrendChart = memo(function TrafficTrendChart({ history }: { history: DomainMetricHistory[] }) {
  const data = history.map((snap) => ({
    date: formatDate(snap.snapshot_at),
    traffic: snap.organic_traffic_est ?? null,
    keywords: snap.organic_keywords_count ?? null
  }));

  return (
    <ChartFrame eyebrow="Domain Trend" title="Organic traffic & keywords">
      <LineChart data={data} margin={{ left: -10, right: 10, top: 10, bottom: 0 }}>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
        <XAxis dataKey="date" tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <YAxis tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        <Line type="monotone" dataKey="traffic" name="Est. Traffic" stroke={AQUA} strokeWidth={2} dot={false} connectNulls />
        <Line type="monotone" dataKey="keywords" name="Keywords" stroke={VIOLET} strokeWidth={2} dot={false} connectNulls />
      </LineChart>
    </ChartFrame>
  );
});

/** Referring domains + total backlinks over time, dual-line. */
export const LinkProfileTrendChart = memo(function LinkProfileTrendChart({ history }: { history: DomainMetricHistory[] }) {
  const data = history.map((snap) => ({
    date: formatDate(snap.snapshot_at),
    backlinks: snap.total_backlinks ?? null,
    domains: snap.referring_domains ?? null
  }));

  return (
    <ChartFrame eyebrow="Domain Trend" title="Backlinks & referring domains">
      <LineChart data={data} margin={{ left: -10, right: 10, top: 10, bottom: 0 }}>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
        <XAxis dataKey="date" tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <YAxis tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        <Line type="monotone" dataKey="backlinks" name="Total Backlinks" stroke={AMBER} strokeWidth={2} dot={false} connectNulls />
        <Line type="monotone" dataKey="domains" name="Referring Domains" stroke={ROSE} strokeWidth={2} dot={false} connectNulls />
      </LineChart>
    </ChartFrame>
  );
});

/** Position over time for a single keyword. Y-axis is reversed since
 * position 1 is best — the line should read "up" as rank improves. */
export const KeywordPositionTrendChart = memo(function KeywordPositionTrendChart({
  history
}: {
  history: KeywordPositionHistory[];
}) {
  const data = history.map((snap) => ({ date: formatDate(snap.snapshot_at), position: snap.position }));

  return (
    <ChartFrame eyebrow="Keyword Insights" title="Position over time">
      <LineChart data={data} margin={{ left: -10, right: 10, top: 10, bottom: 0 }}>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
        <XAxis dataKey="date" tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <YAxis tick={AXIS_TICK} tickLine={false} axisLine={false} reversed allowDecimals={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Line type="monotone" dataKey="position" name="Position" stroke={VIOLET} strokeWidth={2} dot={{ r: 3 }} connectNulls />
      </LineChart>
    </ChartFrame>
  );
});

const POSITION_BUCKETS: { label: string; test: (pos: number) => boolean }[] = [
  { label: "Top 3", test: (p) => p <= 3 },
  { label: "4-10", test: (p) => p >= 4 && p <= 10 },
  { label: "11-20", test: (p) => p >= 11 && p <= 20 },
  { label: "21-50", test: (p) => p >= 21 && p <= 50 },
  { label: "51+", test: (p) => p > 50 }
];

/** Bucketed count of keyword rankings by SERP position range. */
export const KeywordPositionChart = memo(function KeywordPositionChart({ keywords }: { keywords: KeywordRanking[] }) {
  const data = useMemo(
    () =>
      POSITION_BUCKETS.map((bucket) => ({
        bucket: bucket.label,
        count: keywords.filter((kw) => bucket.test(kw.position)).length
      })),
    [keywords]
  );

  return (
    <ChartFrame eyebrow="Keyword Insights" title="Position distribution">
      <BarChart data={data} margin={{ left: -20, right: 10, top: 10, bottom: 0 }}>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
        <XAxis dataKey="bucket" tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <YAxis tick={AXIS_TICK} tickLine={false} axisLine={false} allowDecimals={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Bar dataKey="count" name="Keywords" fill={AQUA} radius={[6, 6, 0, 0]} />
      </BarChart>
    </ChartFrame>
  );
});

/** Count of keywords per SERP feature (featured snippet, sitelinks, etc). */
export const SerpFeatureChart = memo(function SerpFeatureChart({ keywords }: { keywords: KeywordRanking[] }) {
  const data = useMemo(() => {
    const counts = new Map<string, number>();
    keywords.forEach((kw) => kw.serp_features.forEach((feature) => counts.set(feature, (counts.get(feature) || 0) + 1)));
    return Array.from(counts.entries())
      .map(([feature, count]) => ({ feature: feature.replaceAll("_", " "), count }))
      .sort((a, b) => b.count - a.count);
  }, [keywords]);

  if (!data.length) {
    return (
      <GlassPanel className="flex h-80 flex-col items-center justify-center p-5 text-center">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">Keyword Insights</p>
        <h2 className="mt-2 text-lg font-semibold text-frost-900">SERP feature breakdown</h2>
        <p className="mt-4 text-sm text-frost-500">No SERP features detected on tracked keywords yet.</p>
      </GlassPanel>
    );
  }

  return (
    <ChartFrame eyebrow="Keyword Insights" title="SERP feature breakdown">
      <BarChart data={data} layout="vertical" margin={{ left: 10, right: 20, top: 10, bottom: 0 }}>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" horizontal={false} />
        <XAxis type="number" tick={AXIS_TICK} tickLine={false} axisLine={false} allowDecimals={false} />
        <YAxis type="category" dataKey="feature" tick={AXIS_TICK} tickLine={false} axisLine={false} width={110} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Bar dataKey="count" name="Keywords" fill={VIOLET} radius={[0, 6, 6, 0]} />
      </BarChart>
    </ChartFrame>
  );
});

const FOLLOW_COLORS = [AQUA, "#c7d3d9"];

/** Dofollow vs nofollow split across tracked backlinks. */
export const BacklinkFollowChart = memo(function BacklinkFollowChart({ backlinks }: { backlinks: BacklinkRecord[] }) {
  const data = useMemo(() => {
    const dofollow = backlinks.filter((b) => b.is_dofollow).length;
    const nofollow = backlinks.length - dofollow;
    return [
      { name: "Dofollow", value: dofollow },
      { name: "Nofollow", value: nofollow }
    ];
  }, [backlinks]);

  return (
    <ChartFrame eyebrow="Backlink Profile" title="Dofollow vs. nofollow">
      <PieChart margin={{ top: 10, bottom: 0 }}>
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={2}>
          {data.map((entry, index) => (
            <Cell key={entry.name} fill={FOLLOW_COLORS[index % FOLLOW_COLORS.length]} />
          ))}
        </Pie>
      </PieChart>
    </ChartFrame>
  );
});

const DR_BUCKETS: { label: string; test: (dr: number) => boolean }[] = [
  { label: "0-20", test: (dr) => dr < 20 },
  { label: "20-40", test: (dr) => dr >= 20 && dr < 40 },
  { label: "40-60", test: (dr) => dr >= 40 && dr < 60 },
  { label: "60-80", test: (dr) => dr >= 60 && dr < 80 },
  { label: "80-100", test: (dr) => dr >= 80 }
];

/** Histogram of backlink source domain-rating buckets. */
export const DomainRatingChart = memo(function DomainRatingChart({ backlinks }: { backlinks: BacklinkRecord[] }) {
  const rated = backlinks.filter((b) => b.domain_rating != null) as (BacklinkRecord & { domain_rating: number })[];
  const data = DR_BUCKETS.map((bucket) => ({
    bucket: bucket.label,
    count: rated.filter((b) => bucket.test(b.domain_rating)).length
  }));

  return (
    <ChartFrame eyebrow="Backlink Profile" title="Source domain rating">
      <BarChart data={data} margin={{ left: -20, right: 10, top: 10, bottom: 0 }}>
        <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
        <XAxis dataKey="bucket" tick={AXIS_TICK} tickLine={false} axisLine={false} />
        <YAxis tick={AXIS_TICK} tickLine={false} axisLine={false} allowDecimals={false} />
        <Tooltip contentStyle={TOOLTIP_STYLE} />
        <Bar dataKey="count" name="Backlinks" fill={AMBER} radius={[6, 6, 0, 0]} />
      </BarChart>
    </ChartFrame>
  );
});
