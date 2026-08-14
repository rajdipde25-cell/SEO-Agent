import { Link, useParams } from "react-router-dom";
import { useState } from "react";
import { ArrowLeft, ExternalLink, Sparkles, Check, GitPullRequest, Terminal } from "lucide-react";
import { useIssue, useIssuePatches, useProposePatch, useApplyPatch } from "../api/queries";
import { EmptyState } from "../components/ui/EmptyState";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { PageHeader } from "../components/ui/PageHeader";
import { StatusBadge } from "../components/ui/StatusBadge";
import type { Issue, UUID } from "../api/types";

function isExternalUrl(value: unknown): value is string {
  return typeof value === "string" && /^https?:\/\//i.test(value);
}

function LinkList({ urls }: { urls: string[] }) {
  if (!urls.length) {
    return <p className="text-sm text-obsidian-500">No affected URLs supplied.</p>;
  }

  return (
    <div className="space-y-2">
      {urls.map((url) => (
        <a
          key={url}
          className="focus-ring flex items-center justify-between gap-3 rounded-card border border-obsidian-200 bg-obsidian-50 px-4 py-3 text-sm font-semibold text-obsidian-800 transition-colors hover:bg-white"
          href={url}
          target="_blank"
          rel="noreferrer"
        >
          <span className="min-w-0 break-all">{url}</span>
          <ExternalLink aria-hidden className="h-4 w-4 shrink-0 text-obsidian-400" />
        </a>
      ))}
    </div>
  );
}

function EvidenceBlock({ evidence }: { evidence: Record<string, unknown>[] }) {
  if (!evidence.length) {
    return <p className="text-sm text-obsidian-500">No evidence payload was supplied for this issue.</p>;
  }

  return (
    <div className="space-y-3">
      {evidence.map((item, index) => {
        const sourceUrl = item.source_url || item.url || item.page_url;
        return (
          <div key={`${index}-${String(sourceUrl || item.description || "evidence")}`} className="rounded-card border border-obsidian-200 bg-obsidian-50 p-4">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <p className="text-sm font-semibold text-obsidian-900">{String(item.description || `Evidence ${index + 1}`)}</p>
                {item.snippet ? <p className="mt-2 text-sm leading-6 text-obsidian-500">{String(item.snippet)}</p> : null}
              </div>
              {isExternalUrl(sourceUrl) ? (
                <a className="focus-ring inline-flex items-center gap-2 rounded-card px-3 py-2 text-sm font-semibold text-aqua-600 hover:bg-white" href={sourceUrl} target="_blank" rel="noreferrer">
                  Open source
                  <ExternalLink aria-hidden className="h-4 w-4" />
                </a>
              ) : null}
            </div>
            <pre className="mt-3 max-h-56 overflow-auto rounded-card bg-obsidian-900 p-4 text-xs leading-5 text-obsidian-100">
              {JSON.stringify(item, null, 2)}
            </pre>
          </div>
        );
      })}
    </div>
  );
}

