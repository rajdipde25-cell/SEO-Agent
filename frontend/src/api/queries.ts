import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "./client";
import type {
  AIProviderConfig,
  BacklinkGap,
  BacklinkRecord,
  CategoryScore,
  CompetitorSite,
  DomainMetric,
  DomainMetricHistory,
  Issue,
  KeywordGap,
  KeywordPositionHistory,
  KeywordRanking,
  NotificationLog,
  NotificationRule,
  OnPageCheck,
  Page,
  PageNode,
  Project,
  Scan,
  UUID,
  Website,
  POEMEntry,
  PatchProposal,
  AISearchResult,
  User
} from "./types";

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => apiRequest<User>("/auth/me"),
    staleTime: 5 * 60 * 1000,
    retry: false
  });
}

export function useProjects() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: async () => {
      try {
        return await apiRequest<Project[]>("/websites/projects");
      } catch {
        return [];
      }
    },
    retry: false
  });
}

export function useWebsites() {
  return useQuery({
    queryKey: ["websites"],
    queryFn: async () => {
      try {
        return await apiRequest<Website[]>("/websites/");
      } catch {
        return [];
      }
    },
    retry: false
  });
}

export function useCreateProject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => apiRequest<Project>(`/websites/projects?name=${encodeURIComponent(name)}`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] })
  });
}

export function useCreateWebsite() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { project_id: UUID; name: string; root_url: string }) =>
      apiRequest<Website>("/websites/", { method: "POST", body: JSON.stringify(payload) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["websites"] })
  });
}

export function useDeleteWebsite() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (websiteId: UUID) => apiRequest<void>(`/websites/${websiteId}`, { method: "DELETE" }),
    onSuccess: (_result, websiteId) => {
      qc.removeQueries({ queryKey: ["scans", websiteId] });
      qc.removeQueries({ queryKey: ["competitors", websiteId] });
      qc.removeQueries({ queryKey: ["notification-rules", websiteId] });
      qc.invalidateQueries({ queryKey: ["websites"] });
    }
  });
}

export function useScans(websiteId?: UUID) {
  return useQuery({
    queryKey: ["scans", websiteId],
    queryFn: async () => {
      try {
        return (await apiRequest<Page<Scan>>(`/scans/websites/${websiteId}`)).items;
      } catch {
        return [];
      }
    },
    enabled: Boolean(websiteId),
    refetchInterval: (query) => {
      const scans = query.state.data as Scan[] | undefined;
      const latest = scans?.[0];
      const isScanning = latest && ["pending", "crawling", "auditing"].includes(latest.status);
      return isScanning ? 1500 : false;
    }
  });
}

export function useTriggerScan() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (websiteId: UUID) =>
      apiRequest<Scan>(`/scans/websites/${websiteId}`, {
        method: "POST",
        body: JSON.stringify({ website_id: websiteId })
      }),
    onSuccess: (_scan, websiteId) => {
      qc.invalidateQueries({ queryKey: ["scans", websiteId] });
      qc.invalidateQueries({ queryKey: ["websites"] });
    }
  });
}

export function useScores(scanId?: UUID) {
  return useQuery({
    queryKey: ["scores", scanId],
    queryFn: () => apiRequest<CategoryScore[]>(`/scans/${scanId}/scores`),
    enabled: Boolean(scanId)
  });
}

export function usePages(scanId?: UUID) {
  return useQuery({
    queryKey: ["pages", scanId],
    queryFn: async () => (await apiRequest<Page<PageNode>>(`/scans/${scanId}/pages`)).items,
    enabled: Boolean(scanId)
  });
}

export function useIssues(scanId?: UUID) {
  return useQuery({
    queryKey: ["issues", scanId],
    queryFn: async () => (await apiRequest<Page<Issue>>(`/issues/scans/${scanId}`)).items,
    enabled: Boolean(scanId)
  });
}

export function useIssue(issueId?: UUID) {
  return useQuery({
    queryKey: ["issue", issueId],
    queryFn: () => apiRequest<Issue>(`/issues/${issueId}`),
    enabled: Boolean(issueId)
  });
}

