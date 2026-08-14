import { cn } from "./cn";

const severityStyles: Record<string, string> = {
  critical: "bg-rose-50 text-rose-700 border-rose-200",
  high: "bg-orange-50 text-orange-700 border-orange-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  low: "bg-emerald-50 text-emerald-700 border-emerald-200",
  info: "bg-sky-50 text-sky-700 border-sky-200",
  completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  failed: "bg-rose-50 text-rose-700 border-rose-200",
  pending: "bg-obsidian-100 text-obsidian-600 border-obsidian-200",
  crawling: "bg-cyan-50 text-cyan-700 border-cyan-200",
  auditing: "bg-indigo-50 text-indigo-700 border-indigo-200",
  open: "bg-rose-50 text-rose-700 border-rose-200",
  in_progress: "bg-cyan-50 text-cyan-700 border-cyan-200",
  resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  ignored: "bg-obsidian-100 text-obsidian-600 border-obsidian-200",
  // Keyword Gap classifications
  missing: "bg-rose-50 text-rose-700 border-rose-200",
  weaker: "bg-amber-50 text-amber-800 border-amber-200",
  stronger: "bg-emerald-50 text-emerald-700 border-emerald-200",
  exclusive: "bg-sky-50 text-sky-700 border-sky-200",
  shared: "bg-obsidian-100 text-obsidian-600 border-obsidian-200"
};

const dotStyles: Record<string, string> = {
  critical: "bg-rose-500",
  high: "bg-orange-500",
  medium: "bg-amber-500",
  low: "bg-emerald-500",
  info: "bg-sky-500",
  completed: "bg-emerald-500",
  failed: "bg-rose-500",
  pending: "bg-obsidian-400",
  crawling: "bg-cyan-500",
  auditing: "bg-indigo-500",
  open: "bg-rose-500",
  in_progress: "bg-cyan-500",
  resolved: "bg-emerald-500",
  ignored: "bg-obsidian-400",
  missing: "bg-rose-500",
  weaker: "bg-amber-500",
  stronger: "bg-emerald-500",
  exclusive: "bg-sky-500",
  shared: "bg-obsidian-400"
};

export function StatusBadge({ value, className }: { value: string; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold capitalize", severityStyles[value] || severityStyles.info, className)}>
      <span className={cn("h-1.5 w-1.5 rounded-full", dotStyles[value] || dotStyles.info)} aria-hidden />
      {value.replaceAll("_", " ")}
    </span>
  );
}
