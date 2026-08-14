import { useState } from "react";
import { Bell, Mail, Timer } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { DataTable, type Column } from "../components/ui/DataTable";
import { EmptyState } from "../components/ui/EmptyState";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { MetricCard } from "../components/ui/MetricCard";
import { PageHeader } from "../components/ui/PageHeader";
import { StatusBadge } from "../components/ui/StatusBadge";
import { useNotificationLogs, useNotificationRules } from "../api/queries";
import type { NotificationLog, UUID } from "../api/types";

export default function Notifications() {
  const [websiteId, setWebsiteId] = useState<UUID | undefined>();
  const rules = useNotificationRules(websiteId);
  const logs = useNotificationLogs();
  const logRows = logs.data || [];
  const columns: Column<NotificationLog>[] = [
    { key: "channel", label: "Channel", sortable: true },
    { key: "status", label: "Status", sortable: true, render: (log) => <StatusBadge value={log.status} /> },
    { key: "detail", label: "Detail", render: (log) => <span className="text-frost-700">{JSON.stringify(log.detail || {}).slice(0, 120)}</span> },
    { key: "sent_at", label: "Sent", sortable: true, render: (log) => (log.sent_at ? new Date(log.sent_at).toLocaleString() : "Pending") }
  ];

  return (
    <>
      <PageHeader eyebrow="Notifications" title="Alert rules and delivery history." description="Review scheduled alert rules, score-drop thresholds, critical issue alerts, and notification logs." />
      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} />
      </GlassPanel>
      <div className="mb-6 grid gap-4 md:grid-cols-3">
        <MetricCard label="Rules" value={rules.data?.length || 0} hint="For selected website" icon={<Bell aria-hidden className="h-5 w-5" />} />
        <MetricCard label="Enabled" value={(rules.data || []).filter((rule) => rule.enabled).length} hint="Currently active" icon={<Timer aria-hidden className="h-5 w-5" />} />
        <MetricCard label="Logs" value={logRows.length} hint="Organization history" icon={<Mail aria-hidden className="h-5 w-5" />} />
      </div>
      {rules.isLoading || logs.isLoading ? <LoadingState label="Loading notifications" /> : null}
      {!rules.isLoading && rules.data?.length ? (
        <div className="mb-6 grid gap-4 lg:grid-cols-2">
          {rules.data.map((rule) => (
            <GlassPanel key={rule.id} className="p-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="text-lg font-semibold text-frost-900">{rule.schedule_cron || "Manual"}</h2>
                  <p className="mt-2 text-sm text-frost-600">{rule.email_to.join(", ") || "No email recipients"}</p>
                </div>
                <StatusBadge value={rule.enabled ? "completed" : "ignored"} />
              </div>
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                <p className="rounded-2xl bg-white/58 p-3 text-sm text-frost-700">Drop threshold: {rule.score_drop_threshold ?? "Unset"}</p>
                <p className="rounded-2xl bg-white/58 p-3 text-sm text-frost-700">Critical alerts: {rule.critical_issue_alert ? "On" : "Off"}</p>
              </div>
            </GlassPanel>
          ))}
        </div>
      ) : null}
      {!rules.isLoading && !rules.data?.length ? <EmptyState title="No notification rules" description="Rules are created through the backend notification API for each website." /> : null}
      {logRows.length ? <div className="mt-6"><DataTable columns={columns} data={logRows} getRowKey={(row) => row.id} /></div> : null}
    </>
  );
}
