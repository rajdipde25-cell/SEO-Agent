export type UUID = string;

export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface User {
  id: UUID;
  email: string;
  full_name: string | null;
  is_active: boolean;
}

export interface AuthToken {
  access_token: string;
  token_type: "bearer";
  organization_id: UUID;
}

export interface Project {
  id: UUID;
  organization_id: UUID;
  name: string;
}

export interface Website {
  id: UUID;
  project_id: UUID;
  name: string;
  root_url: string;
  detected_tech_stack?: Record<string, unknown> | null;
}

export interface CompetitorSite {
  id: UUID;
  website_id: UUID;
  competitor_url: string;
  label: string | null;
}

export type ScanStatus = "pending" | "crawling" | "auditing" | "completed" | "failed";
export type ScanTrigger = "manual" | "scheduled" | "api";

export interface Scan {
  id: UUID;
  website_id: UUID;
  status: ScanStatus;
  trigger: ScanTrigger;
  started_at: string | null;
  finished_at: string | null;
  pages_crawled: number;
  error_message: string | null;
}

export interface CategoryScore {
  category: string;
  score: number;
  max_score: number;
  scoring_breakdown: Record<string, unknown>;
}

export interface PageNode {
  id: UUID;
  url: string;
  status_code: number | null;
  depth: number;
  is_orphan: boolean;
  link_graph_data: Record<string, unknown> | null;
}

export type IssueSeverity = "critical" | "high" | "medium" | "low" | "info" | string;
export type IssueStatus = "open" | "in_progress" | "resolved" | "ignored" | string;

export interface Issue {
  id: UUID;
  scan_id: UUID;
  rule_id: string;
  plugin_id?: string;
  category: string;
  severity: IssueSeverity;
  confidence_score: number;
  title: string;
  description: string;
  business_impact: string;
  seo_impact: string;
  affected_urls: string[] | null;
  status: IssueStatus;
  google_doc_url: string | null;
  implementation_guidance: string;
  tech_stack_guidance: Record<string, unknown>;
  ai_prompt?: string | null;
  evidence: Record<string, unknown>[] | null;
  created_at?: string;
  updated_at?: string;
}

export interface NotificationRule {
  id: UUID;
  website_id: UUID;
  enabled: boolean;
  schedule_cron: string | null;
  score_drop_threshold: number | null;
  critical_issue_alert: boolean;
  email_to: string[];
  created_at?: string;
  updated_at?: string;
}

export interface NotificationLog {
  id: UUID;
  rule_id: UUID;
  scan_id: UUID | null;
  channel: string;
  status: string;
  detail: Record<string, unknown>;
  sent_at: string | null;
}

export interface AIProviderConfig {
  id: UUID;
  name: string;
  api_format: string;
  base_url: string;
  model: string;
  timeout_s: number;
  capabilities: Record<string, unknown>;
  cost_tier: number;
  is_active: boolean;
  last_health_check_at: string | null;
  last_health_check_ok: boolean | null;
}

export interface ApiProblem {
  status: number;
  message: string;
  endpoint: string;
}

export type POEMChannel = "paid" | "owned" | "earned";
export type POEMSource = "manual" | "auto";

export interface POEMEntry {
  id: UUID;
  website_id: UUID;
  channel: POEMChannel;
  source: POEMSource;
  title: string;
  description: string | null;
  metrics: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface KeywordRanking {
  id: UUID;
  keyword: string;
  position: number;
  search_volume: number | null;
  cpc: number | null;
  url: string | null;
  serp_features: string[];
  updated_at: string;
}

export interface BacklinkRecord {
  id: UUID;
  source_url: string;
  target_url: string;
  anchor_text: string | null;
  domain_rating: number | null;
  is_dofollow: boolean;
  updated_at: string;
}

export interface DomainMetric {
  id: UUID;
  authority_score: number | null;
  organic_keywords_count: number | null;
  organic_traffic_est: number | null;
  referring_domains: number | null;
  total_backlinks: number | null;
  snapshot_at: string;
}

/** Chronological DomainMetric snapshots for trend charts. Same shape as
 * DomainMetric; a distinct alias documents intent at call sites. */
export type DomainMetricHistory = DomainMetric;

/** One position snapshot for a single keyword, for Position Tracking trend
 * charts (see /analytics/{id}/keywords/{keyword}/history). */
export interface KeywordPositionHistory {
  keyword: string;
  position: number;
  search_volume: number | null;
  snapshot_at: string;
}

/** gap_type: "missing" (competitor ranks, we don't — the opportunity list),
 * "exclusive" (we rank, competitor doesn't), "stronger" (we rank better),
 * "weaker" (competitor ranks better), "shared" (tied position). */
export type KeywordGapType = "missing" | "exclusive" | "stronger" | "weaker" | "shared";

export interface KeywordGapItem {
  keyword: string;
  search_volume: number | null;
  cpc: number | null;
  our_position: number | null;
  competitor_position: number | null;
  gap_type: KeywordGapType;
}

export interface KeywordGap {
  competitor_url: string;
  items: KeywordGapItem[];
}

/** gap_type: "missing" (competitor links, we don't — the link-building
 * opportunity list), "exclusive" (links to us, not the competitor), "shared"
 * (links to both). */
export type BacklinkGapType = "missing" | "exclusive" | "shared";

export interface BacklinkGapItem {
  referring_domain: string;
  referring_domain_rank: number | null;
  our_backlinks: number | null;
  competitor_backlinks: number | null;
  spam_score: number | null;
  gap_type: BacklinkGapType;
}

export interface BacklinkGap {
  competitor_url: string;
  items: BacklinkGapItem[];
}

export interface OnPageCheckItem {
  key: string;
  label: string;
  severity: string;
}

export interface OnPageCheck {
  url: string;
  status_code: number | null;
  onpage_score: number | null;
  title: string | null;
  title_length: number | null;
  description: string | null;
  description_length: number | null;
  word_count: number | null;
  readability_score: number | null;
  checks_passed: number | null;
  checks_total: number | null;
  failed_checks: OnPageCheckItem[];
}

export interface AISearchResult {
  query: string;
  engine: string;
  is_live_call: boolean;
  provider_used: string | null;
  is_cited: boolean;
  rank_position: number | null;
  sentiment: string;
  citation_probability: number;
  real_llm_response: string;
  missing_schemas: string[];
  optimization_recommendations: string[];
  system_prompt: string;
  error_detail: string | null;
}

export interface PatchProposal {
  id: UUID;
  issue_id: UUID;
  file_path: string;
  file_content: string;
  unified_diff: string;
  commit_message: string;
  status: "proposed" | "applied_externally" | "rejected";
  vcs_pr_url?: string | null;
  created_at: string;
  updated_at: string;
}
