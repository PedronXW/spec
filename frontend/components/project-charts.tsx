"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { Demand } from "@/lib/types";
import { statusMeta } from "@/lib/status";

const THEME = {
  stroke: "var(--color-primary)",
  grid: "var(--color-edge-soft)",
  axis: "var(--color-foreground-dim)",
};

const TOOLTIP_STYLE = {
  contentStyle: {
    background: "var(--color-surface-2)",
    border: "1px solid var(--color-edge)",
    borderRadius: "8px",
    color: "var(--color-foreground)",
  },
};

export function StatusDistributionChart({ demands }: { demands: Demand[] }) {
  const counts = new Map<string, number>();
  for (const d of demands) {
    counts.set(d.status, (counts.get(d.status) ?? 0) + 1);
  }
  const data = [...counts.entries()]
    .map(([status, count]) => ({ status, count, label: statusMeta(status).label }))
    .sort((a, b) => b.count - a.count);

  if (data.length === 0) return <p className="text-sm text-foreground-muted">Sem demandas.</p>;

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} margin={{ top: 5, right: 10, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} />
        <XAxis dataKey="label" tickLine={false} axisLine={false} fontSize={11} stroke={THEME.axis} />
        <YAxis tickLine={false} axisLine={false} fontSize={11} stroke={THEME.axis} />
        <Tooltip {...TOOLTIP_STYLE} />
        <Bar dataKey="count" radius={4} fill={THEME.stroke} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function TimelineChart({ demands }: { demands: Demand[] }) {
  const byDay = new Map<string, number>();
  for (const d of demands) {
    if (!d.created_at) continue;
    const day = d.created_at.slice(0, 10);
    byDay.set(day, (byDay.get(day) ?? 0) + 1);
  }
  const data = [...byDay.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([day, count]) => ({ day, count }));

  if (data.length === 0) return <p className="text-sm text-foreground-muted">Sem demandas com data.</p>;

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data} margin={{ top: 5, right: 10, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} />
        <XAxis dataKey="day" tickLine={false} axisLine={false} fontSize={11} stroke={THEME.axis} />
        <YAxis tickLine={false} axisLine={false} fontSize={11} stroke={THEME.axis} />
        <Tooltip {...TOOLTIP_STYLE} />
        <Line dataKey="count" stroke={THEME.stroke} dot={{ r: 3, fill: THEME.stroke }} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ReviewVerdictChart({ demands }: { demands: Demand[] }) {
  const approved = demands.filter((d) => d.review_verdict === "approved").length;
  const changes = demands.filter((d) => d.review_verdict === "changes_required").length;
  const none = demands.length - approved - changes;
  const data = [
    { verdict: "aprovado", count: approved },
    { verdict: "mudanças", count: changes },
    { verdict: "sem revisão", count: none },
  ].filter((d) => d.count > 0);

  if (data.length === 0) return <p className="text-sm text-foreground-muted">Sem revisões.</p>;

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} margin={{ top: 5, right: 10, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} />
        <XAxis dataKey="verdict" tickLine={false} axisLine={false} fontSize={11} stroke={THEME.axis} />
        <YAxis tickLine={false} axisLine={false} fontSize={11} stroke={THEME.axis} />
        <Tooltip {...TOOLTIP_STYLE} />
        <Bar dataKey="count" radius={4} fill={THEME.stroke} />
      </BarChart>
    </ResponsiveContainer>
  );
}
