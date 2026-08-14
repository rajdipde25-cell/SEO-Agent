import { GlassPanel } from "./GlassPanel";

export function LoadingState({ label = "Loading workspace" }: { label?: string }) {
  return (
    <GlassPanel className="flex min-h-64 items-center justify-center p-8" role="status" aria-live="polite">
      <div className="flex items-center gap-3 text-sm font-semibold text-frost-600">
        <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-aqua-400" />
        {label}
      </div>
    </GlassPanel>
  );
}
