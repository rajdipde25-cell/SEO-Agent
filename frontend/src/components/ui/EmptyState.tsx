import type { ReactNode } from "react";
import { CloudOff } from "lucide-react";
import { GlassPanel } from "./GlassPanel";

interface EmptyStateProps {
  title: string;
  description: string;
  action?: ReactNode;
}

export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <GlassPanel className="flex min-h-64 flex-col items-center justify-center p-8 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-frost-100 text-frost-600">
        <CloudOff aria-hidden className="h-5 w-5" />
      </div>
      <h2 className="text-lg font-semibold text-frost-900">{title}</h2>
      <p className="mt-2 max-w-md text-sm leading-6 text-frost-600">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </GlassPanel>
  );
}
