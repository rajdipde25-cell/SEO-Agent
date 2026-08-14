import { useState } from "react";
import { Download, FileSpreadsheet, FileText, ExternalLink, ArrowUpRight, ArrowDownRight, GitCompare } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { ScoreChart } from "../components/ScoreChart";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { PageHeader } from "../components/ui/PageHeader";
import { SelectField } from "../components/ui/Field";
import { useIssues, useScores, useGeoStrategy, useScans } from "../api/queries";
import { downloadFile } from "../api/client";
import type { UUID } from "../api/types";

export default function Reports() {
  const [websiteId, setWebsiteId] = useState<UUID | undefined>();
  const [scanId, setScanId] = useState<UUID | undefined>();
  const [compareScanId, setCompareScanId] = useState<UUID | undefined>();

  const scans = useScans(websiteId);
  const scores = useScores(scanId);
  const issues = useIssues(scanId);
  const geoStrategy = useGeoStrategy(scanId);

  const compareScores = useScores(compareScanId);
  const compareIssues = useIssues(compareScanId);

  // Expanded issues display state
  const [expandedCardId, setExpandedCardId] = useState<string | null>(null);
  const [isVibeCoded, setIsVibeCoded] = useState(false);

  // Calculate Deltas if compare scan selected
  const comparisonMatrix = () => {
    if (!scores.data || !compareScores.data) return null;
    const baseMap = new Map(scores.data.map(s => [s.category, s.score]));
    const compMap = new Map(compareScores.data.map(s => [s.category, s.score]));

    const categories = Array.from(new Set([...baseMap.keys(), ...compMap.keys()]));
    return categories.map(cat => {
      const scoreA = baseMap.get(cat) ?? 0;
      const scoreB = compMap.get(cat) ?? 0;
      const delta = scoreA - scoreB;
      return { category: cat, scoreA, scoreB, delta };
    });
  };

  const deltas = comparisonMatrix();

  return (
    <>
      <PageHeader
        eyebrow="Reports"
        title="Export-ready audit narratives & comparative deltas."
        description="Scores, issue evidence, PDF output, CSV exports, and multi-audit historical comparison."
        actions={
          <>
            <Button disabled={!scanId} icon={<FileText aria-hidden className="h-4 w-4" />} onClick={() => scanId && downloadFile(`/scans/${scanId}/download/pdf`, `scan_${scanId}_report.pdf`)}>PDF</Button>
            <Button disabled={!scanId} icon={<FileSpreadsheet aria-hidden className="h-4 w-4" />} onClick={() => scanId && downloadFile(`/scans/${scanId}/download/csv`, `scan_${scanId}_issues.csv`)}>CSV</Button>
          </>
        }
      />
      <GlassPanel className="mb-6 p-5">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-frost-500 mb-1">Target Audit Scan</p>
            <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} scanId={scanId} setScanId={setScanId} />
          </div>
          {websiteId && scans.data && scans.data.length > 1 && (
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-frost-500 mb-1">Baseline Scan to Compare Against</p>
              <SelectField
                label="Baseline Scan"
                value={compareScanId || ""}
                onChange={(e) => setCompareScanId((e.target.value as UUID) || undefined)}
                className="h-10 text-xs"
              >
                <option value="">(None - Select scan for comparison)</option>
                {scans.data
                  .filter((s) => s.id !== scanId)
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      Scan {s.id.slice(0, 8)} &middot; {s.started_at ? new Date(s.started_at).toLocaleString() : "Recent"}
                    </option>
                  ))}
              </SelectField>
            </div>
          )}
        </div>
      </GlassPanel>

      {/* Comparison Delta View */}
      {compareScanId && deltas && (
        <GlassPanel className="mb-6 p-5 border-aqua-400/50 bg-aqua-950/10">
          <div className="flex items-center gap-2 mb-4">
            <GitCompare className="h-5 w-5 text-aqua-400" />
            <h2 className="text-base font-semibold text-frost-900">Historical Audit Score Comparison Matrix</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {deltas.slice(0, 8).map(({ category, scoreA, scoreB, delta }) => (
              <div key={category} className="rounded-xl border border-frost-300/30 bg-white/60 p-3">
                <p className="text-xs font-medium text-frost-600 truncate">{category}</p>
                <div className="mt-1 flex items-baseline justify-between">
                  <span className="text-lg font-bold text-frost-900">{scoreA.toFixed(1)}%</span>
                  <span className={`flex items-center text-xs font-semibold ${delta >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                    {delta >= 0 ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
                    {Math.abs(delta).toFixed(1)}%
                  </span>
                </div>
                <p className="mt-1 text-[10px] text-frost-400">Baseline: {scoreB.toFixed(1)}%</p>
              </div>
            ))}
          </div>
        </GlassPanel>
      )}
      {scores.isLoading || issues.isLoading ? <LoadingState label="Preparing report view" /> : null}
      {!scores.isLoading && scores.data?.length ? (
        <div className="space-y-6">
          <ScoreChart scores={scores.data} />
          
          <GlassPanel className="p-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">AI Optimization</p>
                <h2 className="mt-1 text-lg font-semibold text-frost-900">GEO / AI Search Readiness Strategy</h2>
              </div>
              {geoStrategy.data?.strategy && (
                <Button
                  variant="secondary"
                  className="h-8 min-h-8 px-3 text-xs border border-white/80"
                  onClick={() => {
                    navigator.clipboard.writeText(geoStrategy.data?.strategy || "");
                    alert("GEO Strategy Prompt copied to clipboard!");
                  }}
                >
                  📋 Copy Strategy Prompt
                </Button>
              )}
            </div>
            <p className="text-sm text-frost-600 mb-4 leading-relaxed">
              Prioritized recommendations to optimize your content structure, Schema, and citations for AI search engines like ChatGPT, Gemini, and Perplexity.
            </p>
            {geoStrategy.isLoading ? (
              <p className="text-sm text-frost-500">Synthesizing strategy...</p>
            ) : geoStrategy.data?.strategy ? (
              <pre className="max-h-[25rem] overflow-auto rounded-xl bg-frost-900/95 p-4 text-xs leading-relaxed text-frost-100 whitespace-pre-wrap select-text font-mono border border-frost-800">
                {geoStrategy.data.strategy}
              </pre>
            ) : (
              <p className="text-sm text-frost-500">No GEO strategy available for this scan.</p>
            )}
          </GlassPanel>
        </div>
      ) : null}
      {!scores.isLoading && !scores.data?.length ? (
        <EmptyState title="No report data available" description="Select a scan that has completed backend scoring. Export buttons call the API directly when a scan is selected." action={<Button disabled={!scanId} icon={<Download aria-hidden className="h-4 w-4" />}>Use backend exports</Button>} />
      ) : null}
      {issues.data?.length ? (
        <div className="mt-6 grid gap-4 lg:grid-cols-3">
          {issues.data.slice(0, 6).map((issue) => {
            const isExpanded = expandedCardId === issue.id;
            return (
              <GlassPanel
                key={issue.id}
                className={`interactive-lift p-5 cursor-pointer transition-all select-none ${
                  isExpanded ? "lg:col-span-3 border-aqua-400/80 shadow-md" : "hover:border-aqua-400/30"
                }`}
                onClick={() => setExpandedCardId(isExpanded ? null : issue.id)}
              >
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">{issue.severity}</p>
                <h2 className="mt-3 text-base font-semibold text-frost-900">{issue.title}</h2>
                <p className={`mt-2 text-sm leading-6 text-frost-600 ${!isExpanded ? "line-clamp-3" : ""}`}>
                  {issue.business_impact || issue.description || "No summary supplied."}
                </p>

                {isExpanded && (
                  <div className="mt-5 border-t border-frost-300/40 pt-5 space-y-4" onClick={(e) => e.stopPropagation()}>
                    <div>
                      <h3 className="text-xs font-bold uppercase tracking-[0.1em] text-frost-500 mb-2">Affected URLs</h3>
                      <div className="max-h-32 overflow-y-auto space-y-1 pr-2">
                        {issue.affected_urls && issue.affected_urls.length > 0 ? (
                          issue.affected_urls.map((url) => (
                            <a
                              key={url}
                              className="focus-ring flex items-center justify-between gap-2 rounded-xl bg-white/50 border border-frost-300/40 px-3 py-2 text-xs font-semibold text-frost-700 hover:text-aqua-600 hover:bg-white"
                              href={url}
                              target="_blank"
                              rel="noreferrer"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <span className="truncate">{url}</span>
                              <ExternalLink className="h-3.5 w-3.5 shrink-0 text-frost-400" />
                            </a>
                          ))
                        ) : (
                          <p className="text-xs text-frost-500">Site-wide issue.</p>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center justify-between border-t border-frost-300/40 pt-4">
                      <label className="flex items-center gap-2 cursor-pointer select-none">
                        <input
                          type="checkbox"
                          checked={isVibeCoded}
                          onChange={(e) => setIsVibeCoded(e.target.checked)}
                          className="rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4"
                        />
                        <span className="text-xs font-bold uppercase tracking-wider text-frost-700">Vibe Coded App?</span>
                      </label>
                      
                      {isVibeCoded && issue.ai_prompt && (
                        <Button
                          variant="secondary"
                          className="h-8 min-h-8 px-3 text-xs"
                          onClick={(e) => {
                            e.stopPropagation();
                            navigator.clipboard.writeText(issue.ai_prompt || "");
                            alert("Vibe Coded prompt copied to clipboard!");
                          }}
                        >
                          Copy Prompt
                        </Button>
                      )}
                    </div>

                    <div className="rounded-xl border border-frost-300/40 bg-white/40 p-4">
                      {isVibeCoded ? (
                        <div>
                          <h4 className="text-xs font-bold uppercase tracking-[0.1em] text-frost-500 mb-2">Vibe Coded Prompt</h4>
                          <pre className="max-h-48 overflow-auto rounded-lg bg-frost-900/95 p-3 text-xs leading-relaxed text-frost-100 whitespace-pre-wrap select-text">
                            {issue.ai_prompt || "No prompt details generated."}
                          </pre>
                        </div>
                      ) : (
                        <div>
                          <h4 className="text-xs font-bold uppercase tracking-[0.1em] text-frost-500 mb-2">Manual Implementation Guidance</h4>
                          <p className="text-xs leading-relaxed text-frost-700 whitespace-pre-wrap select-text">
                            {issue.implementation_guidance || "No manual instructions supplied."}
                          </p>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </GlassPanel>
            );
          })}
        </div>
      ) : null}
    </>
  );
}
