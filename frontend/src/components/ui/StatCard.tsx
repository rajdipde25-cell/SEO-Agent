import type { ReactNode } from "react";
import { ArrowDown, ArrowUp } from "lucide-react";
import { GlassPanel } from "./GlassPanel";
import { Sparkline } from "./Sparkline";
import { cn } from "./cn";

interface StatCardProps {
  label: string;
  value: string | number;
  subtitle?: string;
  icon?: ReactNode;
  /** signed percent or string trend display */
  change?: number;
  trendText?: string;
  trend?: number[];
  invert?: boolean;
  accent?: string;
}

export function StatCard({ label, value, subtitle, icon, change, trendText, trend, invert = false, accent = "#2563eb" }: StatCardProps) {
  const hasChange = typeof change === "number";
  const positive = hasChange ? (invert ? change < 0 : change >= 0) : true;
  const Arrow = hasChange && change < 0 ? ArrowDown : ArrowUp;
  const displayTrendText = trendText || (hasChange ? `${Math.abs(change)}% this week` : undefined);

  return (
    <GlassPanel className="interactive-lift flex flex-col justify-between p-5">
      <div>
        <div className="flex items-center gap-3">
          {icon ? (
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl" style={{ background: `${accent}18`, color: accent }}>
              {icon}
            </div>
          ) : null}
          <p className="text-xs font-bold text-obsidian-600 dark:text-obsidian-300">{label}</p>
        </div>
        <p className="mt-2.5 text-3xl font-black tracking-tight text-obsidian-900 dark:text-white">{value}</p>
      </div>

      <div className="mt-4 flex items-end justify-between gap-2">
        <div className="min-w-0">
          {subtitle ? <p className="truncate text-[11px] font-medium text-obsidian-400">{subtitle}</p> : null}
          {displayTrendText ? (
            <div className="mt-1.5 flex items-center gap-1">
              <span
                className={cn(
                  "inline-flex items-center gap-0.5 text-xs font-extrabold",
                  positive ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"
                )}
              >
                <Arrow className="h-3 w-3 stroke-[3]" aria-hidden />
                {displayTrendText}
              </span>
            </div>
          ) : null}
        </div>
        {trend && trend.length > 1 ? <Sparkline data={trend} color={accent} className="shrink-0" /> : null}
      </div>
    </GlassPanel>
  );
}
