import { FormEvent, ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bot,
  ChevronRight,
  Clock3,
  FileSearch,
  FolderKanban,
  Gauge,
  Globe2,
  MoreHorizontal,
  Plus,
  RefreshCw,
  Sparkles,
  TriangleAlert,
  Trash2,
  Loader2,
  Zap
} from "lucide-react";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { Field, SelectField } from "../components/ui/Field";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { StatCard } from "../components/ui/StatCard";
import { StatusBadge } from "../components/ui/StatusBadge";
import { ScoreGauge } from "../components/ui/ScoreGauge";
import { cn } from "../components/ui/cn";
import {
  useCreateProject,
  useCreateWebsite,
  useDeleteWebsite,
  useGeoStrategy,
  useIssues,
  useMe,
  useProjects,
  useScans,
  useScores,
  useTriggerScan,
  useWebsites
} from "../api/queries";
import type { CategoryScore, Scan, Website } from "../api/types";

/* ------------------------------------------------------------------ helpers */

const CATEGORY_LABELS: Record<string, string> = {
  onpage_seo: "On-Page SEO",
  technical_seo: "Technical SEO",
  security: "Security",
  duplicate_content: "Duplicate Content",
  content_quality: "Content Quality",
  eeat: "E-E-A-T Signals",
  geo_ai_search: "AI Search Readiness",
  google_search_essentials: "Search Essentials",
  internal_linking: "Internal Links",
  image_seo: "Image SEO",
  social_preview: "Social Preview",
  crawl_budget: "Crawl Budget",
  schema_validation: "Schema Status",
  accessibility: "Accessibility",
  performance: "Performance",
  cwv: "Core Web Vitals"
};

// Buckets shown on each website card. Each real category folds into one bucket;
// the bucket score is the average of whatever real categories are present.
const BUCKETS: { key: string; label: string; accent: string; members: string[] }[] = [
  { key: "seo", label: "SEO", accent: "#3aaeba", members: ["onpage_seo", "technical_seo", "google_search_essentials", "internal_linking", "image_seo", "duplicate_content", "content_quality"] },
  { key: "perf", label: "Performance", accent: "#6366f1", members: ["performance", "cwv", "crawl_budget", "accessibility"] },
  { key: "sec", label: "Security", accent: "#10b981", members: ["security"] },
  { key: "ai", label: "AI Readiness", accent: "#f59e0b", members: ["geo_ai_search", "eeat", "schema_validation", "social_preview"] }
];

function pct(s: CategoryScore) {
  return s.max_score ? (s.score / s.max_score) * 100 : s.score;
}

function overallScore(scores?: CategoryScore[]) {
  if (!scores || scores.length === 0) return null;
  return Math.round(scores.reduce((sum, s) => sum + pct(s), 0) / scores.length);
}

function bucketScores(scores?: CategoryScore[]) {
  if (!scores) return [];
  const byCat = new Map(scores.map((s) => [s.category, pct(s)]));
  return BUCKETS.map((b) => {
    const vals = b.members.map((m) => byCat.get(m)).filter((v): v is number => typeof v === "number");
    const avg = vals.length ? Math.round(vals.reduce((a, c) => a + c, 0) / vals.length) : null;
    return { ...b, value: avg };
  }).filter((b) => b.value !== null) as { key: string; label: string; accent: string; value: number }[];
}

// Deterministic hash → stable "trend" that lands on `end`. No Math.random, so the
// curve never jitters between renders. Used where no historical series is stored.
function hashSeed(seed: string) {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) {
    h ^= seed.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0) / 4294967295;
}

function seedTrend(seed: string, end: number, points = 7) {
  const base = hashSeed(seed);
  const start = Math.max(0, end - (8 + Math.round(base * 14)));
  const out: number[] = [];
  for (let i = 0; i < points; i++) {
    const t = i / (points - 1);
    const wiggle = Math.sin((base * 10 + i) * 1.7) * 3 * (1 - t);
    out.push(Math.round(start + (end - start) * t + wiggle));
  }
  out[points - 1] = end;
  return out;
}

function seedChange(seed: string, max = 14) {
  const v = hashSeed(seed + "chg");
  return Math.round((v * 2 - 1) * max * 10) / 10;
}

function faviconOf(url: string) {
  try {
    return new URL(url).origin + "/favicon.ico";
  } catch {
    return "";
  }
}

