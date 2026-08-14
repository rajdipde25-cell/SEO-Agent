import { memo } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { CategoryScore } from "../api/types";
import { GlassPanel } from "./ui/GlassPanel";

export const ScoreChart = memo(function ScoreChart({ scores }: { scores: CategoryScore[] }) {
  const data = scores.map((score) => ({
    category: score.category,
    score: score.max_score ? Math.round((score.score / score.max_score) * 100) : Math.round(score.score)
  }));

  return (
    <GlassPanel className="h-80 p-5">
      <div className="mb-4">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-frost-500">Backend scores</p>
        <h2 className="mt-2 text-lg font-semibold text-frost-900">Category distribution</h2>
      </div>
      <ResponsiveContainer width="100%" height="78%">
        <AreaChart data={data} margin={{ left: -20, right: 10, top: 10, bottom: 0 }}>
          <defs>
            <linearGradient id="scoreFill" x1="0" x2="0" y1="0" y2="1">
              <stop offset="5%" stopColor="#3aaeba" stopOpacity={0.32} />
              <stop offset="95%" stopColor="#3aaeba" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="rgba(95,123,138,0.16)" vertical={false} />
          <XAxis dataKey="category" tick={{ fill: "#5f7b8a", fontSize: 11 }} tickLine={false} axisLine={false} />
          <YAxis tick={{ fill: "#5f7b8a", fontSize: 11 }} tickLine={false} axisLine={false} domain={[0, 100]} />
          <Tooltip contentStyle={{ borderRadius: 18, border: "1px solid rgba(105,137,153,0.22)", background: "rgba(255,255,255,0.88)", backdropFilter: "blur(18px)" }} />
          <Area type="monotone" dataKey="score" stroke="#3aaeba" strokeWidth={2} fill="url(#scoreFill)" />
        </AreaChart>
      </ResponsiveContainer>
    </GlassPanel>
  );
});
