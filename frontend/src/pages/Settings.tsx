import { Shield, SlidersHorizontal, Users } from "lucide-react";
import { GlassPanel } from "../components/ui/GlassPanel";
import { MetricCard } from "../components/ui/MetricCard";
import { PageHeader } from "../components/ui/PageHeader";
import { useProjects, useProviders, useWebsites } from "../api/queries";

export default function Settings() {
  const projects = useProjects();
  const websites = useWebsites();
  const providers = useProviders();
  const orgId = localStorage.getItem("organization_id");

  return (
    <>
      <PageHeader
        eyebrow="Settings"
        title="Workspace configuration."
        description="A compact control surface for organization context, connected resources, and API-provider health."
      />
      <div className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Organization" value={orgId ? orgId.slice(0, 8) : "Unknown"} hint="JWT organization scope" icon={<Shield aria-hidden className="h-5 w-5" />} />
        <MetricCard label="Projects" value={projects.data?.length || 0} hint="Backend project rows" icon={<Users aria-hidden className="h-5 w-5" />} />
        <MetricCard label="Providers" value={providers.data?.length || 0} hint="AI routing configs" icon={<SlidersHorizontal aria-hidden className="h-5 w-5" />} />
      </div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <GlassPanel className="p-5">
          <h2 className="text-lg font-semibold text-frost-900">Connected websites</h2>
          <div className="mt-4 space-y-3">
            {(websites.data || []).map((website) => (
              <div key={website.id} className="rounded-2xl bg-white/58 p-4">
                <p className="font-semibold text-frost-900">{website.name}</p>
                <p className="mt-1 break-all text-sm text-frost-600">{website.root_url}</p>
              </div>
            ))}
            {!websites.data?.length ? <p className="text-sm text-frost-600">No websites connected yet.</p> : null}
          </div>
        </GlassPanel>
        <GlassPanel className="p-5">
          <h2 className="text-lg font-semibold text-frost-900">Accessibility and motion</h2>
          <div className="mt-4 space-y-3 text-sm leading-6 text-frost-600">
            <p>Controls use visible focus rings, semantic labels, and keyboard-accessible links and buttons.</p>
            <p>The interface respects reduced-motion preferences and avoids animation-dependent workflows.</p>
            <p>Large tables use a stable virtualized viewport after high row counts to reduce rendering pressure.</p>
          </div>
        </GlassPanel>
      </div>
    </>
  );
}