export function useUpdateIssueStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ issueId, status, note }: { issueId: UUID; status: string; note?: string }) =>
      apiRequest<Issue>(`/issues/${issueId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status, note })
      }),
    onSuccess: (issue) => qc.invalidateQueries({ queryKey: ["issues", issue.scan_id] })
  });
}

export function useCompetitors(websiteId?: UUID) {
  return useQuery({
    queryKey: ["competitors", websiteId],
    queryFn: () => apiRequest<CompetitorSite[]>(`/websites/${websiteId}/competitors`),
    enabled: Boolean(websiteId)
  });
}

export function useAddCompetitor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ websiteId, competitor_url, label }: { websiteId: UUID; competitor_url: string; label?: string }) =>
      apiRequest<CompetitorSite>(
        `/websites/${websiteId}/competitors?competitor_url=${encodeURIComponent(competitor_url)}&label=${encodeURIComponent(label || "")}`,
        { method: "POST" }
      ),
    onSuccess: (competitor) => qc.invalidateQueries({ queryKey: ["competitors", competitor.website_id] })
  });
}

export function useNotificationRules(websiteId?: UUID) {
  return useQuery({
    queryKey: ["notification-rules", websiteId],
    queryFn: () => apiRequest<NotificationRule[]>(`/notifications/rules/website/${websiteId}`),
    enabled: Boolean(websiteId)
  });
}

export function useNotificationLogs() {
  return useQuery({
    queryKey: ["notification-logs"],
    queryFn: async () => (await apiRequest<Page<NotificationLog>>("/notifications/logs")).items
  });
}

export function useProviders() {
  return useQuery({ queryKey: ["providers"], queryFn: () => apiRequest<AIProviderConfig[]>("/providers/") });
}

export function useAddProvider() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (provider: {
      name: string;
      api_format: string;
      base_url: string;
      api_key?: string;
      model: string;
      timeout_s?: number;
      capabilities?: Record<string, boolean>;
      cost_tier?: number;
    }) =>
      apiRequest<AIProviderConfig>("/providers/", {
        method: "POST",
        body: JSON.stringify(provider),
        headers: { "Content-Type": "application/json" }
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["providers"] })
  });
}

export function useUpdateProvider() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      providerId,
      provider
    }: {
      providerId: UUID;
      provider: {
        name: string;
        api_format: string;
        base_url: string;
        api_key?: string;
        model: string;
        timeout_s?: number;
        capabilities?: Record<string, unknown>;
        cost_tier?: number;
      };
    }) =>
      apiRequest<AIProviderConfig>(`/providers/${providerId}`, {
        method: "PUT",
        body: JSON.stringify(provider),
        headers: { "Content-Type": "application/json" }
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["providers"] })
  });
}

export function useDeleteProvider() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (providerId: UUID) =>
      apiRequest<void>(`/providers/${providerId}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["providers"] })
  });
}

export function useTestProvider() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (providerId: UUID) =>
      apiRequest<{ ok: boolean; latency_ms?: number; error?: string; discovered_models?: string[] }>(`/providers/${providerId}/test`, {
        method: "POST"
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["providers"] })
  });
}

export function usePoemEntries(websiteId?: UUID) {
  return useQuery({
    queryKey: ["poem", websiteId],
    queryFn: () => apiRequest<POEMEntry[]>(`/websites/${websiteId}/poem`),
    enabled: Boolean(websiteId)
  });
}

export function useCreatePoemEntry() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ websiteId, entry }: { websiteId: UUID; entry: { channel: string; title: string; description?: string; metrics?: any } }) =>
      apiRequest<POEMEntry>(`/websites/${websiteId}/poem`, {
        method: "POST",
        body: JSON.stringify(entry),
        headers: { "Content-Type": "application/json" }
      }),
    onSuccess: (_, { websiteId }) => qc.invalidateQueries({ queryKey: ["poem", websiteId] })
  });
}

export function useDeletePoemEntry() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ websiteId, entryId }: { websiteId: UUID; entryId: UUID }) =>
      apiRequest<void>(`/poem/${entryId}`, { method: "DELETE" }),
    onSuccess: (_, { websiteId }) => qc.invalidateQueries({ queryKey: ["poem", websiteId] })
  });
}

export function useDomainOverview(websiteId?: UUID) {
  return useQuery({
    queryKey: ["analytics-overview", websiteId],
    queryFn: () => apiRequest<DomainMetric>(`/analytics/${websiteId}/overview`),
    enabled: Boolean(websiteId),
    retry: false
  });
}

export function useDomainHistory(websiteId?: UUID, days = 90) {
  return useQuery({
    queryKey: ["analytics-history", websiteId, days],
    queryFn: () => apiRequest<DomainMetricHistory[]>(`/analytics/${websiteId}/history?days=${days}`),
    enabled: Boolean(websiteId),
    retry: false
  });
}

export function useKeywordRankings(websiteId?: UUID) {
  return useQuery({
    queryKey: ["analytics-keywords", websiteId],
    queryFn: async () => (await apiRequest<Page<KeywordRanking>>(`/analytics/${websiteId}/keywords`)).items,
    enabled: Boolean(websiteId),
    retry: false
  });
}

/** Position Tracking: chronological position snapshots for one keyword,
 * charted as a trend line. Scoped per-keyword since history accumulates one
 * row per keyword per sync (see fetch_keyword_rankings). */
