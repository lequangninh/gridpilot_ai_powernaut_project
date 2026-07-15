"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api, Device, OptimizationPlan, Site, TelemetryPoint } from "@/lib/api";
import { StatCard } from "@/components/StatCard";
import { StatusBadge } from "@/components/StatusBadge";
import { EnergyFlowDiagram } from "@/components/EnergyFlowDiagram";
import { OptimizationChart } from "@/components/OptimizationChart";
import { useLiveEvents } from "@/lib/useLiveEvents";
import { deviceTypeLabel, formatEur, formatPct, formatRelativeTime } from "@/lib/format";

const POWER_METRIC_BY_TYPE: Record<string, string> = {
  solar: "power_kw",
  battery: "power_kw",
  ev_charger: "power_kw",
  heat_pump: "power_kw",
  meter: "net_power_kw",
};

export default function SiteDetailPage() {
  const params = useParams<{ siteId: string }>();
  const [site, setSite] = useState<Site | null>(null);
  const [devices, setDevices] = useState<Device[]>([]);
  const [power, setPower] = useState<Record<string, { device: Device; kw: number }>>({});
  const [plan, setPlan] = useState<OptimizationPlan | null>(null);
  const [optimizing, setOptimizing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [siteData, deviceList] = await Promise.all([api.site(params.siteId), api.devices(params.siteId)]);
      setSite(siteData);
      setDevices(deviceList);

      const powerEntries = await Promise.all(
        deviceList.map(async (device) => {
          const metricName = POWER_METRIC_BY_TYPE[device.device_type];
          const points: TelemetryPoint[] = await api.deviceTelemetry(device.id, 20);
          const latest = points.find((p) => p.metric === metricName && p.quality === "good");
          return [device.device_type, latest ? { device, kw: latest.value } : undefined] as const;
        })
      );
      setPower(Object.fromEntries(powerEntries.filter(([, v]) => v)) as Record<string, { device: Device; kw: number }>);
      setError(null);
    } catch {
      setError("Could not load this site.");
    }
  }, [params.siteId]);

  useEffect(() => {
    load();
    const interval = setInterval(load, 6000);
    return () => clearInterval(interval);
  }, [load]);

  useLiveEvents({
    onDeviceUpdate: (event) => {
      setDevices((prev) => prev.map((d) => (d.external_id === event.device_id ? { ...d, status: event.status as Device["status"] } : d)));
      if (typeof event.power_kw === "number") {
        setPower((prev) => {
          const device = devices.find((d) => d.external_id === event.device_id);
          if (!device) return prev;
          return { ...prev, [device.device_type]: { device, kw: event.power_kw as number } };
        });
      }
    },
  });

  const runOptimization = async () => {
    setOptimizing(true);
    try {
      const result = await api.runOptimization(params.siteId);
      setPlan(result);
    } catch {
      setError("Optimization failed to run.");
    } finally {
      setOptimizing(false);
    }
  };

  const injectFailure = async (deviceId: string, mode: "auth_error" | "timeout") => {
    await api.simulateOffline(deviceId, mode);
    setTimeout(load, 500);
  };

  if (error) {
    return <div className="text-sm" style={{ color: "var(--status-critical)" }}>{error}</div>;
  }
  if (!site) {
    return <div className="text-sm" style={{ color: "var(--text-secondary)" }}>Loading site…</div>;
  }

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-xl font-semibold">{site.name}</h1>
        <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
          {site.location} · {site.timezone}
        </p>
      </div>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Energy Flow
        </h2>
        <div className="rounded-lg border" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}>
          <EnergyFlowDiagram power={power} />
        </div>
      </section>

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
            Battery & EV Optimization
          </h2>
          <button
            onClick={runOptimization}
            disabled={optimizing}
            className="rounded-md px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
            style={{ backgroundColor: "var(--series-1)" }}
          >
            {optimizing ? "Optimizing…" : "Run Optimization"}
          </button>
        </div>

        {plan ? (
          <div className="flex flex-col gap-4 rounded-lg border p-4" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <StatCard label="Baseline Cost" value={formatEur(plan.baseline_cost_eur)} />
              <StatCard label="Optimized Cost" value={formatEur(plan.optimized_cost_eur)} accent="var(--status-good)" />
              <StatCard label="Savings" value={formatEur(plan.projected_savings_eur)} accent="var(--status-good)" />
              <StatCard label="Grid Peak Reduction" value={formatPct(plan.grid_peak_reduction_pct)} accent="var(--series-1)" />
            </div>
            <OptimizationChart schedule={plan.schedule} />
          </div>
        ) : (
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Run the optimizer to see today&apos;s projected savings and schedule for this site&apos;s battery and EV charger.
          </p>
        )}
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Devices
        </h2>
        <div className="overflow-hidden rounded-lg border" style={{ borderColor: "var(--border)" }}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                <th className="px-4 py-2 font-medium">Device</th>
                <th className="px-4 py-2 font-medium">Provider</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Last Seen</th>
                <th className="px-4 py-2 font-medium">Demo Controls</th>
              </tr>
            </thead>
            <tbody>
              {devices.map((device) => (
                <tr key={device.id} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                  <td className="px-4 py-2">
                    <Link href={`/devices/${device.id}`} className="font-medium hover:underline">
                      {deviceTypeLabel(device.device_type)}
                    </Link>
                  </td>
                  <td className="px-4 py-2" style={{ color: "var(--text-secondary)" }}>
                    {device.provider}
                  </td>
                  <td className="px-4 py-2">
                    <StatusBadge status={device.status} />
                  </td>
                  <td className="px-4 py-2" style={{ color: "var(--text-secondary)" }}>
                    {formatRelativeTime(device.last_seen_at)}
                  </td>
                  <td className="px-4 py-2">
                    {device.status === "offline" ? (
                      <button
                        onClick={() => api.simulateOnline(device.id).then(() => setTimeout(load, 500))}
                        className="text-xs font-medium hover:underline"
                        style={{ color: "var(--status-good)" }}
                      >
                        Restore
                      </button>
                    ) : (
                      <button
                        onClick={() => injectFailure(device.id, "auth_error")}
                        className="text-xs font-medium hover:underline"
                        style={{ color: "var(--status-critical)" }}
                      >
                        Simulate Offline
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
