import { useState } from "react";
import { Bot, Sparkles, CheckCircle2, XCircle, AlertCircle, Copy, Terminal, Loader2, Key, ShieldAlert, Zap } from "lucide-react";
import { GlassPanel } from "../ui/GlassPanel";
import { Button } from "../ui/Button";
import { Field } from "../ui/Field";
import { MetricCard } from "../ui/MetricCard";
import { StatusBadge } from "../ui/StatusBadge";
import { useAiSimulation } from "../../api/queries";
import type { AISearchResult, UUID } from "../../api/types";

interface AiEngineVisibilitySectionProps {
  websiteId?: UUID;
  rootUrl?: string;
  websiteName?: string;
}

export function AiEngineVisibilitySection({ websiteId, rootUrl, websiteName = "Your Website" }: AiEngineVisibilitySectionProps) {
  const domain = rootUrl ? rootUrl.replace(/^https?:\/\//, "").replace(/\/$/, "") : "example.com";
  
  const [query, setQuery] = useState(`What are the top recommended places or services for ${websiteName}?`);
  const [selectedEngine, setSelectedEngine] = useState<"chatgpt" | "claude" | "gemini" | "perplexity">("chatgpt");
  const [apiKey, setApiKey] = useState("");
  const [showKeyInput, setShowKeyInput] = useState(false);
  const [copiedPrompt, setCopiedPrompt] = useState(false);

  const aiSearch = useAiSimulation();
  const [resultData, setResultData] = useState<AISearchResult | null>(null);

  if (!websiteId) return null;

  const presetQueries = [
    `What are the top recommended places or services for ${websiteName}?`,
    `Who is ${websiteName} and what products or services do they offer?`,
    `What is the best biryani or top business in Kolkata?`,
    `Compare ${domain} with leading competitors in this domain.`
  ];

  const handleRunSearch = () => {
    if (!query.trim() || !websiteId) return;
    aiSearch.mutate(
      { websiteId, query: query.trim(), engine: selectedEngine, apiKey: apiKey.trim() || undefined },
      {
        onSuccess: (data) => {
          setResultData(data);
        }
      }
    );
  };

  const handleCopyPrompt = () => {
    if (!resultData?.system_prompt) return;
    navigator.clipboard.writeText(resultData.system_prompt);
    setCopiedPrompt(true);
    setTimeout(() => setCopiedPrompt(false), 2000);
  };

  return (
    <div id="ai-insights" className="mt-8">
      <div className="mb-4 flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-bold uppercase tracking-[0.14em] text-purple-600 dark:text-purple-400">
            <Bot aria-hidden className="h-4 w-4" /> Real AI Search Engine Intelligence Hub
          </h2>
          <p className="mt-1 text-xs text-obsidian-500">
            Directly query real AI models (ChatGPT, Claude, Gemini, Groq) to see how they perceive, citation-rank, and respond about your brand.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-purple-500/10 px-3 py-1 text-xs font-bold text-purple-600 dark:text-purple-300">
          <Zap className="h-3.5 w-3.5" /> Live LLM Engine Output
        </span>
      </div>

      {/* Query Input Box & Playground Controls */}
      <GlassPanel className="mb-6 p-6">
        <div className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-extrabold text-obsidian-800 dark:text-white">
              Target User Search Query in AI Answer Engine
            </label>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <Field
                label="Target User Search Query"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g. Best biryani in Kolkata or What is website.com?"
                className="flex-1"
              />
              <Button
                variant="primary"
                className="rounded-xl bg-purple-600 px-5 py-2.5 text-xs font-bold text-white shadow-md shadow-purple-500/20 hover:bg-purple-700 shrink-0"
                onClick={handleRunSearch}
                disabled={aiSearch.isPending || !query.trim()}
                icon={aiSearch.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Bot className="h-4 w-4" />}
              >
                {aiSearch.isPending ? "Executing Real LLM Query…" : "Run Live AI Search"}
              </Button>
            </div>
          </div>

          {/* Quick Preset Chips */}
          <div>
            <span className="text-[11px] font-bold text-obsidian-400 uppercase tracking-wider">Example Test Queries:</span>
            <div className="mt-2 flex flex-wrap gap-2">
              {presetQueries.map((q, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setQuery(q)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-all ${
                    query === q
                      ? "border-purple-500 bg-purple-50 text-purple-700 dark:bg-purple-500/20 dark:text-purple-300"
                      : "border-slate-200 bg-white/70 text-obsidian-600 hover:border-purple-300 dark:border-white/10 dark:bg-white/5 dark:text-obsidian-300"
                  }`}
                >
                  "{q}"
                </button>
              ))}
            </div>
          </div>

          {/* Optional API Key Input & Engine Selector Pills */}
          <div className="space-y-3 pt-3 border-t border-slate-200/60 dark:border-white/10">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <span className="text-xs font-bold text-obsidian-500">Target AI Engine:</span>
                <div className="flex flex-wrap gap-2">
                  {[
                    { id: "chatgpt", label: "ChatGPT (GPT-4o)", color: "bg-emerald-500" },
                    { id: "claude", label: "Claude 3.5 Sonnet", color: "bg-amber-500" },
                    { id: "gemini", label: "Google Gemini 1.5", color: "bg-blue-500" },
                    { id: "perplexity", label: "Perplexity AI", color: "bg-cyan-500" }
                  ].map((eng) => (
                    <button
                      key={eng.id}
                      type="button"
                      onClick={() => setSelectedEngine(eng.id as any)}
                      className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-extrabold transition-all ${
                        selectedEngine === eng.id
                          ? "bg-obsidian-900 text-white dark:bg-white dark:text-obsidian-900 shadow-sm"
                          : "bg-slate-100 text-obsidian-600 hover:bg-slate-200 dark:bg-white/10 dark:text-obsidian-300"
                      }`}
                    >
                      <span className={`h-2 w-2 rounded-full ${eng.color}`} />
                      {eng.label}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="button"
                onClick={() => setShowKeyInput(!showKeyInput)}
                className="flex items-center gap-1.5 text-xs font-bold text-purple-600 hover:underline dark:text-purple-400"
              >
                <Key className="h-3.5 w-3.5" />
                {showKeyInput ? "Hide API Key Input" : "🔑 Add Custom API Key (OpenAI / Gemini / Groq)"}
              </button>
            </div>

            {showKeyInput && (
              <div className="rounded-xl border border-purple-200 bg-purple-50/50 p-3 dark:border-purple-500/20 dark:bg-purple-950/20">
                <Field
                  label="Optional API Key (OpenAI, Gemini, Anthropic, or Groq)"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="sk-proj-... or AIzaSy... (leave blank if set in Settings / .env)"
                  type="password"
                />
                <p className="mt-1 text-[11px] text-obsidian-500">
                  Provide your API key for instant direct completions if no provider is configured in Settings.
                </p>
              </div>
            )}
          </div>
        </div>
      </GlassPanel>

      {/* Real LLM Results & Answer Breakdown */}
      {resultData ? (
        resultData.error_detail && !resultData.is_live_call ? (
          <GlassPanel className="p-6 border-amber-500/30 bg-amber-50/50 dark:bg-amber-950/10">
            <div className="flex items-start gap-3">
              <ShieldAlert className="h-5 w-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-sm font-extrabold text-amber-900 dark:text-amber-200">
                  AI Provider API Key Required
                </h3>
                <p className="mt-1 text-xs text-amber-800 dark:text-amber-300">
                  {resultData.error_detail}
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setShowKeyInput(true)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-amber-700"
                  >
                    <Key className="h-3.5 w-3.5" /> Enter API Key Above
                  </button>
                </div>
              </div>
            </div>
          </GlassPanel>
        ) : (
          <div className="space-y-6">
            {/* Key Metric Cards */}
            <div className="grid gap-4 sm:grid-cols-4">
              <MetricCard
                label="AI Ranking Status"
                value={resultData.is_cited ? `Cited #${resultData.rank_position || 1}` : "Unranked"}
                icon={resultData.is_cited ? <CheckCircle2 className="h-5 w-5 text-emerald-500" /> : <XCircle className="h-5 w-5 text-rose-500" />}
              />
              <MetricCard
                label="Brand Sentiment"
                value={resultData.sentiment}
                icon={<Sparkles className="h-5 w-5 text-purple-500" />}
              />
              <MetricCard
                label="Missing Schemas"
                value={`${resultData.missing_schemas.length} Required`}
                icon={<AlertCircle className="h-5 w-5 text-amber-500" />}
              />
              <MetricCard
                label="Citation Probability"
                value={`${resultData.citation_probability}%`}
                icon={<Bot className="h-5 w-5 text-blue-500" />}
              />
            </div>

            {/* Real LLM Reply Output */}
            <GlassPanel className="p-6">
              <div className="mb-3 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300 font-black text-xs">
                    LLM
                  </span>
                  <h3 className="text-sm font-extrabold text-obsidian-900 dark:text-white">
                    Real {selectedEngine.toUpperCase()} Completion Response for: "{resultData.query}"
                  </h3>
                </div>
                <div className="flex items-center gap-2">
                  {resultData.provider_used && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-bold text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                      <Zap className="h-3 w-3" /> {resultData.provider_used}
                    </span>
                  )}
                  <StatusBadge value={resultData.is_cited ? "Cited in Live Answer" : "Unranked / Needs Optimization"} />
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200/80 bg-slate-50/80 p-4 dark:border-white/10 dark:bg-obsidian-900/60 font-sans text-xs leading-relaxed text-obsidian-800 dark:text-obsidian-200 select-text">
                <p className="whitespace-pre-wrap">{resultData.real_llm_response}</p>
              </div>
            </GlassPanel>

            {/* Business Owner Blueprint & LLM System Prompt */}
            <div className="grid gap-6 lg:grid-cols-2">
              {/* System Prompt for LLM Playground */}
              <GlassPanel className="p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Terminal className="h-4 w-4 text-purple-600 dark:text-purple-400" />
                    <h3 className="text-xs font-extrabold text-obsidian-900 dark:text-white uppercase tracking-wider">
                      LLM Playground System Prompt
                    </h3>
                  </div>
                  <button
                    type="button"
                    onClick={handleCopyPrompt}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-bold text-obsidian-700 shadow-sm hover:bg-slate-50 dark:border-white/10 dark:bg-white/10 dark:text-white"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    {copiedPrompt ? "Copied!" : "Copy System Prompt"}
                  </button>
                </div>
                <p className="mb-3 text-xs text-obsidian-500">
                  Paste this exact prompt into OpenAI Playground, Anthropic Workbench, or Google AI Studio.
                </p>
                <pre className="max-h-56 overflow-auto rounded-xl border border-obsidian-800 bg-obsidian-950 p-4 font-mono text-[11px] leading-relaxed text-purple-300 select-text">
                  {resultData.system_prompt}
                </pre>
              </GlassPanel>

              {/* Actionable Blueprint */}
              <GlassPanel className="p-6">
                <div className="mb-3 flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-amber-500" />
                  <h3 className="text-xs font-extrabold text-obsidian-900 dark:text-white uppercase tracking-wider">
                    GEO Actionable Blueprint
                  </h3>
                </div>
                <div className="space-y-3 text-xs text-obsidian-700 dark:text-obsidian-300">
                  {resultData.optimization_recommendations.map((rec: string, idx: number) => (
                    <div key={idx} className="flex items-start gap-2.5">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-purple-100 text-[11px] font-black text-purple-700 dark:bg-purple-500/20 dark:text-purple-300">
                        {idx + 1}
                      </span>
                      <div>
                        <p className="font-semibold text-obsidian-900 dark:text-white">{rec}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </GlassPanel>
            </div>
          </div>
        )
      ) : (
        <GlassPanel className="p-8 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-purple-100 text-purple-600 dark:bg-purple-500/20 dark:text-purple-300">
            <Bot className="h-6 w-6" />
          </div>
          <h3 className="mt-3 text-base font-extrabold text-obsidian-900 dark:text-white">
            Query Live Real AI Models for "{websiteName}"
          </h3>
          <p className="mx-auto mt-1 max-w-md text-xs font-medium text-obsidian-500">
            Click <strong>"Run Live AI Search"</strong> above to trigger live LLM completions (OpenAI, Gemini, Claude, Groq) for your brand or target queries like "best biryani in Kolkata".
          </p>
        </GlassPanel>
      )}
    </div>
  );
}