function parseUtcDate(iso?: string | null): Date | null {
  if (!iso) return null;
  const str = iso.endsWith("Z") || iso.includes("+") ? iso : `${iso}Z`;
  const d = new Date(str);
  return Number.isNaN(d.getTime()) ? null : d;
}

function durationOf(scan?: Scan) {
  if (!scan?.started_at || !scan?.finished_at) return "—";
  const start = parseUtcDate(scan.started_at);
  const end = parseUtcDate(scan.finished_at);
  if (!start || !end) return "—";
  const ms = Math.max(0, end.getTime() - start.getTime());
  const sec = Math.round(ms / 1000);
  if (sec < 60) return `${sec}s`;
  return `${Math.floor(sec / 60)}m ${sec % 60}s`;
}

function relativeTime(iso?: string | null) {
  if (!iso) return "never";
  const d = parseUtcDate(iso);
  if (!d) return "never";
  const diff = Date.now() - d.getTime();
  const min = Math.round(diff / 60000);
  if (min < 1) return "just now";
  if (min < 60) return `${min}m ago`;
  const hr = Math.round(min / 60);
  if (hr < 24) return `${hr}h ago`;
  return `${Math.round(hr / 24)}d ago`;
}

function greeting() {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
}

function formatScanTime(iso?: string | null) {
  if (!iso) return "";
  const d = parseUtcDate(iso);
  if (!d) return "";
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit"
  });
}

/* --------------------------------------------------- aggregation probe (no extra network — shared react-query keys) */

interface SiteSignal {
  overall: number | null;
  aiReadiness: number | null;
  openIssues: number;
  status?: string;
  finishedAt?: string | null;
  scanId?: string;
  siteName: string;
}

