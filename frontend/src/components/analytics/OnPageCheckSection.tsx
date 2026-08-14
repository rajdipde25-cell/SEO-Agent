import { useState } from "react";
import { SearchCheck } from "lucide-react";
import { Button } from "../ui/Button";
import { EmptyState } from "../ui/EmptyState";
import { Field } from "../ui/Field";
import { GlassPanel } from "../ui/GlassPanel";
import { MetricCard } from "../ui/MetricCard";
import { StatusBadge } from "../ui/StatusBadge";
import { useOnPageCheck } from "../../api/queries";
import type { ApiProblem, UUID } from "../../api/types";

function is503(error: unknown): error is ApiProblem {
  return Boolean(error && typeof error === "object" && (error as ApiProblem).status === 503);
}

/** SEMrush's "On Page SEO Checker" tool: a live single-URL audit run on
 * demand (not auto-fetched, not persisted — see fetch_onpage_check). */
export function OnPageCheckSection({ websiteId, rootUrl }: { websiteId?: UUID; rootUrl?: string }) {
  const [url, setUrl] = useState(rootUrl || "");
  const check = useOnPageCheck();

  if (!websiteId) return null;

  const handleRun = () => {
    if (!url.trim()) return;
    check.mutate({ websiteId, url: url.trim() });
  };

  const notConfiguredError = is503(check.error) ? (check.error as ApiProblem) : undefined;
  const otherError = check.error && !notConfiguredError ? (check.error as Error).message : undefined;

  return (
    <div>
      <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-frost-500">
        <SearchCheck aria-hidden className="h-4 w-4" /> On Page SEO Checker
      </h2>

      <GlassPanel className="mb-4 p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Field
            label="Page URL"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://example.com/page"
            className="flex-1"
          />
          <Button variant="primary" onClick={handleRun} disabled={check.isPending || !url.trim()}>
            {check.isPending ? "Running…" : "Run Check"}
          </Button>
        </div>
      </GlassPanel>

      {notConfiguredError ? (
        <EmptyState
          title="DataForSEO isn't connected yet"
          description={
            notConfiguredError.message ||
            "Add dataforseo_login and dataforseo_password in Settings to run on-page audits."
          }
        />
      ) : otherError ? (
        <EmptyState title="Check failed" description={otherError} />
      ) : check.data ? (
        <>
          <div className="mb-4 grid gap-4 sm:grid-cols-4">
            <MetricCard label="On-Page Score" value={check.data.onpage_score ?? "—"} />
            <MetricCard
              label="Checks Passed"
              value={
                check.data.checks_passed != null && check.data.checks_total != null
                  ? `${check.data.checks_passed}/${check.data.checks_total}`
                  : "—"
              }
            />
            <MetricCard label="Word Count" value={check.data.word_count ?? "—"} />
            <MetricCard label="Readability" value={check.data.readability_score ?? "—"} />
          </div>

          <GlassPanel className="mb-4 p-5">
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-obsidian-500">Title</p>
            <p className="mt-2 text-sm text-obsidian-900">
              {check.data.title || "Missing"}
              {check.data.title_length != null ? ` (${check.data.title_length} chars)` : ""}
            </p>
            <p className="mt-4 text-xs font-bold uppercase tracking-[0.14em] text-obsidian-500">Meta Description</p>
            <p className="mt-2 text-sm text-obsidian-900">
              {check.data.description || "Missing"}
              {check.data.description_length != null ? ` (${check.data.description_length} chars)` : ""}
            </p>
          </GlassPanel>

          <GlassPanel className="p-5">
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.14em] text-obsidian-500">Issues Found</p>
            {check.data.failed_checks.length ? (
              <ul className="space-y-2">
                {check.data.failed_checks.map((item) => (
                  <li key={item.key} className="flex items-center gap-3 text-sm text-obsidian-800">
                    <StatusBadge value={item.severity} />
                    {item.label}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-obsidian-500">No issues found — this page passed every check.</p>
            )}
          </GlassPanel>
        </>
      ) : (
        <EmptyState
          title="No check run yet"
          description="Enter a page URL above and run a check to see its on-page SEO score and issues."
        />
      )}
    </div>
  );
}
