import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export interface DistributionDatum {
  label: string;
  count: number;
  fill: string;
}

export interface MetricsOverviewChartProps {
  title: string;
  description: string;
  data: DistributionDatum[];
  scopeLabel: string;
  isSynthetic?: boolean;
}

/**
 * Recharts bar distribution visualization for real aggregated counts from
 * GET /api/v1/dashboard/summary (IMP-028) or explicit design-system demos.
 */
export function MetricsOverviewChart({
  title,
  description,
  data,
  scopeLabel,
  isSynthetic = false,
}: MetricsOverviewChartProps) {
  const totalCount = data.reduce((acc, item) => acc + item.count, 0);

  return (
    <Card>
      <CardHeader className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <CardTitle>{title}</CardTitle>
          <CardDescription>{description}</CardDescription>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <Badge variant="secondary" className="font-mono text-[11px]">
            scope={scopeLabel}
          </Badge>
          {isSynthetic ? <Badge variant="mock">DATO SINTÉTICO</Badge> : null}
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        {data.length === 0 || totalCount === 0 ? (
          <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-hairline-strong bg-surface-subtle p-6 text-center text-xs text-ink-muted">
            Sin expedientes registrados para mostrar distribución en el alcance seleccionado.
          </div>
        ) : (
          <>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {data.map((entry) => {
                const pct = totalCount > 0 ? Math.round((entry.count / totalCount) * 100) : 0;
                return (
                  <div
                    key={entry.label}
                    className="flex items-center justify-between gap-2 rounded-lg border border-hairline-subtle bg-surface-subtle/80 px-3 py-2"
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <span
                        className="size-2.5 shrink-0 rounded-full"
                        style={{ backgroundColor: entry.fill }}
                        aria-hidden="true"
                      />
                      <span className="truncate text-xs font-medium text-ink-secondary">
                        {entry.label}
                      </span>
                    </div>
                    <div className="flex items-baseline gap-1.5 shrink-0 font-mono tabular-nums">
                      <span className="text-sm font-bold text-ink">{entry.count}</span>
                      <span className="text-[11px] text-ink-muted">({pct}%)</span>
                    </div>
                  </div>
                );
              })}
            </div>

            <div
              className="h-64 w-full"
              role="img"
              aria-label={`${title}: ${data.map((d) => `${d.label} ${d.count}`).join(", ")}`}
            >
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data} margin={{ top: 10, right: 16, left: -12, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis
                    dataKey="label"
                    tick={{ fill: "#394d63", fontSize: 12, fontWeight: 500 }}
                    axisLine={{ stroke: "#dde5ef" }}
                    tickLine={false}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fill: "#5a6f85", fontSize: 12 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <RechartsTooltip
                    cursor={{ fill: "#edf6fb", radius: 6 }}
                    contentStyle={{
                      backgroundColor: "#ffffff",
                      border: "1px solid #dde5ef",
                      borderRadius: "10px",
                      boxShadow: "0 8px 20px -6px rgba(15, 31, 51, 0.14)",
                      fontSize: "12px",
                      color: "#0f1f33",
                    }}
                  />
                  <Bar
                    dataKey="count"
                    name={isSynthetic ? "Expedientes (mock)" : "Expedientes"}
                    fill="#0e3f63"
                    isAnimationActive={false}
                    radius={[8, 8, 0, 0]}
                    maxBarSize={54}
                  >
                    {data.map((entry) => (
                      <Cell key={entry.label} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
