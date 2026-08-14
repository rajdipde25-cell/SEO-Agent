import type { HTMLAttributes } from "react";
import { cn } from "./cn";

interface GlassPanelProps extends HTMLAttributes<HTMLDivElement> {
  strong?: boolean;
}

export function GlassPanel({ className, strong = false, ...props }: GlassPanelProps) {
  return <div className={cn(strong ? "glass-panel-strong" : "glass-panel", "rounded-card", className)} {...props} />;
}

export const Card = GlassPanel;
