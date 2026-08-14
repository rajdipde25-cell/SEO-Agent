import { useId } from "react";
import { cn } from "./cn";
import { Loader2 } from "lucide-react";

interface ScoreGaugeProps {
  /** 0–100 or null if no completed scan score yet */
  score: number | null;
  size?: number;
  strokeWidth?: number;
  label?: string;
  className?: string;
  isScanning?: boolean;
}

function bandColor(score: number | null, isScanning?: boolean) {
  if (score === null || score === undefined) {
    if (isScanning) return { stroke1: "#3b82f6", stroke2: "#06b6d4", text: "text-blue-600 dark:text-blue-400", word: "Scanning..." };
    return { stroke1: "#94a3b8", stroke2: "#64748b", text: "text-slate-500", word: "Pending Audit" };
  }
  if (score >= 80) return { stroke1: "#3b82f6", stroke2: "#8b5cf6", text: "text-emerald-600 dark:text-emerald-400", word: "Excellent" };
  if (score >= 60) return { stroke1: "#f59e0b", stroke2: "#d97706", text: "text-amber-500", word: "Good" };
  if (score >= 40) return { stroke1: "#f97316", stroke2: "#ea580c", text: "text-orange-500", word: "Fair" };
  return { stroke1: "#ef4444", stroke2: "#dc2626", text: "text-rose-500", word: "Poor" };
}

/** Circular progress ring with numeric score + qualitative band. */
export function ScoreGauge({ score, size = 150, strokeWidth = 12, className, isScanning }: ScoreGaugeProps) {
  const gradId = useId();
  const clamped = score !== null && score !== undefined ? Math.max(0, Math.min(100, score)) : 0;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dash = score !== null && score !== undefined ? (clamped / 100) * circumference : isScanning ? 0.25 * circumference : 0;
  const band = bandColor(score, isScanning);

  return (
    <div className={cn("relative flex flex-col items-center justify-center", className)}>
      <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className={cn("-rotate-90 drop-shadow-sm", isScanning && "animate-spin-slow")} aria-hidden>
          <defs>
            <linearGradient id={gradId} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor={band.stroke1} />
              <stop offset="100%" stopColor={band.stroke2} />
            </linearGradient>
          </defs>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth={strokeWidth}
            className="text-slate-200/80 dark:text-white/10"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={`url(#${gradId})`}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={`${dash} ${circumference}`}
            style={{ transition: "stroke-dasharray 800ms cubic-bezier(0.16,1,0.3,1)" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          {score !== null && score !== undefined ? (
            <span className="text-4xl font-black leading-none tracking-tight text-obsidian-900 dark:text-white">
              {Math.round(clamped)}
            </span>
          ) : isScanning ? (
            <Loader2 className="h-8 w-8 animate-spin text-blue-600 dark:text-blue-400" />
          ) : (
            <span className="text-3xl font-bold leading-none text-obsidian-400">--</span>
          )}
          <span className="mt-1 text-[11px] font-bold text-obsidian-400">Overall Score</span>
        </div>
      </div>
      <div className={cn("mt-2.5 inline-flex items-center gap-1 text-xs font-bold", band.text)}>
        {score !== null && score !== undefined ? <span>★</span> : null} {band.word}
      </div>
    </div>
  );
}

