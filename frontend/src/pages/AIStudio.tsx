import { useState } from "react";
import { Bot, CheckCircle2, Cpu, Plus, ShieldAlert } from "lucide-react";
import { DataTable, type Column } from "../components/ui/DataTable";
import { EmptyState } from "../components/ui/EmptyState";
import { LoadingState } from "../components/ui/LoadingState";
import { MetricCard } from "../components/ui/MetricCard";
import { PageHeader } from "../components/ui/PageHeader";
import { StatusBadge } from "../components/ui/StatusBadge";
import { Button } from "../components/ui/Button";
import { GlassPanel } from "../components/ui/GlassPanel";
import { Field } from "../components/ui/Field";
import { useProviders, useAddProvider, useUpdateProvider, useDeleteProvider, useTestProvider } from "../api/queries";
import { apiRequest } from "../api/client";
import type { AIProviderConfig, UUID } from "../api/types";

export default function AIStudio() {
  const providers = useProviders();
  const addProvider = useAddProvider();
  const updateProvider = useUpdateProvider();
  const deleteProvider = useDeleteProvider();
  const testProvider = useTestProvider();

  // Form state
  const [showAddForm, setShowAddForm] = useState(false);
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Test and error states
  const [testingId, setTestingId] = useState<UUID | null>(null);
  const [testStatus, setTestStatus] = useState<Record<string, { ok: boolean; message: string }>>({});
  const [actionError, setActionError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  // Edit-model state
  const [editingId, setEditingId] = useState<UUID | null>(null);
  const [editModel, setEditModel] = useState("");
  const [editCostTier, setEditCostTier] = useState(2);
  const [editError, setEditError] = useState<string | null>(null);
  const [isSavingEdit, setIsSavingEdit] = useState(false);
  // Models discovered per-provider by the "Test" action (endpoint returns discovered_models)
  const [discoveredModels, setDiscoveredModels] = useState<Record<string, string[]>>({});

  const rows = providers.data || [];

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setActionError(null);

    if (!baseUrl.trim()) {
      setFormError("Base URL is required.");
      return;
    }

    setIsSubmitting(true);
    try {
      // 1. Probe the endpoint to detect settings automatically
      const probed = await apiRequest<{
        name: string;
        api_format: string;
        model: string;
        cost_tier: number;
        capabilities: Record<string, boolean>;
      }>("/providers/probe", {
        method: "POST",
        body: JSON.stringify({
          base_url: baseUrl.trim(),
          api_key: apiKey.trim() || undefined
        }),
        headers: { "Content-Type": "application/json" }
      });

      // 2. Save the provider using the auto-discovered configurations
      await addProvider.mutateAsync({
        name: probed.name,
        api_format: probed.api_format,
        base_url: baseUrl.trim(),
        api_key: apiKey.trim() || undefined,
        model: probed.model,
        cost_tier: probed.cost_tier,
        timeout_s: 60,
        capabilities: probed.capabilities
      });

      // Clear form
      setBaseUrl("");
      setApiKey("");
      setShowAddForm(false);
    } catch (err: any) {
      setFormError(err.message || "Failed to probe or save the AI Provider. Make sure the Base URL is correct and reachable.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: UUID) => {
    setActionError(null);
    if (!window.confirm("Are you sure you want to delete this AI Provider configuration?")) {
      return;
    }
    try {
      await deleteProvider.mutateAsync(id);
    } catch (err: any) {
      setActionError(err.message || "Failed to delete AI Provider.");
    }
  };

  const handleTest = async (id: UUID) => {
    setActionError(null);
    setTestingId(id);
    try {
      const res = await testProvider.mutateAsync(id);
      if (res.discovered_models && res.discovered_models.length) {
        setDiscoveredModels((prev) => ({ ...prev, [id]: res.discovered_models! }));
      }
      if (res.ok) {
        setTestStatus((prev) => ({
          ...prev,
          [id]: { ok: true, message: `Connected! Latency: ${res.latency_ms || 0}ms.` }
        }));
      } else {
        setTestStatus((prev) => ({
          ...prev,
          [id]: { ok: false, message: res.error || "Probe failed." }
        }));
      }
    } catch (err: any) {
      setTestStatus((prev) => ({
        ...prev,
        [id]: { ok: false, message: err.message || "Network test failure." }
      }));
    } finally {
      setTestingId(null);
    }
  };

  const startEdit = (provider: AIProviderConfig) => {
    setActionError(null);
    setEditError(null);
    setEditingId(provider.id);
    setEditModel(provider.model);
    setEditCostTier(provider.cost_tier ?? 2);
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditModel("");
    setEditError(null);
  };

  const handleSaveEdit = async (provider: AIProviderConfig) => {
    setEditError(null);
    if (!editModel.trim()) {
      setEditError("Model name is required.");
      return;
    }
    setIsSavingEdit(true);
    try {
      // PUT replaces the whole record, so resend the existing config
      // fields and only change model + cost_tier. api_key is omitted so the
      // stored (encrypted) key is preserved.
      await updateProvider.mutateAsync({
        providerId: provider.id,
        provider: {
          name: provider.name,
          api_format: provider.api_format,
          base_url: provider.base_url,
          model: editModel.trim(),
          timeout_s: provider.timeout_s ?? 60,
          capabilities: provider.capabilities,
          cost_tier: editCostTier
        }
      });
      cancelEdit();
    } catch (err: any) {
      setEditError(err.message || "Failed to update the provider.");
    } finally {
      setIsSavingEdit(false);
    }
  };

  const columns: Column<AIProviderConfig>[] = [
    { key: "name", label: "Provider", sortable: true, render: (provider) => <span className="font-semibold text-frost-900">{provider.name}</span> },
    { key: "api_format", label: "Format", sortable: true, render: (provider) => <span className="uppercase text-xs font-semibold">{provider.api_format}</span> },
    {
      key: "model",
      label: "Model",
      sortable: true,
      render: (provider) => {
        if (editingId !== provider.id) {
          return <span className="font-medium text-frost-900">{provider.model}</span>;
        }
        const models = discoveredModels[provider.id] || [];
        return (
          <div className="flex flex-col gap-1.5 min-w-[220px]">
            {models.length > 0 && (
              <select
                className="focus-ring h-8 rounded-lg border border-frost-300/60 bg-white/80 px-2 text-xs text-frost-900"
                value={models.includes(editModel) ? editModel : ""}
                onChange={(e) => {
                  if (e.target.value) setEditModel(e.target.value);
                }}
              >
                <option value="">— pick a discovered model —</option>
                {models.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            )}
            <input
              className="focus-ring h-8 rounded-lg border border-frost-300/60 bg-white/80 px-2 text-xs text-frost-900"
              value={editModel}
              onChange={(e) => setEditModel(e.target.value)}
              placeholder="e.g. claude-sonnet-5"
            />
            {editError && <span className="text-[11px] text-rose-600">{editError}</span>}
            {models.length === 0 && (
              <span className="text-[11px] text-frost-500">Tip: run “Test” first to auto-list available models.</span>
            )}
          </div>
        );
      }
    },
    {
      key: "cost_tier",
      label: "Cost Tier",
      sortable: true,
      render: (provider) =>
        editingId === provider.id ? (
          <select
            className="focus-ring h-8 rounded-lg border border-frost-300/60 bg-white/80 px-2 text-xs text-frost-900"
            value={editCostTier}
            onChange={(e) => setEditCostTier(Number(e.target.value))}
          >
            {[1, 2, 3, 4, 5].map((t) => (
              <option key={t} value={t}>
                Tier {t}
              </option>
            ))}
          </select>
        ) : (
          <span>Tier {provider.cost_tier}</span>
        )
    },
    { key: "last_health_check_ok", label: "Health", render: (provider) => <StatusBadge value={provider.last_health_check_ok ? "completed" : provider.last_health_check_ok === false ? "failed" : "pending"} /> },
    {
      key: "id",
      label: "Actions",
      render: (provider) =>
        editingId === provider.id ? (
          <div className="flex items-center gap-2">
            <Button
              variant="primary"
              className="px-3 py-1 text-xs min-h-8"
              onClick={() => handleSaveEdit(provider)}
              disabled={isSavingEdit}
            >
              {isSavingEdit ? "Saving..." : "Save"}
            </Button>
            <Button variant="ghost" className="px-3 py-1 text-xs min-h-8" onClick={cancelEdit} disabled={isSavingEdit}>
              Cancel
            </Button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              className="px-3 py-1 text-xs min-h-8"
              onClick={() => startEdit(provider)}
            >
              Edit
            </Button>
            <Button
              variant="secondary"
              className="px-3 py-1 text-xs min-h-8"
              onClick={() => handleTest(provider.id)}
              disabled={testingId === provider.id}
            >
              {testingId === provider.id ? "Testing..." : "Test"}
            </Button>
            <Button
              variant="danger"
              className="px-3 py-1 text-xs min-h-8"
              onClick={() => handleDelete(provider.id)}
            >
              Delete
            </Button>
          </div>
        )
    }
  ];

  return (
    <>
      <PageHeader
        eyebrow="AI Studio"
        title="Provider routing and health."
        description="Configure AI gateways and health metadata. Routing is automatic by default — click Edit on any provider to pin a specific model or adjust its cost tier."
        actions={
          !showAddForm ? (
            <Button variant="primary" icon={<Plus className="h-4 w-4" />} onClick={() => setShowAddForm(true)}>
              Add Provider
            </Button>
          ) : undefined
        }
      />

      {actionError && (
        <div className="mb-4 flex items-start gap-3 rounded-2xl bg-rose-500/10 p-4 text-sm text-rose-700">
          <ShieldAlert className="h-5 w-5 shrink-0 mt-0.5" />
          <p>{actionError}</p>
        </div>
      )}

      {showAddForm && (
        <GlassPanel className="mb-6 p-6">
          <form onSubmit={handleAdd} className="space-y-4">
            <h2 className="text-lg font-semibold text-frost-900 mb-4">New AI Provider Configuration</h2>
            
            {formError && (
              <div className="flex items-start gap-3 rounded-2xl bg-rose-500/10 p-4 text-sm text-rose-700">
                <ShieldAlert className="h-5 w-5 shrink-0 mt-0.5" />
                <p>{formError}</p>
              </div>
            )}

            <div className="grid gap-4 md:grid-cols-2">
              <Field
                label="Endpoint / Base URL"
                placeholder="e.g. https://api.openai.com/v1"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                required
              />
              <Field
                label="API Key (Plaintext in-transit)"
                type="password"
                placeholder="Leave blank if no key required"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
              />
            </div>

            <div className="mt-6 flex justify-end gap-3 pt-4 border-t border-frost-300/40">
              <Button type="button" variant="ghost" onClick={() => setShowAddForm(false)} disabled={isSubmitting}>
                Cancel
              </Button>
              <Button type="submit" variant="primary" disabled={isSubmitting}>
                {isSubmitting ? "Probing & Saving..." : "Save Configuration"}
              </Button>
            </div>
          </form>
        </GlassPanel>
      )}

      <div className="mb-6 grid gap-4 md:grid-cols-3">
        <MetricCard label="Providers" value={rows.length} hint="Configured gateways" icon={<Bot aria-hidden className="h-5 w-5" />} />
        <MetricCard label="Healthy" value={rows.filter((row) => row.last_health_check_ok).length} hint="Last probe OK" icon={<CheckCircle2 aria-hidden className="h-5 w-5" />} />
        <MetricCard label="Formats" value={new Set(rows.map((row) => row.api_format)).size} hint="API dialects" icon={<Cpu aria-hidden className="h-5 w-5" />} />
      </div>

      {/* Render testing results inline if available */}
      {Object.entries(testStatus).map(([id, status]) => {
        const row = rows.find((r) => r.id === id);
        if (!row) return null;
        return (
          <div
            key={id}
            className={`mb-4 flex items-center justify-between rounded-2xl p-4 text-sm ${
              status.ok ? "bg-emerald-500/10 text-emerald-700" : "bg-rose-500/10 text-rose-700"
            }`}
          >
            <div className="flex items-center gap-2">
              <span className="font-semibold">{row.name}:</span>
              <span>{status.message}</span>
            </div>
            <Button
              variant="ghost"
              className="min-h-8 px-2 text-xs hover:bg-transparent"
              onClick={() => {
                setTestStatus((prev) => {
                  const updated = { ...prev };
                  delete updated[id];
                  return updated;
                });
              }}
            >
              Dismiss
            </Button>
          </div>
        );
      })}

      {providers.isLoading ? (
        <LoadingState label="Loading providers" />
      ) : rows.length ? (
        <DataTable columns={columns} data={rows} getRowKey={(row) => row.id} />
      ) : (
        <EmptyState
          title="No AI providers configured"
          description="Create provider records directly to enable capability-based AI routing and health checks."
          action={
            <Button variant="primary" onClick={() => setShowAddForm(true)}>
              Configure First Provider
            </Button>
          }
        />
      )}
    </>
  );
}
