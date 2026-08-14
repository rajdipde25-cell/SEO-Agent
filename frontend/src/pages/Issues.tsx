import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, X } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { EmptyState } from "../components/ui/EmptyState";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { MetricCard } from "../components/ui/MetricCard";
import { PageHeader } from "../components/ui/PageHeader";
import { StatusBadge } from "../components/ui/StatusBadge";
import { SelectField } from "../components/ui/Field";
import { useIssue, useIssues, useUpdateIssueStatus } from "../api/queries";
import { IssueDetailContent } from "./IssueDetail";
import type { UUID } from "../api/types";
import { cn } from "../components/ui/cn";

export default function Issues() {
  const [searchParams] = useSearchParams();
  const [websiteId, setWebsiteId] = useState<UUID | undefined>(searchParams.get("website") || undefined);
  const [scanId, setScanId] = useState<UUID | undefined>(searchParams.get("scan") || undefined);
  const [query, setQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [selectedId, setSelectedId] = useState<UUID | undefined>();
  const issues = useIssues(scanId);
  const selectedIssue = useIssue(selectedId);
  const updateStatus = useUpdateIssueStatus();

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (issues.data || []).filter((issue) => {
      if (severityFilter && issue.severity !== severityFilter) return false;
      if (!q) return true;
      return [issue.title, issue.rule_id, issue.category, issue.severity, issue.status].some((value) => String(value || "").toLowerCase().includes(q));
    });
  }, [issues.data, query, severityFilter]);

  useEffect(() => {
    if (selectedId && !filtered.some((issue) => issue.id === selectedId)) {
      setSelectedId(undefined);
    }
  }, [filtered, selectedId]);

  const counts = useMemo(() => {
    const rows = issues.data || [];
    return {
      open: rows.filter((issue) => issue.status === "open").length,
      critical: rows.filter((issue) => issue.severity === "critical").length,
      resolved: rows.filter((issue) => issue.status === "resolved").length
    };
  }, [issues.data]);

  return (
    <>
      <PageHeader
        eyebrow="Issues"
        title="Evidence-led remediation queues."
        description="Review backend-generated findings, filter large issue sets, and update status with lifecycle history preserved by the API."
      />
      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} scanId={scanId} setScanId={setScanId} />
      </GlassPanel>
      <div className="mb-6 grid gap-4 md:grid-cols-3">
        <MetricCard label="Open" value={counts.open} hint="Awaiting action" />
        <MetricCard label="Critical" value={counts.critical} hint="Backend severity" />
        <MetricCard label="Resolved" value={counts.resolved} hint="Lifecycle state" icon={<CheckCircle2 aria-hidden className="h-5 w-5" />} />
      </div>

      {issues.isLoading ? (
        <LoadingState label="Loading issues" />
      ) : filtered.length || issues.data?.length ? (
        <div className="grid gap-4 xl:grid-cols-[0.4fr_0.6fr] xl:items-start">
          <GlassPanel className="overflow-hidden">
            <div className="flex items-center gap-3 border-b border-obsidian-200 p-4">
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search issues"
                className="focus-ring h-10 flex-1 rounded-card border border-obsidian-300 bg-white px-3 text-sm"
              />
              <SelectField label="Severity" className="h-10 min-h-10 w-36" value={severityFilter} onChange={(event) => setSeverityFilter(event.target.value)}>
                <option value="">All severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
                <option value="info">Info</option>
              </SelectField>
            </div>
            <div className="max-h-[640px] overflow-auto">
              {filtered.length ? (
                filtered.map((issue) => (
                  <button
                    key={issue.id}
                    onClick={() => setSelectedId(issue.id)}
                    className={cn(
                      "focus-ring block w-full border-b border-obsidian-100 px-4 py-3 text-left transition-colors",
                      selectedId === issue.id ? "bg-aqua-50" : "hover:bg-obsidian-50"
                    )}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <p className="min-w-0 truncate text-sm font-semibold text-obsidian-900">{issue.title}</p>
                      <StatusBadge value={issue.status} />
                    </div>
                    <div className="mt-1.5 flex items-center gap-2">
                      <StatusBadge value={issue.severity} />
                      <p className="truncate text-xs text-obsidian-400">{issue.rule_id} &middot; {(issue.affected_urls || []).length} URLs</p>
                    </div>
                  </button>
                ))
              ) : (
                <p className="p-6 text-center text-sm text-obsidian-500">No issues match this filter.</p>
              )}
            </div>
          </GlassPanel>

          <GlassPanel className="min-h-[400px] p-5">
            {!selectedId ? (
              <EmptyState title="Select an issue" description="Choose an issue from the list to review evidence, impact, and implementation guidance inline." />
            ) : selectedIssue.isLoading || !selectedIssue.data ? (
              <LoadingState label="Loading issue detail" />
            ) : (
              <>
                <div className="mb-5 flex items-start justify-between gap-4 border-b border-obsidian-100 pb-4">
                  <div className="min-w-0">
                    <p className="text-xs font-bold uppercase tracking-[0.14em] text-aqua-600">{selectedIssue.data.rule_id}</p>
                    <h2 className="mt-1 text-xl font-bold text-obsidian-900">{selectedIssue.data.title}</h2>
                    <p className="mt-2 text-sm text-obsidian-500">{selectedIssue.data.description || "Backend issue detail"}</p>
                  </div>
                  <button aria-label="Close detail" className="focus-ring rounded-lg p-1.5 text-obsidian-400 hover:bg-obsidian-100" onClick={() => setSelectedId(undefined)}>
                    <X aria-hidden className="h-4 w-4" />
                  </button>
                </div>
                <div className="mb-5 flex flex-wrap items-center gap-3">
                  <StatusBadge value={selectedIssue.data.severity} />
                  <SelectField
                    label="Status"
                    className="h-9 min-h-9 w-40"
                    value={selectedIssue.data.status}
                    onChange={(event) => updateStatus.mutate({ issueId: selectedIssue.data!.id, status: event.target.value })}
                  >
                    <option value="open">Open</option>
                    <option value="in_progress">In progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="ignored">Ignored</option>
                  </SelectField>
                </div>
                <IssueDetailContent item={selectedIssue.data} />
              </>
            )}
          </GlassPanel>
        </div>
      ) : (
        <EmptyState title="No issues returned" description="Choose a completed audit with backend findings, or run a new scan from the Audits page." />
      )}
    </>
  );
}
