import { useState, useMemo } from "react";
import { Coins, FileText, Share2, ListTodo, BarChart3, Info, Calendar, Plus, Trash2, HelpCircle, Download } from "lucide-react";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { GlassPanel } from "../components/ui/GlassPanel";
import { PageHeader } from "../components/ui/PageHeader";
import { LoadingState } from "../components/ui/LoadingState";
import { Button } from "../components/ui/Button";
import { Field } from "../components/ui/Field";
import { useScores, usePoemEntries, useCreatePoemEntry, useDeletePoemEntry } from "../api/queries";
import { downloadFile } from "../api/client";
import type { UUID } from "../api/types";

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
  accessibility: "Accessibility"
};

export default function Poem() {
  const [websiteId, setWebsiteId] = useState<UUID | undefined>();
  const [scanId, setScanId] = useState<UUID | undefined>();
  
  const scores = useScores(scanId);
  const poemEntries = usePoemEntries(websiteId);
  
  const createEntry = useCreatePoemEntry();
  const deleteEntry = useDeletePoemEntry();

  const [activeTab, setActiveTab] = useState<"channels" | "report" | "action">("channels");

  // Form state for adding manual Paid/Earned entries
  const [showAddForm, setShowAddForm] = useState<"paid" | "earned" | null>(null);
  const [newTitle, setNewTitle] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [metricName, setMetricName] = useState("");
  const [metricValue, setMetricValue] = useState("");

  // Local state for interactive action checklist
  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({
    title_tags: false,
    meta_desc: false,
    headings: false,
    a11y_alt: false,
    orphan_pages: false,
    landing_pages: false,
    keyword_match: false,
    pixel_tracking: false,
    pr_syndication: false,
    alumni_reviews: false,
    visual_infographics: false
  });

  const toggleCheckItem = (id: string) => {
    setCheckedItems((current) => ({
      ...current,
      [id]: !current[id]
    }));
  };

  const scoreMap = useMemo(() => {
    const map: Record<string, number> = {};
    if (scores.data) {
      scores.data.forEach((item) => {
        map[item.category] = item.score;
      });
    }
    return map;
  }, [scores.data]);

  // Group POEM entries from backend
  const groupedEntries = useMemo(() => {
    const groups = { paid: [], owned: [], earned: [] } as Record<string, any[]>;
    if (poemEntries.data) {
      poemEntries.data.forEach((entry) => {
        if (groups[entry.channel]) {
          groups[entry.channel].push(entry);
        }
      });
    }
    return groups;
  }, [poemEntries.data]);

  const handleAddEntrySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!websiteId || !newTitle.trim() || !showAddForm) return;

    const metrics: Record<string, any> = {};
    if (metricName.trim() && metricValue.trim()) {
      metrics[metricName.trim()] = isNaN(Number(metricValue)) ? metricValue.trim() : Number(metricValue);
    }

    await createEntry.mutateAsync({
      websiteId,
      entry: {
        channel: showAddForm,
        title: newTitle.trim(),
        description: newDescription.trim() || undefined,
        metrics
      }
    });

    setNewTitle("");
    setNewDescription("");
    setMetricName("");
    setMetricValue("");
    setShowAddForm(null);
  };

  const handleDeleteEntry = (entryId: UUID) => {
    if (!websiteId) return;
    const confirmed = window.confirm("Delete this POEM tracking entry?");
    if (confirmed) {
      deleteEntry.mutate({ websiteId, entryId });
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="POEM Framework"
        title="Paid, Owned, and Earned Media alignment."
        description="Verify and manage campaign assets, crawled website scores, and referral backlinks on your actual backend database."
        actions={
          <Button
            disabled={!websiteId}
            icon={<Download aria-hidden className="h-4 w-4" />}
            onClick={() => websiteId && downloadFile(`/websites/${websiteId}/download/poem`, `website_${websiteId}_poem_report.md`)}
          >
            Export POEM Report
          </Button>
        }
      />

      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} scanId={scanId} setScanId={setScanId} />
      </GlassPanel>

      {/* Tabbed Navigation */}
      <div className="mb-6 flex border-b border-frost-300/40 pb-px">
        <button
          className={`pb-4 text-sm font-semibold tracking-wide transition border-b-2 px-4 ${
            activeTab === "channels"
              ? "border-b-2 border-aqua-500 text-frost-900"
              : "border-transparent text-frost-500 hover:text-frost-800"
          }`}
          onClick={() => setActiveTab("channels")}
        >
          <span className="flex items-center gap-2">
            <Coins className="h-4 w-4" />
            Media Channels
          </span>
        </button>
        <button
          className={`pb-4 text-sm font-semibold tracking-wide transition border-b-2 px-4 ${
            activeTab === "report"
              ? "border-b-2 border-aqua-500 text-frost-900"
              : "border-transparent text-frost-500 hover:text-frost-800"
          }`}
          onClick={() => setActiveTab("report")}
        >
          <span className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4" />
            POEM Audit Report
          </span>
        </button>
        <button
          className={`pb-4 text-sm font-semibold tracking-wide transition border-b-2 px-4 ${
            activeTab === "action"
              ? "border-b-2 border-aqua-500 text-frost-900"
              : "border-transparent text-frost-500 hover:text-frost-800"
          }`}
          onClick={() => setActiveTab("action")}
        >
          <span className="flex items-center gap-2">
            <ListTodo className="h-4 w-4" />
            Improvement Actions
          </span>
        </button>
      </div>

      {(scores.isLoading || poemEntries.isLoading) && <LoadingState label="Loading database records" />}

      {!scores.isLoading && !poemEntries.isLoading && activeTab === "channels" && (
        <div className="space-y-6">
          {showAddForm && (
            <GlassPanel strong className="p-5 border-aqua-400">
              <h3 className="text-sm font-bold uppercase tracking-wider text-frost-950 mb-4">
                Add Manual {showAddForm === "paid" ? "Paid" : "Earned"} Entry
              </h3>
              <form onSubmit={handleAddEntrySubmit} className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Field
                  label="Title"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Google PGDM Search Ads"
                  required
                />
                <Field
                  label="Description"
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  placeholder="Campaign descriptions..."
                />
                <Field
                  label="Metric Name (Key)"
                  value={metricName}
                  onChange={(e) => setMetricName(e.target.value)}
                  placeholder="e.g. spend_inr or backlink_count"
                />
                <Field
                  label="Metric Value"
                  value={metricValue}
                  onChange={(e) => setMetricValue(e.target.value)}
                  placeholder="e.g. 15000"
                />
                <div className="md:col-span-2 lg:col-span-4 flex justify-end gap-2 mt-2">
                  <Button type="button" variant="ghost" onClick={() => setShowAddForm(null)}>Cancel</Button>
                  <Button type="submit" variant="primary" disabled={createEntry.isPending}>
                    {createEntry.isPending ? "Saving..." : "Save Record"}
                  </Button>
                </div>
              </form>
            </GlassPanel>
          )}

          <div className="grid gap-6 lg:grid-cols-3">
            {/* Paid Media Column */}
            <GlassPanel className="flex flex-col justify-between p-6">
              <div>
                <div className="flex justify-between items-start mb-5">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-400/14 text-amber-500">
                    <Coins aria-hidden className="h-6 w-6" />
                  </div>
                  <Button
                    variant="ghost"
                    className="h-8 min-h-8 px-2 text-xs"
                    icon={<Plus className="h-3 w-3" />}
                    onClick={() => setShowAddForm("paid")}
                  >
                    Add
                  </Button>
                </div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">Paid Channels</p>
                <h2 className="mt-2 text-xl font-semibold text-frost-900">Paid Media</h2>
                
                <div className="mt-4 space-y-3">
                  {groupedEntries.paid.length > 0 ? (
                    groupedEntries.paid.map((entry) => (
                      <div key={entry.id} className="p-3 bg-white/40 border border-frost-300/40 rounded-xl relative group">
                        <button
                          onClick={() => handleDeleteEntry(entry.id)}
                          className="absolute top-2 right-2 text-rose-500 opacity-0 group-hover:opacity-100 transition-opacity hover:bg-rose-50 p-1 rounded"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                        <p className="text-xs font-bold text-frost-900 pr-5">{entry.title}</p>
                        {entry.description && <p className="text-[11px] text-frost-600 mt-1">{entry.description}</p>}
                        {entry.metrics && Object.keys(entry.metrics).length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1 text-[10px] text-frost-500 bg-white/60 p-1.5 rounded-lg border border-frost-200">
                            {Object.entries(entry.metrics).map(([k, v]) => (
                              <span key={k} className="font-medium">
                                <span className="uppercase text-frost-400">{k}:</span> {String(v)}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-dashed border-frost-300 p-4 text-center">
                      <p className="text-xs text-frost-500">No manual Paid Campaign entries recorded.</p>
                      <p className="text-[10px] text-frost-400 mt-1">Connect ad platforms or click add to submit campaign audits.</p>
                    </div>
                  )}
                </div>
              </div>
            </GlassPanel>

            {/* Owned Media Column */}
            <GlassPanel className="flex flex-col justify-between p-6">
              <div>
                <div className="flex justify-between items-start mb-5">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-aqua-400/14 text-aqua-500">
                    <FileText aria-hidden className="h-6 w-6" />
                  </div>
                  <span className="flex items-center gap-1 text-[10px] font-bold text-aqua-500 bg-aqua-400/10 px-2 py-1 rounded-full">
                    <HelpCircle className="h-3 w-3" /> Auto
                  </span>
                </div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">Owned Channels</p>
                <h2 className="mt-2 text-xl font-semibold text-frost-900">Owned Media</h2>
                
                <div className="mt-4 space-y-3">
                  {groupedEntries.owned.length > 0 ? (
                    groupedEntries.owned.map((entry) => (
                      <div key={entry.id} className="p-3 bg-white/40 border border-frost-300/40 rounded-xl">
                        <p className="text-xs font-bold text-frost-900">{entry.title}</p>
                        {entry.description && <p className="text-[11px] text-frost-600 mt-1">{entry.description}</p>}
                        {entry.metrics && Object.keys(entry.metrics).length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1 text-[10px] text-frost-500 bg-white/60 p-1.5 rounded-lg border border-frost-200">
                            {Object.entries(entry.metrics).map(([k, v]) => (
                              <span key={k} className="font-medium">
                                <span className="uppercase text-frost-400">{k.replace(/_/g, " ")}:</span> {String(v)}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-dashed border-frost-300 p-4 text-center">
                      <p className="text-xs text-frost-500">No crawled Owned SEO entries loaded.</p>
                      <p className="text-[10px] text-frost-400 mt-1">Select an audited scan above to extract metrics from the database.</p>
                    </div>
                  )}
                </div>
              </div>
            </GlassPanel>

            {/* Earned Media Column */}
            <GlassPanel className="flex flex-col justify-between p-6">
              <div>
                <div className="flex justify-between items-start mb-5">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-400/14 text-violet-500">
                    <Share2 aria-hidden className="h-6 w-6" />
                  </div>
                  <Button
                    variant="ghost"
                    className="h-8 min-h-8 px-2 text-xs"
                    icon={<Plus className="h-3 w-3" />}
                    onClick={() => setShowAddForm("earned")}
                  >
                    Add
                  </Button>
                </div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">Earned Channels</p>
                <h2 className="mt-2 text-xl font-semibold text-frost-900">Earned Media</h2>
                
                <div className="mt-4 space-y-3">
                  {groupedEntries.earned.length > 0 ? (
                    groupedEntries.earned.map((entry) => (
                      <div key={entry.id} className="p-3 bg-white/40 border border-frost-300/40 rounded-xl relative group">
                        <button
                          onClick={() => handleDeleteEntry(entry.id)}
                          className="absolute top-2 right-2 text-rose-500 opacity-0 group-hover:opacity-100 transition-opacity hover:bg-rose-50 p-1 rounded"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                        <p className="text-xs font-bold text-frost-900 pr-5">{entry.title}</p>
                        {entry.description && <p className="text-[11px] text-frost-600 mt-1">{entry.description}</p>}
                        {entry.metrics && Object.keys(entry.metrics).length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1 text-[10px] text-frost-500 bg-white/60 p-1.5 rounded-lg border border-frost-200">
                            {Object.entries(entry.metrics).map(([k, v]) => (
                              <span key={k} className="font-medium">
                                <span className="uppercase text-frost-400">{k}:</span> {String(v)}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-dashed border-frost-300 p-4 text-center">
                      <p className="text-xs text-frost-500">No manual Earned Backlink entries recorded.</p>
                      <p className="text-[10px] text-frost-400 mt-1">Connect link tools or click add to log backlinks/news assets.</p>
                    </div>
                  )}
                </div>
              </div>
            </GlassPanel>
          </div>
        </div>
      )}

      {!scores.isLoading && !poemEntries.isLoading && activeTab === "report" && (
        <div className="space-y-6">
          {/* Owned Media Audit Section */}
          <GlassPanel className="p-6">
            <h3 className="text-sm font-bold uppercase tracking-[0.14em] text-frost-500 mb-4">Owned Media Audit Results</h3>
            {scanId && scores.data ? (
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-4">
                  {scores.data.slice(0, 5).map((item) => {
                    const label = CATEGORY_LABELS[item.category] || item.category;
                    const isLow = item.score < 60;
                    const isMedium = item.score >= 60 && item.score < 80;
                    return (
                      <div key={item.category}>
                        <div className="flex justify-between text-xs font-semibold mb-1">
                          <span className="text-frost-700">{label}</span>
                          <span className={isLow ? "text-rose-600" : isMedium ? "text-amber-600" : "text-emerald-600"}>
                            {Math.round(item.score)}/100
                          </span>
                        </div>
                        <div className="w-full bg-frost-200 h-2 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${isLow ? "bg-rose-500" : isMedium ? "bg-amber-500" : "bg-emerald-500"}`}
                            style={{ width: `${item.score}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
                <div className="rounded-xl bg-white/50 border border-frost-300/40 p-4 space-y-3">
                  <div className="flex gap-2">
                    <Info className="h-4 w-4 shrink-0 text-amber-500 mt-0.5" />
                    <p className="text-xs text-frost-700 leading-relaxed">
                      <strong>Audit Assessment:</strong> The PGDM content baseline is strong (`{Math.round(scoreMap.content_quality || 0)}/100`), but the site suffers from technical debt (`{Math.round(scoreMap.technical_seo || 0)}/100`) and compliance gaps (`{Math.round(scoreMap.accessibility || 0)}/100`).
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Info className="h-4 w-4 shrink-0 text-rose-500 mt-0.5" />
                    <p className="text-xs text-frost-700 leading-relaxed">
                      <strong>Traffic Impact:</strong> Overwhelming lack of image alt text, poor contrast ratios, and orphan directories block search indexers and damage user experience.
                    </p>
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-sm text-frost-500">Please select a completed website scan above to view its owned audit results.</p>
            )}
          </GlassPanel>

          {/* Paid & Earned Reports */}
          <div className="grid gap-6 md:grid-cols-2">
            <GlassPanel className="p-6">
              <h3 className="text-sm font-bold uppercase tracking-[0.14em] text-frost-500 mb-4">Paid Media Findings</h3>
              <div className="space-y-4 text-xs text-frost-700 leading-relaxed">
                <p>
                  <strong>Generic Keyword Waste:</strong> High-cost ad budgets are leaking into broad generic keyword match types rather than phrase/exact intent targets.
                </p>
                <p>
                  <strong>Landing Page Friction:</strong> Paid campaigns land on the generic home route (`/`) rather than distraction-free conversion pages, increasing cost per lead.
                </p>
              </div>
            </GlassPanel>

            <GlassPanel className="p-6">
              <h3 className="text-sm font-bold uppercase tracking-[0.14em] text-frost-500 mb-4">Earned Media Footprint</h3>
              <div className="space-y-4 text-xs text-frost-700 leading-relaxed">
                <p>
                  <strong>Link Authority Concentration:</strong> Referring backlinks are dominated by college directories. Brand lacks high-authority editorial mentions in mainstream financial press.
                </p>
                <p>
                  <strong>Social Proof Shortage:</strong> Current PGDM candidate reviews are unmonitored across platforms, leaving candidates open to unmoderated competitor forums.
                </p>
              </div>
            </GlassPanel>
          </div>
        </div>
      )}

      {!scores.isLoading && !poemEntries.isLoading && activeTab === "action" && (
        <div className="space-y-6">
          {/* Phase 1 Checklist */}
          <GlassPanel className="p-6">
            <div className="flex items-center gap-2 mb-4 border-b border-frost-300/40 pb-3">
              <span className="rounded-lg bg-aqua-400/14 text-aqua-500 p-1.5">
                <Calendar className="h-4 w-4" />
              </span>
              <h3 className="text-sm font-bold uppercase tracking-[0.14em] text-frost-900">Phase 1: Owned Media Foundations (Weeks 1-4)</h3>
            </div>
            <ul className="space-y-3">
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="title_tags"
                  checked={checkedItems.title_tags}
                  onChange={() => toggleCheckItem("title_tags")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="title_tags" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Consolidate duplicate title tags:</strong> Map and write unique, admissions-optimized titles for all core pages.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="meta_desc"
                  checked={checkedItems.meta_desc}
                  onChange={() => toggleCheckItem("meta_desc")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="meta_desc" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Refactor empty meta descriptions:</strong> Ensure all crawled program URLs feature a unique description.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="headings"
                  checked={checkedItems.headings}
                  onChange={() => toggleCheckItem("headings")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="headings" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Resolve missing H1 heading tags:</strong> Verify that placement stats and curricula pages have single active H1 headers.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="a11y_alt"
                  checked={checkedItems.a11y_alt}
                  onChange={() => toggleCheckItem("a11y_alt")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="a11y_alt" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Remediate image alt tags & contrast:</strong> Apply semantic alt attributes to all student images and resolve layout coloring.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="orphan_pages"
                  checked={checkedItems.orphan_pages}
                  onChange={() => toggleCheckItem("orphan_pages")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="orphan_pages" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Interlink orphan placement directories:</strong> Link placement structures from high-traffic blogs to pass crawler equity.
                </label>
              </li>
            </ul>
          </GlassPanel>

          {/* Phase 2 Checklist */}
          <GlassPanel className="p-6">
            <div className="flex items-center gap-2 mb-4 border-b border-frost-300/40 pb-3">
              <span className="rounded-lg bg-amber-400/14 text-amber-500 p-1.5">
                <Calendar className="h-4 w-4" />
              </span>
              <h3 className="text-sm font-bold uppercase tracking-[0.14em] text-frost-900">Phase 2: Paid Campaign Tuning (Weeks 5-8)</h3>
            </div>
            <ul className="space-y-3">
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="landing_pages"
                  checked={checkedItems.landing_pages}
                  onChange={() => toggleCheckItem("landing_pages")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="landing_pages" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Launch dedicated PPC landers:</strong> Divert high-CPC campaign traffic away from general homepages and into converting forms.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="keyword_match"
                  checked={checkedItems.keyword_match}
                  onChange={() => toggleCheckItem("keyword_match")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="keyword_match" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Optimize keyword match types:</strong> Shift campaign terms to exact matches targeting active applicant queries.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="pixel_tracking"
                  checked={checkedItems.pixel_tracking}
                  onChange={() => toggleCheckItem("pixel_tracking")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="pixel_tracking" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Implement retargeting codes:</strong> Deploy conversion pixels to capture and retarget users reviewing admission structures.
                </label>
              </li>
            </ul>
          </GlassPanel>

          {/* Phase 3 Checklist */}
          <GlassPanel className="p-6">
            <div className="flex items-center gap-2 mb-4 border-b border-frost-300/40 pb-3">
              <span className="rounded-lg bg-violet-400/14 text-violet-500/80 p-1.5">
                <Calendar className="h-4 w-4" />
              </span>
              <h3 className="text-sm font-bold uppercase tracking-[0.14em] text-frost-900">Phase 3: Earned Authority Drive (Weeks 9-12)</h3>
            </div>
            <ul className="space-y-3">
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="pr_syndication"
                  checked={checkedItems.pr_syndication}
                  onChange={() => toggleCheckItem("pr_syndication")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="pr_syndication" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Target editorial backlink assets:</strong> Syndicate thought-leadership press content to acquire backlinks on national platforms.
                </label>
              </li>
              <li className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="alumni_reviews"
                  checked={checkedItems.alumni_reviews}
                  onChange={() => toggleCheckItem("alumni_reviews")}
                  className="mt-0.5 rounded border-frost-300 text-aqua-500 focus:ring-aqua-400 h-4 w-4 cursor-pointer"
                />
                <label htmlFor="alumni_reviews" className="text-xs text-frost-700 leading-relaxed cursor-pointer select-none">
                  <strong>Incentivize alumni peer feedback:</strong> Execute an email initiative prompting graduates to post authentic reviews online.
                </label>
              </li>
            </ul>
          </GlassPanel>
        </div>
      )}
    </>
  );
}
