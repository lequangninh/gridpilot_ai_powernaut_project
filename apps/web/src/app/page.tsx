"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api, FleetSummary, Site, Device } from "@/lib/api";
import { StatCard } from "@/components/StatCard";
import { useLiveEvents } from "@/lib/useLiveEvents";
import { formatKw } from "@/lib/format";

interface SiteWithDevices extends Site {
  devices: Device[];
}

export default function FleetOverviewPage() {
  const [summary, setSummary] = useState<FleetSummary | null>(null);
  const [sites, setSites] = useState<SiteWithDevices[]>([]);
  const [error, setError] = useState<string | null>(null);
  const refreshTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = useCallback(async () => {
    try {
      const [fleetSummary, siteList] = await Promise.all([api.fleetSummary(), api.sites()]);
      const withDevices = await Promise.all(
        siteList.map(async (site) => ({ ...site, devices: await api.devices(site.id) }))
      );
      setSummary(fleetSummary);
      setSites(withDevices);
      setError(null);
    } catch {
      setError("Could not reach the GridPilot API. Is the backend running?");
    }
  }, []);

  useEffect(() => {
    load();
    const interval = setInterval(load, 6000);
    return () => clearInterval(interval);
  }, [load]);

  // Debounced refresh on live device events, so the overview reacts quickly
  // to offline/online transitions without hammering the API on every tick.
  useLiveEvents({
    onDeviceUpdate: () => {
      if (refreshTimer.current) clearTimeout(refreshTimer.current);
      refreshTimer.current = setTimeout(load, 1000);
    },
  });

  if (error) {
    return (
      <div className="rounded-lg border p-6 text-sm" style={{ borderColor: "var(--border)", color: "var(--status-critical)" }}>
        {error}
      </div>
    );
  }

  if (!summary) {
    return <div className="text-sm" style={{ color: "var(--text-secondary)" }}>Loading fleet…</div>;
  }

  return (
    <div className="flex flex-col gap-8">
      <section>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <StatCard label="Total Devices" value={String(summary.total_devices)} />
          <StatCard label="Healthy" value={String(summary.healthy)} accent="var(--status-good)" />
          <StatCard label="Warning" value={String(summary.warning)} accent="var(--status-warning)" />
          <StatCard label="Down" value={String(summary.down)} accent="var(--status-critical)" />
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Live Power
        </h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <StatCard label="Solar Generation" value={formatKw(summary.solar_generation_kw)} accent="var(--series-3)" />
          <StatCard label="Battery Discharge" value={formatKw(summary.battery_discharge_kw)} accent="var(--series-1)" />
          <StatCard label="Grid Consumption" value={formatKw(summary.grid_consumption_kw)} />
          <StatCard label="Flexible Capacity" value={formatKw(summary.flexible_capacity_kw)} accent="var(--series-4)" />
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Sites ({sites.length})
        </h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {sites.map((site) => {
            const down = site.devices.filter((d) => d.status === "offline").length;
            const warning = site.devices.filter(
              (d) => d.status === "degraded" || d.status === "data_quality_warning"
            ).length;
            return (
              <Link
                key={site.id}
                href={`/sites/${site.id}`}
                className="rounded-lg border p-4 transition hover:shadow-sm"
                style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium">{site.name}</span>
                  <span className="text-xs" style={{ color: "var(--text-muted)" }}>
                    {site.devices.length} devices
                  </span>
                </div>
                <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
                  {site.location}
                </div>
                <div className="mt-3 flex gap-3 text-xs">
                  <span style={{ color: "var(--status-good)" }}>
                    {site.devices.length - down - warning} healthy
                  </span>
                  {warning > 0 && <span style={{ color: "var(--status-warning)" }}>{warning} warning</span>}
                  {down > 0 && <span style={{ color: "var(--status-critical)" }}>{down} down</span>}
                </div>
              </Link>
            );
          })}
        </div>
      </section>
    </div>
  );
}