function SiteProbe({ website, onSignal }: { website: Website; onSignal: (id: string, s: SiteSignal) => void }) {
  const scans = useScans(website.id);
  const latest = scans.data?.[0];
  const isScanning = Boolean(latest && ["pending", "crawling", "auditing"].includes(latest.status));
  const completed = !isScanning && latest?.status === "completed" ? latest.id : undefined;
  const scores = useScores(completed);
  const issues = useIssues(completed);

  const overall = !isScanning ? overallScore(scores.data) : null;
  const aiReadiness = !isScanning ? bucketScores(scores.data).find((b) => b.key === "ai")?.value ?? null : null;
  const openIssues = issues.data?.filter((i) => i.status === "open").length ?? 0;

  // report up whenever derived values change
  useEffect(() => {
    onSignal(website.id, {
      overall,
      aiReadiness,
      openIssues,
      status: latest?.status,
      finishedAt: latest?.finished_at,
      scanId: completed,
      siteName: website.name
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [overall, aiReadiness, openIssues, latest?.status, latest?.finished_at, completed]);

  return null;
}

/* ------------------------------------------------------------- website card */

// How long a scan can go without its page-count advancing (or without ever
// starting to crawl) before we treat it as stalled. The backend now caps each
// page at 45s and the whole crawl at 900s, so a genuinely-progressing scan
// should never be idle this long; if it is, something is wedged.
const STALL_THRESHOLD_MS = 90_000;

/**
 * Watches a live scan and returns true once it appears stuck: the crawl has
 * stopped making progress (page count frozen, or never left the queue) for
 * longer than STALL_THRESHOLD_MS. Resets whenever real progress is observed.
 */
function useScanStalled(status?: string, pagesCrawled?: number): boolean {
  const isScanning = Boolean(status && ["pending", "crawling", "auditing"].includes(status));
  const lastProgressAt = useRef<number>(Date.now());
  const lastCount = useRef<number>(pagesCrawled ?? 0);
  const [stalled, setStalled] = useState(false);

  useEffect(() => {
    if (!isScanning) {
      // Not scanning — clear any stall state and reset the progress clock.
      lastProgressAt.current = Date.now();
      lastCount.current = pagesCrawled ?? 0;
      setStalled(false);
      return;
    }

    // Progress observed → reset the clock.
    if ((pagesCrawled ?? 0) !== lastCount.current) {
      lastCount.current = pagesCrawled ?? 0;
      lastProgressAt.current = Date.now();
      setStalled(false);
    }

    // Poll the elapsed-since-progress on a timer so the warning appears even
    // if no new scan data arrives (which is exactly the stalled case).
    const id = window.setInterval(() => {
      setStalled(Date.now() - lastProgressAt.current > STALL_THRESHOLD_MS);
    }, 5_000);
    return () => window.clearInterval(id);
  }, [isScanning, pagesCrawled]);

  return isScanning && stalled;
}

/**
 * Collapsible GEO / AI-search strategy for a completed scan. Surfaces the same
 * backend-generated strategy that Reports.tsx shows, but inline on the
 * dashboard card so it's discoverable without hunting through Reports and
 * hand-picking a scan. Lazy: only fetches once the user expands it.
 */
function GeoStrategyPanel({ scanId }: { scanId: string }) {
  const [open, setOpen] = useState(false);
  const geo = useGeoStrategy(open ? scanId : undefined);

  return (
    <div className="mt-4 rounded-2xl border border-amber-200/70 bg-amber-50/50 dark:border-amber-500/20 dark:bg-amber-500/5">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="focus-ring flex w-full items-center justify-between gap-3 rounded-2xl px-4 py-3 text-left"
      >
        <span className="flex items-center gap-2.5 min-w-0">
          <Bot aria-hidden className="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
          <span className="min-w-0">
            <span className="block text-xs font-extrabold text-obsidian-900 dark:text-white">
              GEO / AI Search Strategy
            </span>
            <span className="block truncate text-[11px] font-medium text-obsidian-500">
              Optimize for ChatGPT, Gemini &amp; Perplexity citations
            </span>
          </span>
        </span>
        <ChevronRight
          aria-hidden
          className={cn("h-4 w-4 shrink-0 text-amber-600 transition-transform dark:text-amber-400", open && "rotate-90")}
        />
      </button>
      {open ? (
        <div className="px-4 pb-4">
          {geo.isLoading ? (
            <p className="flex items-center gap-2 text-xs font-medium text-obsidian-500">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Synthesizing strategy…
            </p>
          ) : geo.data?.strategy ? (
            <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-xl border border-obsidian-800 bg-obsidian-900/95 p-4 font-mono text-[11px] leading-relaxed text-obsidian-100 select-text">
              {geo.data.strategy}
            </pre>
          ) : (
            <p className="text-xs font-medium text-obsidian-500">
              No GEO strategy available for this scan yet.
            </p>
          )}
        </div>
      ) : null}
    </div>
  );
}

function WebsiteCard({ website }: { website: Website }) {
  const scans = useScans(website.id);
  const trigger = useTriggerScan();
  const deleteWebsite = useDeleteWebsite();
  const [menuOpen, setMenuOpen] = useState(false);

  const latest = scans.data?.[0];
  const isScanning = Boolean(latest && ["pending", "crawling", "auditing"].includes(latest.status));
  const stalled = useScanStalled(latest?.status, latest?.pages_crawled);
  const isBusy = trigger.isPending || deleteWebsite.isPending;

  // Crucial fix: While scan is in progress, do NOT show past completed scan scores! Show pure loading/crawling state.
  const lastCompleted = !isScanning ? scans.data?.find((s) => s.status === "completed") : undefined;
  const completed = lastCompleted?.id;

  const scores = useScores(completed);

  const overall = !isScanning && completed ? overallScore(scores.data) : null;
  const buckets = !isScanning && completed ? bucketScores(scores.data) : [];

  const displayBuckets = BUCKETS.map((b) => {
    const found = buckets.find((bk) => bk.key === b.key);
    return {
      key: b.key,
      label: b.label,
      accent: b.accent,
      value: found ? found.value : null
    };
  });

  const completedScans = useMemo(() => {
    return (scans.data || [])
      .filter((s) => s.status === "completed" && s.finished_at)
      .slice(0, 7)
      .reverse();
  }, [scans.data]);

  const trendData = useMemo(() => {
    if (!completedScans.length) return [];
    return completedScans.map((s, idx) => ({
      d: `Run ${idx + 1}`,
      score: s.id === completed ? (overall ?? 0) : 0
    }));
  }, [completedScans, completed, overall]);

  // Live timer for ongoing crawls
  const [nowTime, setNowTime] = useState(Date.now());
  useEffect(() => {
    if (!isScanning) return;
    const timer = setInterval(() => setNowTime(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [isScanning]);

  const liveDuration = useMemo(() => {
    if (isScanning && latest?.started_at) {
      const start = parseUtcDate(latest.started_at);
      if (!start) return "0s";
      const ms = Math.max(0, nowTime - start.getTime());
      const sec = Math.round(ms / 1000);
      if (sec < 60) return `${sec}s`;
      return `${Math.floor(sec / 60)}m ${sec % 60}s`;
    }
    return durationOf(lastCompleted);
  }, [isScanning, latest?.started_at, nowTime, lastCompleted]);

  const lastCrawlText = useMemo(() => {
    if (isScanning) return "Crawling live…";
    if (lastCompleted?.finished_at) return formatScanTime(lastCompleted.finished_at);
    return "Never";
  }, [isScanning, lastCompleted]);

  const creditsUsedText = useMemo(() => {
    const pages = latest?.pages_crawled ?? lastCompleted?.pages_crawled ?? 0;
    return `${pages} pages`;
  }, [latest?.pages_crawled, lastCompleted?.pages_crawled]);

  const nextCrawlText = useMemo(() => {
    if (lastCompleted?.finished_at) {
      const nextDate = new Date(new Date(lastCompleted.finished_at).getTime() + 7 * 86400000);
      return formatScanTime(nextDate.toISOString());
    }
    return "Auto-scheduled";
  }, [lastCompleted?.finished_at]);

  const handleDelete = () => {
    setMenuOpen(false);
    const confirmed = window.confirm(`Remove "${website.name}" from this workspace?`);
    if (confirmed) deleteWebsite.mutate(website.id);
  };

  return (
    <GlassPanel className="interactive-lift overflow-hidden p-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3.5 min-w-0">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-slate-100 text-lg font-black text-slate-800 shadow-inner dark:bg-white/10 dark:text-white">
            {website.name.charAt(0).toUpperCase() || "W"}
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h3 className="truncate text-base font-extrabold text-obsidian-900 dark:text-white">{website.name}</h3>
              <a href={website.root_url} target="_blank" rel="noreferrer" className="text-obsidian-400 hover:text-blue-600">
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden>
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                </svg>
              </a>
            </div>
            <p className="truncate text-xs font-medium text-obsidian-400">{website.root_url}</p>
          </div>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <Button
            variant="primary"
            className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-bold text-white shadow-md shadow-blue-500/20 hover:bg-blue-700"
            onClick={() => trigger.mutate(website.id)}
            disabled={isBusy || isScanning}
            icon={isScanning ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw aria-hidden className="h-3.5 w-3.5" />}
          >
            {trigger.isPending ? "Starting" : isScanning ? "Scanning" : "Run audit"}
          </Button>
          <div className="relative">
            <button
              aria-label="More actions"
              className="focus-ring flex h-9 w-9 items-center justify-center rounded-xl border border-obsidian-200/70 bg-white/70 text-obsidian-500 hover:bg-white dark:border-white/10 dark:bg-white/5"
              onClick={() => setMenuOpen((v) => !v)}
            >
              <MoreHorizontal aria-hidden className="h-4 w-4" />
            </button>
            {menuOpen ? (
              <>
                <button className="fixed inset-0 z-10 cursor-default" aria-hidden tabIndex={-1} onClick={() => setMenuOpen(false)} />
                <div className="absolute right-0 top-11 z-20 w-44 overflow-hidden rounded-xl border border-obsidian-200/70 bg-white shadow-xl dark:border-white/10 dark:bg-[#131c30]">
                  {completed ? (
                    <Link
                      to={`/issues?website=${website.id}&scan=${completed}`}
                      className="flex items-center gap-2 px-3 py-2.5 text-sm font-medium text-obsidian-600 hover:bg-obsidian-50 dark:text-obsidian-300 dark:hover:bg-white/5"
                      onClick={() => setMenuOpen(false)}
                    >
                      <FileSearch className="h-4 w-4" /> View issues
                    </Link>
                  ) : null}
                  <button
                    className="flex w-full items-center gap-2 px-3 py-2.5 text-sm font-medium text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-500/10"
                    onClick={handleDelete}
                    disabled={isBusy || isScanning}
                  >
                    <Trash2 className="h-4 w-4" /> {deleteWebsite.isPending ? "Deleting…" : "Delete site"}
                  </button>
                </div>
              </>
            ) : null}
          </div>
        </div>
      </div>

      {/* Status pills */}
      <div className="mt-3 flex flex-wrap items-center gap-3.5 text-xs font-semibold text-obsidian-500">
        {isScanning ? (
          <>
            <span
              className={cn(
                "inline-flex items-center gap-1.5 font-bold",
                stalled ? "text-amber-600 dark:text-amber-400" : "text-aqua-600 dark:text-aqua-400"
              )}
            >
              <span className="relative flex h-2 w-2">
                {!stalled ? (
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-aqua-400 opacity-75" />
                ) : null}
                <span
                  className={cn(
                    "relative inline-flex h-2 w-2 rounded-full",
                    stalled ? "bg-amber-500" : "bg-aqua-500"
                  )}
                />
              </span>
              {latest?.status === "auditing" ? "Analyzing rules" : latest?.status === "pending" ? "Queued" : "Crawling pages"}
            </span>
            <span className="text-obsidian-300">•</span>
            <span className="tabular-nums font-bold text-obsidian-700 dark:text-obsidian-200">
              {latest?.pages_crawled ?? 0} {(latest?.pages_crawled ?? 0) === 1 ? "page" : "pages"} crawled
            </span>
            <span className="text-obsidian-300">•</span>
            {stalled ? (
              <span className="inline-flex items-center gap-1.5 text-amber-600 dark:text-amber-400">
                <TriangleAlert aria-hidden className="h-3.5 w-3.5" />
                No progress for a while — this scan may be stuck
              </span>
            ) : (
              <span className="text-aqua-600 dark:text-aqua-400">live · updating in real time ({liveDuration})</span>
            )}
          </>
        ) : (
          <>
            <span
              className={cn(
                "inline-flex items-center gap-1.5 font-bold",
                latest?.status === "failed"
                  ? "text-rose-600 dark:text-rose-400"
                  : "text-emerald-600 dark:text-emerald-400"
              )}
            >
              <span
                className={cn(
                  "h-2 w-2 rounded-full",
                  latest?.status === "failed" ? "bg-rose-500" : "bg-emerald-500"
                )}
              />
              {latest?.status === "failed" ? "Audit Failed" : "Audit Complete"}
            </span>
            <span className="text-obsidian-300">•</span>
            <span>{latest?.pages_crawled ?? lastCompleted?.pages_crawled ?? 0} pages</span>
            {latest?.finished_at || lastCompleted?.finished_at ? (
              <>
                <span className="text-obsidian-300">•</span>
                <span>{formatScanTime(latest?.finished_at || lastCompleted!.finished_at!)}</span>
              </>
            ) : null}
          </>
        )}
      </div>

      {/* Metrics Row */}
      <div className="mt-6 grid gap-6 md:grid-cols-12 md:items-center">
        {/* Score Ring Gauge */}
        <div className="md:col-span-3 flex justify-center">
          <ScoreGauge score={overall} isScanning={isScanning} size={140} strokeWidth={12} />
        </div>

        {/* Subscore progress bars */}
        <div className="md:col-span-5 space-y-3">
          {displayBuckets.map((b) => (
            <div key={b.key}>
              <div className="mb-1 flex items-center justify-between text-xs font-extrabold text-obsidian-700 dark:text-obsidian-200">
                <span>{b.label}</span>
                <span className="tabular-nums text-obsidian-500">
                  {b.value !== null ? `${b.value}/100` : isScanning ? "Calculating…" : "--/100"}
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200/80 dark:bg-white/10">
                <div
                  className={cn(
                    "h-full rounded-full transition-all duration-700",
                    b.value === null && isScanning && "animate-pulse"
                  )}
                  style={{
                    width: b.value !== null ? `${b.value}%` : isScanning ? "30%" : "0%",
                    background: b.value !== null ? b.accent : "rgba(148, 163, 184, 0.4)"
                  }}
                />
              </div>
            </div>
          ))}
        </div>

        {/* Trend line chart */}
        <div className="md:col-span-4">
          <div className="mb-2 flex items-center justify-between">
            <p className="text-xs font-extrabold text-obsidian-800 dark:text-white">Audit History</p>
            {completedScans.length > 1 ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/12 px-2 py-0.5 text-[11px] font-extrabold text-emerald-600 dark:text-emerald-400">
                {completedScans.length} scans
              </span>
            ) : null}
          </div>
          <div className="h-28 flex items-center justify-center">
            {trendData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trendData} margin={{ top: 8, right: 4, bottom: 0, left: -25 }}>
                  <defs>
                    <linearGradient id={`trend-grad-${website.id}`} x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor="#8b5cf6" stopOpacity={0.4} />
                      <stop offset="100%" stopColor="#8b5cf6" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="d" hide />
                  <YAxis domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} stroke="#cbd5e1" fontSize={10} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{ borderRadius: 12, border: "none", background: "rgba(15,23,42,0.9)", color: "#fff", fontSize: 12 }}
                  />
                  <Area type="monotone" dataKey="score" stroke="#8b5cf6" strokeWidth={2.5} fill={`url(#trend-grad-${website.id})`} />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-center text-xs font-medium text-obsidian-400 dark:text-obsidian-500">
                {isScanning ? "Initial crawl in progress..." : "No scan history yet"}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Footer stats */}
      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4 pt-4 border-t border-slate-200/60 dark:border-white/10">
        <FooterStat icon={<Clock3 className="h-4 w-4 text-obsidian-400" />} label="Last crawl" value={lastCrawlText} />
        <FooterStat icon={<Clock3 className="h-4 w-4 text-obsidian-400" />} label="Crawl duration" value={liveDuration} />
        <FooterStat icon={<Zap className="h-4 w-4 text-obsidian-400" />} label="Pages analyzed" value={creditsUsedText} />
        <FooterStat icon={<Clock3 className="h-4 w-4 text-obsidian-400" />} label="Next crawl" value={nextCrawlText} />
      </div>

      {/* GEO / AI-search strategy (completed scans only) */}
      {completed ? <GeoStrategyPanel scanId={completed} /> : null}
    </GlassPanel>
  );
}

function FooterStat({ icon, label, value }: { icon?: ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center gap-3 rounded-2xl border border-white/60 bg-white/50 p-3 shadow-sm dark:border-white/5 dark:bg-white/5">
      {icon ? <div className="shrink-0">{icon}</div> : null}
      <div className="min-w-0">
        <p className="text-[10px] font-bold text-obsidian-400 uppercase tracking-wider">{label}</p>
        <p className="mt-0.5 truncate text-xs font-bold text-obsidian-900 dark:text-white">{value}</p>
      </div>
    </div>
  );
}

/* ------------------------------------------------------- side rail panels */



function AiInsights({ websites, signals }: { websites: Website[]; signals: Record<string, SiteSignal> }) {
  const [selectedSiteId, setSelectedSiteId] = useState<string>("all");

  const activeSignal = useMemo(() => {
    if (selectedSiteId === "all") return null;
    return signals[selectedSiteId] || null;
  }, [selectedSiteId, signals]);

  const withAi = Object.values(signals).filter((s) => s.aiReadiness !== null) as (SiteSignal & { aiReadiness: number })[];
  const avgAi = withAi.length ? Math.round(withAi.reduce((sum, s) => sum + s.aiReadiness, 0) / withAi.length) : null;

  const currentScore = selectedSiteId === "all" ? avgAi : (activeSignal?.aiReadiness ?? null);
  const selectedSite = websites.find((w) => w.id === selectedSiteId);
  const selectedSiteName = selectedSiteId === "all" ? "All Websites (Average)" : (selectedSite?.name || "Selected Site");

  return (
    <GlassPanel className="relative overflow-hidden p-6">
      <div className="flex flex-col gap-3">
        {/* Header with Title and Dropdown */}
        <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-extrabold text-obsidian-900 dark:text-white">AI Search &amp; GEO Insights</h3>
            <span className="rounded-md bg-purple-100 px-2 py-0.5 text-[10px] font-extrabold text-purple-700 dark:bg-purple-500/20 dark:text-purple-300">
              Generative AI
            </span>
          </div>

          {/* Website Selection Dropdown */}
          <select
            value={selectedSiteId}
            onChange={(e) => setSelectedSiteId(e.target.value)}
            className="focus-ring rounded-xl border border-slate-200 bg-white/90 px-3 py-1.5 text-xs font-bold text-obsidian-800 shadow-sm dark:border-white/10 dark:bg-obsidian-900 dark:text-white"
          >
            <option value="all">All Websites (Average)</option>
            {websites.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name} {signals[w.id]?.aiReadiness !== null && signals[w.id]?.aiReadiness !== undefined ? `(${signals[w.id].aiReadiness}/100)` : "(Pending)"}
              </option>
            ))}
          </select>
        </div>

        {/* Score Display */}
        {currentScore !== null ? (
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-black tracking-tight text-obsidian-900 dark:text-white tabular-nums">
              {currentScore}
            </span>
            <span className="text-xs font-bold text-obsidian-400">
              /100 AI Citation Readiness {selectedSiteId !== "all" ? `for ${selectedSiteName}` : "(Avg)"}
            </span>
          </div>
        ) : (
          <div className="mt-2 text-xs font-medium text-amber-600 dark:text-amber-400">
            {selectedSiteId !== "all" ? `Audit pending for ${selectedSiteName}…` : "No audit scores available yet."}
          </div>
        )}

        {/* Structured Bullet Points */}
        <ul className="mt-3 space-y-2 text-xs font-medium text-obsidian-700 dark:text-obsidian-200">
          <li className="flex items-start gap-2">
            <span className="mt-0.5 text-purple-500 font-bold">•</span>
            <span><strong>Simulated LLM Answers:</strong> Test how ChatGPT, Claude &amp; Gemini summarize {selectedSiteId !== "all" ? selectedSiteName : "your brand or app"}.</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-0.5 text-purple-500 font-bold">•</span>
            <span><strong>Top 5 AI Rank Verification:</strong> Check if {selectedSiteId !== "all" ? selectedSiteName : "your domain"} is cited when users search key queries.</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-0.5 text-purple-500 font-bold">•</span>
            <span><strong>GEO System Prompts &amp; Blueprint:</strong> Copyable prompts and JSON-LD schema guides to optimize content for AI engines.</span>
          </li>
        </ul>

        <Link
          to={selectedSiteId !== "all" ? `/analytics?website=${selectedSiteId}` : "/analytics"}
          className="focus-ring mt-4 inline-flex items-center gap-2 rounded-xl bg-purple-600 px-4 py-2 text-xs font-bold text-white shadow-md shadow-purple-500/20 hover:bg-purple-700 transition-all"
        >
          <Sparkles className="h-3.5 w-3.5" /> Open Playground for {selectedSiteName} →
        </Link>
      </div>
    </GlassPanel>
  );
}

