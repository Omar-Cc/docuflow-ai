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
        <div>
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
      <CardContent>
        {data.length === 0 || totalCount === 0 ? (
          <div className="flex h-52 items-center justify-center rounded-md border border-dashed border-hairline bg-surface-subtle p-6 text-center text-xs text-ink-muted">
            Sin expedientes registrados para mostrar distribución en el alcance seleccionado.
          </div>
        ) : (
          <div
            className="h-64 w-full"
            role="img"
            aria-label={`${title}: ${data.map((d) => `${d.label} ${d.count}`).join(", ")}`}
          >
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fill: "#3d5066", fontSize: 12 }}
                  axisLine={{ stroke: "#dce2ea" }}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fill: "#5a6d82", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                />
                <RechartsTooltip
                  cursor={{ fill: "#edf6fa" }}
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    border: "1px solid #dce2ea",
                    borderRadius: "8px",
                    fontSize: "12px",
                    color: "#102033",
                  }}
                />
                <Bar
                  dataKey="count"
                  name={isSynthetic ? "Expedientes (mock)" : "Expedientes"}
                  fill="#0f3d5e"
                  isAnimationActive={false}
                  radius={[4, 4, 0, 0]}
                  maxBarSize={44}
                >
                  {data.map((entry) => (
                    <Cell key={entry.label} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