export function useKeywordPositionHistory(websiteId?: UUID, keyword?: string, days = 90) {
  return useQuery({
    queryKey: ["analytics-keyword-position-history", websiteId, keyword, days],
    queryFn: () =>
      apiRequest<KeywordPositionHistory[]>(
        `/analytics/${websiteId}/keywords/${encodeURIComponent(keyword!)}/history?days=${days}`
      ),
    enabled: Boolean(websiteId) && Boolean(keyword),
    retry: false
  });
}

export function useBacklinks(websiteId?: UUID) {
  return useQuery({
    queryKey: ["analytics-backlinks", websiteId],
    queryFn: async () => (await apiRequest<Page<BacklinkRecord>>(`/analytics/${websiteId}/backlinks`)).items,
    enabled: Boolean(websiteId),
    retry: false
  });
}

/** Keyword Gap: this website's keywords vs. every configured competitor
 * (see useCompetitors), computed live by the backend on each call — not
 * cached server-side, so this hook doesn't poll or refetch aggressively. */
export function useKeywordGap(websiteId?: UUID) {
  return useQuery({
    queryKey: ["analytics-keyword-gap", websiteId],
    queryFn: () => apiRequest<KeywordGap[]>(`/analytics/${websiteId}/keyword-gap`),
    enabled: Boolean(websiteId),
    retry: false,
    staleTime: 5 * 60 * 1000
  });
}

/** Backlink Gap: this website's referring domains vs. every configured
 * competitor (see useCompetitors), computed live by the backend on each call —
 * not cached server-side, so this hook doesn't poll or refetch aggressively. */
export function useBacklinkGap(websiteId?: UUID) {
  return useQuery({
    queryKey: ["analytics-backlink-gap", websiteId],
    queryFn: () => apiRequest<BacklinkGap[]>(`/analytics/${websiteId}/backlink-gap`),
    enabled: Boolean(websiteId),
    retry: false,
    staleTime: 5 * 60 * 1000
  });
}

/** On Page SEO Checker: live single-URL audit, re-run on demand rather than
 * auto-fetched (see fetch_onpage_check). */
export function useOnPageCheck() {
  return useMutation({
    mutationFn: ({ websiteId, url }: { websiteId: UUID; url: string }) =>
      apiRequest<OnPageCheck>(`/analytics/${websiteId}/onpage-check?url=${encodeURIComponent(url)}`, {
        method: "POST"
      })
  });
}

export function useGeoStrategy(scanId?: UUID) {
  return useQuery({
    queryKey: ["geo-strategy", scanId],
    queryFn: () => apiRequest<{ strategy: string }>(`/scans/${scanId}/geo-strategy`),
    enabled: Boolean(scanId)
  });
}

export function useIssuePatches(issueId?: UUID) {
  return useQuery({
    queryKey: ["issue-patches", issueId],
    queryFn: () => apiRequest<PatchProposal[]>(`/issues/${issueId}/patches`),
    enabled: Boolean(issueId)
  });
}

export function useProposePatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (issueId: UUID) =>
      apiRequest<PatchProposal>(`/issues/${issueId}/patches`, {
        method: "POST",
        body: JSON.stringify({ allow_ai: true })
      }),
    onSuccess: (patch) => qc.invalidateQueries({ queryKey: ["issue-patches", patch.issue_id] })
  });
}

export function useApplyPatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      issueId,
      patchId,
      file_path,
      file_content,
      commit_message,
      title,
      body,
      branch_name,
      default_branch
    }: {
      issueId: UUID;
      patchId: UUID;
      file_path: string;
      file_content: string;
      commit_message: string;
      title: string;
      body: string;
      branch_name?: string;
      default_branch?: string;
    }) =>
      apiRequest<PatchProposal>(`/issues/${issueId}/patches/${patchId}/apply`, {
        method: "POST",
        body: JSON.stringify({
          file_path,
          file_content,
          commit_message,
          title,
          body,
          branch_name,
          default_branch
        })
      }),
    onSuccess: (patch) => {
      qc.invalidateQueries({ queryKey: ["issue-patches", patch.issue_id] });
      qc.invalidateQueries({ queryKey: ["issue", patch.issue_id] });
    }
  });
}

export interface AISimulationResult {
  query: string;
  engine: string;
  is_cited: boolean;
  rank_position: number | null;
  sentiment: string;
  citation_probability: number;
  simulated_response: string;
  missing_schemas: string[];
  optimization_recommendations: string[];
  system_prompt: string;
}

export function useAiSimulation() {
  return useMutation({
    mutationFn: ({ websiteId, query, engine, apiKey }: { websiteId: UUID; query: string; engine?: string; apiKey?: string }) =>
      apiRequest<AISearchResult>(`/analytics/${websiteId}/ai-simulation`, {
        method: "POST",
        body: JSON.stringify({ query, engine: engine || "chatgpt", api_key: apiKey || undefined })
      })
  });
}

