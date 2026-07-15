"use client";

import { Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ScheduleStep } from "@/lib/api";

const tooltipStyle = {
  backgroundColor: "var(--surface-1)",
  border: "1px solid var(--border)",
  borderRadius: 6,
  fontSize: 12,
  color: "var(--text-primary)",
};

export function OptimizationChart({ schedule }: { schedule: ScheduleStep[] }) {
  const data = schedule.map((s) => ({
    hour: `${String(s.hour).padStart(2, "0")}:00`,
    grid_power_kw: s.grid_power_kw,
    price_eur_per_kwh: s.price_eur_per_kwh,
  }));

  return (
    <div className="flex flex-col gap-6">
      <div>
        <div className="mb-1 text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
          Grid power drawn (kW)
        </div>
        <ResponsiveContainer width="100%" height={140}>
          <AreaChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="var(--gridline)" vertical={false} />
            <XAxis
              dataKey="hour"
              tick={{ fontSize: 10, fill: "var(--text-muted)" }}
              axisLine={{ stroke: "var(--gridline)" }}
              tickLine={false}
              interval={2}
            />
            <YAxis
              tick={{ fontSize: 10, fill: "var(--text-muted)" }}
              axisLine={false}
              tickLine={false}
              width={30}
            />
            <Tooltip
              contentStyle={tooltipStyle}
              formatter={(value: number) => [`${value.toFixed(2)} kW`, "Grid power"]}
              labelStyle={{ color: "var(--text-secondary)" }}
            />
            <Area
              type="monotone"
              dataKey="grid_power_kw"
              stroke="var(--series-1)"
              strokeWidth={2}
              fill="var(--series-1)"
              fillOpacity={0.15}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div>
        <div className="mb-1 text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
          Electricity price (€/kWh)
        </div>
        <ResponsiveContainer width="100%" height={100}>
          <LineChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="var(--gridline)" vertical={false} />
            <XAxis
              dataKey="hour"
              tick={{ fontSize: 10, fill: "var(--text-muted)" }}
              axisLine={{ stroke: "var(--gridline)" }}
              tickLine={false}
              interval={2}
            />
            <YAxis
              tick={{ fontSize: 10, fill: "var(--text-muted)" }}
              axisLine={false}
              tickLine={false}
              width={30}
            />
            <Tooltip
              contentStyle={tooltipStyle}
              formatter={(value: number) => [`€${value.toFixed(3)}`, "Price"]}
              labelStyle={{ color: "var(--text-secondary)" }}
            />
            <Line type="monotone" dataKey="price_eur_per_kwh" stroke="var(--series-3)" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