function AIRemediationPanel({ issueId }: { issueId: UUID }) {
  const patches = useIssuePatches(issueId);
  const proposePatch = useProposePatch();
  const applyPatch = useApplyPatch();

  const [branchName, setBranchName] = useState("");
  const [commitMsg, setCommitMsg] = useState("");
  const [prTitle, setPrTitle] = useState("");
  const [prBody, setPrBody] = useState("");
  const [successPrUrl, setSuccessPrUrl] = useState<string | null>(null);

  const activePatch = patches.data && patches.data.length > 0 ? patches.data[0] : null;

  const handlePropose = async () => {
    try {
      const p = await proposePatch.mutateAsync(issueId);
      setBranchName(`seo-fix/${issueId.slice(0, 8)}`);
      setCommitMsg(p.commit_message || "fix: SEO meta description issue");
      setPrTitle(`Fix: ${p.file_path} meta tags`);
      setPrBody(`This Pull Request automatically resolves the SEO issue on ${p.file_path} using the AI Remediation agent.`);
    } catch (err: any) {
      alert(err?.message || "Failed to generate patch proposal. Make sure the LLM config is set.");
    }
  };

  const handleApply = async () => {
    if (!activePatch) return;
    try {
      const result = await applyPatch.mutateAsync({
        issueId,
        patchId: activePatch.id,
        file_path: activePatch.file_path,
        file_content: activePatch.file_content,
        commit_message: commitMsg || activePatch.commit_message,
        title: prTitle || "Fix SEO issue",
        body: prBody || "PR description body",
        branch_name: branchName || undefined
      });
      if (result.vcs_pr_url) {
        setSuccessPrUrl(result.vcs_pr_url);
      } else {
        alert("Patch applied successfully! Draft Pull Request created.");
      }
    } catch (err: any) {
      alert(err?.message || "Failed to apply patch and push Pull Request.");
    }
  };

  return (
    <GlassPanel className="p-5">
      <div className="flex items-center gap-2">
        <Sparkles className="h-5 w-5 text-[#00a3ff]" />
        <h2 className="text-lg font-bold text-obsidian-900">AI Remediation (Autonomous Fix)</h2>
      </div>

      {successPrUrl ? (
        <div className="mt-4 rounded-card border border-emerald-200 bg-emerald-50/50 p-4 text-emerald-900">
          <div className="flex items-center gap-2 font-semibold">
            <Check className="h-5 w-5 text-emerald-600" />
            <span>Autonomous Fix Pushed Successfully!</span>
          </div>
          <p className="mt-2 text-sm text-emerald-700">
            The AI Agent generated the fix and pushed it to your GitHub repository. You can review and merge the Draft Pull Request here:
          </p>
          <a
            href={successPrUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-3 inline-flex items-center gap-2 rounded-card bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            <GitPullRequest className="h-4 w-4" />
            Open Draft Pull Request
          </a>
        </div>
      ) : activePatch ? (
        <div className="mt-4 space-y-4">
          <div>
            <span className="text-xs font-bold text-obsidian-400 uppercase tracking-wider">Target File</span>
            <div className="mt-1 flex items-center gap-2 rounded-card bg-obsidian-900 px-3 py-2 text-xs font-mono text-obsidian-100">
              <Terminal className="h-4 w-4 text-aqua-400" />
              <span>{activePatch.file_path}</span>
            </div>
          </div>

          <div>
            <span className="text-xs font-bold text-obsidian-400 uppercase tracking-wider">Proposed Changes (Diff)</span>
            <pre className="mt-1 max-h-60 overflow-auto rounded-card bg-obsidian-950 p-4 text-xs font-mono text-emerald-400 border border-obsidian-800">
              {activePatch.unified_diff}
            </pre>
          </div>

          {activePatch.status === "applied_externally" || activePatch.vcs_pr_url ? (
            <div className="rounded-card border border-[#00a3ff]/20 bg-[#00a3ff]/5 p-4 text-obsidian-900">
              <div className="flex items-center gap-2 font-semibold text-[#00a3ff]">
                <GitPullRequest className="h-5 w-5" />
                <span>PR Already Opened</span>
              </div>
              <p className="mt-2 text-sm text-obsidian-500">
                A draft pull request has already been opened for this proposed fix.
              </p>
              {activePatch.vcs_pr_url ? (
                <a
                  href={activePatch.vcs_pr_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-3 inline-flex items-center gap-2 rounded-card bg-[#00a3ff] px-4 py-2 text-sm font-semibold text-white hover:bg-[#008bdb]"
                >
                  Open Draft Pull Request
                </a>
              ) : null}
            </div>
          ) : (
            <div className="space-y-3 border-t border-obsidian-100 pt-3">
              <h3 className="text-sm font-bold text-obsidian-800">GitHub Pull Request Details</h3>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="text-xs font-semibold text-obsidian-500">Branch Name</label>
                  <input
                    value={branchName}
                    onChange={(e) => setBranchName(e.target.value)}
                    placeholder="e.g. seo-fix/meta-tags"
                    className="focus-ring mt-1 h-9 w-full rounded-card border border-obsidian-200 px-3 text-xs"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-obsidian-500">Commit Message</label>
                  <input
                    value={commitMsg}
                    onChange={(e) => setCommitMsg(e.target.value)}
                    placeholder="e.g. fix(seo): missing meta tag"
                    className="focus-ring mt-1 h-9 w-full rounded-card border border-obsidian-200 px-3 text-xs"
                  />
                </div>
              </div>
              <div className="grid gap-3">
                <div>
                  <label className="text-xs font-semibold text-obsidian-500">PR Title</label>
                  <input
                    value={prTitle}
                    onChange={(e) => setPrTitle(e.target.value)}
                    placeholder="e.g. Fix missing description on main page"
                    className="focus-ring mt-1 h-9 w-full rounded-card border border-obsidian-200 px-3 text-xs"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-obsidian-500">PR Description</label>
                  <textarea
                    value={prBody}
                    onChange={(e) => setPrBody(e.target.value)}
                    rows={2}
                    placeholder="Describe the change..."
                    className="focus-ring mt-1 w-full rounded-card border border-obsidian-200 p-2 text-xs"
                  />
                </div>
              </div>

              <button
                onClick={handleApply}
                disabled={applyPatch.isPending}
                className="w-full flex items-center justify-center gap-2 rounded-card bg-[#00a3ff] py-2.5 text-sm font-bold text-white hover:bg-[#008bdb] disabled:bg-obsidian-200"
              >
                {applyPatch.isPending ? "Pushing to GitHub..." : "Apply Fix & Create GitHub Draft PR"}
              </button>
            </div>
          )}
        </div>
      ) : (
        <div className="mt-4 text-center py-2">
          <p className="text-sm text-obsidian-500 mb-4">
            No proposed fixes exist for this issue yet. Click below to let the AI agent write the fix.
          </p>
          <button
            onClick={handlePropose}
            disabled={proposePatch.isPending}
            className="inline-flex items-center gap-2 rounded-card bg-obsidian-900 px-5 py-2.5 text-sm font-bold text-white hover:bg-obsidian-800 disabled:bg-obsidian-200"
          >
            {proposePatch.isPending ? "Generating Fix..." : "Generate Code Fix with AI"}
          </button>
        </div>
      )}
    </GlassPanel>
  );
}

export function IssueDetailContent({ item }: { item: Issue }) {
  const affectedUrls = item.affected_urls || [];

  return (
    <div className="grid gap-5 xl:grid-cols-[1.15fr_0.85fr]">
      <div className="space-y-5">
        <AIRemediationPanel issueId={item.id} />

        <GlassPanel className="p-5">
          <h2 className="text-lg font-bold text-obsidian-900">Affected URLs</h2>
          <div className="mt-4">
            <LinkList urls={affectedUrls} />
          </div>
        </GlassPanel>

        <GlassPanel className="p-5">
          <h2 className="text-lg font-bold text-obsidian-900">Evidence</h2>
          <div className="mt-4">
            <EvidenceBlock evidence={item.evidence || []} />
          </div>
        </GlassPanel>
      </div>

      <div className="space-y-5">
        <GlassPanel className="p-5">
          <h2 className="text-lg font-bold text-obsidian-900">Impact</h2>
          <div className="mt-4 space-y-4 text-sm leading-6 text-obsidian-500">
            <div>
              <p className="font-semibold text-obsidian-900">Business</p>
              <p>{item.business_impact || "No business impact supplied."}</p>
            </div>
            <div>
              <p className="font-semibold text-obsidian-900">SEO</p>
              <p>{item.seo_impact || "No SEO impact supplied."}</p>
            </div>
          </div>
        </GlassPanel>

        <GlassPanel className="p-5">
          <h2 className="text-lg font-bold text-obsidian-900">Implementation Guidance</h2>
          <p className="mt-4 whitespace-pre-wrap text-sm leading-6 text-obsidian-500">{item.implementation_guidance || "No implementation guidance supplied."}</p>
          {item.google_doc_url ? (
            <a className="focus-ring mt-5 inline-flex items-center gap-2 rounded-card border border-obsidian-300 bg-white px-4 py-2 text-sm font-semibold text-obsidian-800 hover:bg-obsidian-50" href={item.google_doc_url} target="_blank" rel="noreferrer">
              Open documentation
              <ExternalLink aria-hidden className="h-4 w-4" />
            </a>
          ) : null}
        </GlassPanel>

        <GlassPanel className="p-5">
          <h2 className="text-lg font-bold text-obsidian-900">Technical Context</h2>
          <pre className="mt-4 max-h-72 overflow-auto rounded-card bg-obsidian-900 p-4 text-xs leading-5 text-obsidian-100">
            {JSON.stringify(item.tech_stack_guidance || {}, null, 2)}
          </pre>
        </GlassPanel>
      </div>
    </div>
  );
}

export default function IssueDetail() {
  const { issueId } = useParams();
  const issue = useIssue(issueId);

  if (issue.isLoading) {
    return <LoadingState label="Loading issue detail" />;
  }

  if (!issue.data) {
    return <EmptyState title="Issue not found" description="The selected issue could not be loaded from the backend." />;
  }

  const item = issue.data;

  return (
    <>
      <Link className="focus-ring mb-5 inline-flex items-center gap-2 rounded-card px-3 py-2 text-sm font-semibold text-obsidian-500 hover:bg-white hover:text-obsidian-900" to="/issues">
        <ArrowLeft aria-hidden className="h-4 w-4" />
        Back to issues
      </Link>
      <PageHeader
        eyebrow={item.rule_id}
        title={item.title}
        description={item.description || "Backend issue detail"}
        actions={
          <>
            <StatusBadge value={item.severity} />
            <StatusBadge value={item.status} />
          </>
        }
      />
      <IssueDetailContent item={item} />
    </>
  );
}
