import { useState } from "react";
import { Download, FileText, Play, Bot } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { PageHeader } from "../components/ui/PageHeader";
import { StatusBadge } from "../components/ui/StatusBadge";
import { SelectField } from "../components/ui/Field";
import { useScans, useTriggerScan } from "../api/queries";
import { downloadFile } from "../api/client";
import type { UUID } from "../api/types";

export default function Audits() {
  const [websiteId, setWebsiteId] = useState<UUID | undefined>();
  const [userAgent, setUserAgent] = useState("WIPBot/1.0");
  const scans = useScans(websiteId);
  const trigger = useTriggerScan();
  const data = scans.data || [];

  return (
    <>
      <PageHeader
        eyebrow="Audits"
        title="Historical audit logs, crawl health, and background scan diagnostics."
        description="Start scans with custom search crawler User-Agents, review lifecycle states, and download reports."
        actions={
          <div className="flex items-center gap-3">
            <SelectField
              label="Crawler Identity"
              value={userAgent}
              onChange={(e) => setUserAgent(e.target.value)}
              className="h-10 text-xs w-48"
            >
              <option value="WIPBot/1.0">🤖 Standard WIPBot</option>
              <option value="Googlebot Desktop">🔍 Googlebot Desktop</option>
              <option value="Googlebot Mobile">📱 Googlebot Mobile</option>
              <option value="GPTBot">🧠 GPTBot (OpenAI)</option>
              <option value="ClaudeBot">🎭 ClaudeBot (Anthropic)</option>
            </SelectField>
            <Button variant="primary" icon={<Play aria-hidden className="h-4 w-4" />} disabled={!websiteId || trigger.isPending} onClick={() => websiteId && trigger.mutate(websiteId)}>
              Run audit
            </Button>
          </div>
        }
      />
      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} />
      </GlassPanel>

      {scans.isLoading ? (
        <LoadingState label="Loading audits" />
      ) : data.length ? (
        <div className="space-y-3">
          {data.map((scan) => (
            <GlassPanel key={scan.id} className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-4">
                <StatusBadge value={scan.status} />
                <div>
                  <p className="text-sm font-semibold text-obsidian-900">
                    {scan.started_at ? new Date(scan.started_at).toLocaleString() : "Not started"}
                  </p>
                  <p className="mt-0.5 text-xs text-obsidian-400">
                    {scan.trigger} trigger &middot; {scan.pages_crawled ?? 0} pages crawled
                    {scan.finished_at ? ` · finished ${new Date(scan.finished_at).toLocaleString()}` : " · in progress"}
                  </p>
                </div>
              </div>
              <div className="flex gap-2">
                <button
                  className="focus-ring inline-flex items-center gap-2 rounded-card border border-obsidian-300 bg-white px-3 py-2 text-xs font-semibold text-obsidian-700 hover:bg-obsidian-50"
                  onClick={() => downloadFile(`/scans/${scan.id}/download/pdf`, `scan_${scan.id}_report.pdf`)}
                >
                  <FileText aria-hidden className="h-3.5 w-3.5" />
                  PDF
                </button>
                <button
                  className="focus-ring inline-flex items-center gap-2 rounded-card border border-obsidian-300 bg-white px-3 py-2 text-xs font-semibold text-obsidian-700 hover:bg-obsidian-50"
                  onClick={() => downloadFile(`/scans/${scan.id}/download/csv`, `scan_${scan.id}_issues.csv`)}
                >
                  <Download aria-hidden className="h-3.5 w-3.5" />
                  CSV
                </button>
              </div>
            </GlassPanel>
          ))}
        </div>
      ) : (
        <EmptyState
          title="No audits for this website"
          description="Run a backend scan to populate audit history, pages, scores, issues, and export artifacts."
          action={
            <Button icon={<Download aria-hidden className="h-4 w-4" />} disabled={!websiteId} onClick={() => websiteId && trigger.mutate(websiteId)}>
              Start audit
            </Button>
          }
        />
      )}
    </>
  );
}