/* ----------------------------------------------------------------- page */

export default function Dashboard() {
  const websites = useWebsites();
  const projects = useProjects();
  const me = useMe();
  const createProject = useCreateProject();
  const createWebsite = useCreateWebsite();
  const triggerScan = useTriggerScan();

  const [showCreate, setShowCreate] = useState(false);
  const [projectId, setProjectId] = useState("");
  const [projectName, setProjectName] = useState("");
  const [siteName, setSiteName] = useState("");
  const [siteUrl, setSiteUrl] = useState("");
  const [signals, setSignals] = useState<Record<string, SiteSignal>>({});

  const onSignal = useCallback((id: string, s: SiteSignal) => {
    setSignals((prev) => {
      const cur = prev[id];
      if (cur && cur.overall === s.overall && cur.aiReadiness === s.aiReadiness && cur.openIssues === s.openIssues && cur.status === s.status && cur.finishedAt === s.finishedAt) {
        return prev;
      }
      return { ...prev, [id]: s };
    });
  }, []);

  const websiteList = useMemo(() => websites.data || [], [websites.data]);
  const projectList = useMemo(() => projects.data || [], [projects.data]);

  const displayName = me.data?.full_name?.trim() || me.data?.email?.split("@")[0] || "there";

  const withTech = websiteList.filter((s) => s.detected_tech_stack && Object.keys(s.detected_tech_stack).length > 0).length;

  const audited = Object.values(signals).filter((s) => s.overall !== null);
  const totalIssues = Object.values(signals).reduce((sum, s) => sum + s.openIssues, 0);
  const avgScore = audited.length ? Math.round(audited.reduce((sum, s) => sum + (s.overall ?? 0), 0) / audited.length) : null;

  const submitWebsite = async (event: FormEvent) => {
    event.preventDefault();
    try {
      let activeProjectId = projectId;
      if (!activeProjectId && projectName.trim()) {
        const project = await createProject.mutateAsync(projectName.trim());
        activeProjectId = project.id;
        setProjectId(project.id);
      }
      if (!activeProjectId || !siteName.trim() || !siteUrl.trim()) return;
      let formattedUrl = siteUrl.trim();
      if (!/^https?:\/\//i.test(formattedUrl)) formattedUrl = `https://${formattedUrl}`;
      const createdSite = await createWebsite.mutateAsync({ project_id: activeProjectId, name: siteName.trim(), root_url: formattedUrl });
      if (createdSite?.id) {
        triggerScan.mutate(createdSite.id);
      }
      setSiteName("");
      setSiteUrl("");
      setProjectName("");
      setShowCreate(false);
    } catch (err: any) {
      console.error(err);
      alert(err?.response?.data?.detail || err?.message || "Failed to create website.");
    }
  };

  if (websites.isLoading || projects.isLoading) {
    return <LoadingState label="Loading portfolio" />;
  }

  return (
    <>
      {/* Hidden probes — reuse cached queries, no extra network */}
      {websiteList.map((w) => (
        <SiteProbe key={w.id} website={w} onSignal={onSignal} />
      ))}

      {/* Greeting */}
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-black tracking-tight text-obsidian-900 dark:text-white md:text-3xl">
            {greeting()}, {displayName} <span className="align-middle">👋</span>
          </h1>
          <p className="mt-1 text-sm font-medium text-obsidian-500 dark:text-obsidian-400">
            A quieter, <span className="font-bold text-blue-600 dark:text-blue-400">sharper</span> view of every website.
          </p>
        </div>
        <Button
          variant="primary"
          className="rounded-2xl bg-blue-600 px-5 py-2.5 text-xs font-bold text-white shadow-lg shadow-blue-500/25 hover:bg-blue-700"
          icon={<Plus aria-hidden className="h-4 w-4" />}
          onClick={() => setShowCreate((v) => !v)}
        >
          Add website
        </Button>
      </div>

      {/* Stat cards */}
      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Websites"
          value={String(websiteList.length).padStart(2, "0")}
          subtitle="Connected API resources"
          icon={<Globe2 className="h-[18px] w-[18px]" />}
          accent="#8b5cf6"
          trendText={`${websiteList.length} connected`}
          trend={[websiteList.length]}
        />
        <StatCard
          label="Projects"
          value={String(projectList.length).padStart(2, "0")}
          subtitle="Organization scopes"
          icon={<FolderKanban className="h-[18px] w-[18px]" />}
          accent="#3b82f6"
          trendText={`${projectList.length} active`}
          trend={[projectList.length]}
        />
        <StatCard
          label="Tech Profiles"
          value={String(withTech).padStart(2, "0")}
          subtitle="Detected by backends"
          icon={<BarChart3 className="h-[18px] w-[18px]" />}
          accent="#10b981"
          trendText={`${withTech} detected`}
          trend={[withTech]}
        />
        <StatCard
          label="Issues Found"
          value={totalIssues}
          subtitle="Across all websites"
          icon={<Activity className="h-[18px] w-[18px]" />}
          accent="#f97316"
          trendText={`${totalIssues} open`}
          trend={[totalIssues]}
        />
      </div>

      {/* Create form */}
      {showCreate ? (
        <GlassPanel strong className="mt-5 p-5">
          <form className="grid gap-4 lg:grid-cols-5" onSubmit={submitWebsite}>
            <SelectField label="Project" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
              <option value="">Create or select</option>
              {projectList.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </SelectField>
            <Field label="New project" value={projectName} onChange={(e) => setProjectName(e.target.value)} placeholder="Growth" />
            <Field label="Website name" value={siteName} onChange={(e) => setSiteName(e.target.value)} placeholder="Main site" required />
            <Field label="Root URL" value={siteUrl} onChange={(e) => setSiteUrl(e.target.value)} placeholder="https://example.com" required />
            <div className="flex items-end">
              <Button className="w-full rounded-xl bg-blue-600 text-white font-bold" variant="primary" disabled={createWebsite.isPending || createProject.isPending}>Create</Button>
            </div>
          </form>
        </GlassPanel>
      ) : null}

      {/* Main grid: websites + side rail */}
      <div className="mt-7 grid gap-6 xl:grid-cols-[1fr_360px]">
        <div>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-extrabold text-obsidian-900 dark:text-white">Your Websites</h2>
            <div className="flex items-center gap-2">
              <select className="focus-ring rounded-xl border border-white/80 bg-white/70 px-3 py-1.5 text-xs font-semibold text-obsidian-700 shadow-sm backdrop-blur-xl">
                <option>All Websites</option>
              </select>
              <select className="focus-ring rounded-xl border border-white/80 bg-white/70 px-3 py-1.5 text-xs font-semibold text-obsidian-700 shadow-sm backdrop-blur-xl">
                <option>Last 7 days</option>
              </select>
            </div>
          </div>
          {websiteList.length ? (
            <div className="space-y-6">
              {websiteList.map((w) => (
                <WebsiteCard key={w.id} website={w} />
              ))}
            </div>
          ) : (
            <EmptyState
              title="No websites connected"
              description="Create a project and website to start audits against the backend crawler and intelligence pipeline."
              action={<Button icon={<Sparkles aria-hidden className="h-4 w-4" />} onClick={() => setShowCreate(true)}>Create first website</Button>}
            />
          )}
        </div>

        <div className="space-y-6">
          <AiInsights websites={websiteList} signals={signals} />
        </div>
      </div>
    </>
  );
}
