import type { ReactNode } from "react";
import { GlassPanel } from "./GlassPanel";

interface MetricCardProps {
  label: string;
  value: string | number;
  hint?: string;
  icon?: ReactNode;
}

export function MetricCard({ label, value, hint, icon }: MetricCardProps) {
  return (
    <GlassPanel className="p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-obsidian-500">{label}</p>
          <p className="mt-3 text-2xl font-bold text-obsidian-900">{value}</p>
          {hint ? <p className="mt-2 text-sm text-obsidian-500">{hint}</p> : null}
        </div>
        {icon ? <div className="rounded-card bg-aqua-500/10 p-3 text-aqua-500">{icon}</div> : null}
      </div>
    </GlassPanel>
  );
}
