"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api, Command, Device, Incident, TelemetryPoint } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";
import { deviceTypeLabel, formatRelativeTime, toolNameLabel } from "@/lib/format";
import { useLiveEvents } from "@/lib/useLiveEvents";

export default function DeviceDetailPage() {
  const params = useParams<{ deviceId: string }>();
  const [device, setDevice] = useState<Device | null>(null);
  const [telemetry, setTelemetry] = useState<TelemetryPoint[]>([]);
  const [commands, setCommands] = useState<Command[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [deviceData, telemetryData, commandData, allIncidents] = await Promise.all([
        api.device(params.deviceId),
        api.deviceTelemetry(params.deviceId, 30),
        api.deviceCommands(params.deviceId, 10),
        api.incidents(),
      ]);
      setDevice(deviceData);
      setTelemetry(telemetryData);
      setCommands(commandData);
      setIncidents(allIncidents.filter((i) => i.device_id === params.deviceId));
      setError(null);
    } catch {
      setError("Could not load this device.");
    }
  }, [params.deviceId]);

  useEffect(() => {
    load();
    const interval = setInterval(load, 6000);
    return () => clearInterval(interval);
  }, [load]);

  useLiveEvents({
    onDeviceUpdate: (event) => {
      if (device && event.device_id === device.external_id) load();
    },
  });

  if (error) {
    return <div className="text-sm" style={{ color: "var(--status-critical)" }}>{error}</div>;
  }
  if (!device) {
    return <div className="text-sm" style={{ color: "var(--text-secondary)" }}>Loading device…</div>;
  }

  return (
    <div className="flex flex-col gap-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">{deviceTypeLabel(device.device_type)}</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            {device.provider} · {device.external_id}
          </p>
        </div>
        <StatusBadge status={device.status} />
      </div>

      <section className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <InfoTile label="Last Telemetry" value={formatRelativeTime(device.last_seen_at)} />
        <InfoTile label="API Health" value={device.status === "offline" ? "Unreachable" : "Reachable"} />
        <InfoTile label="Site" value={<Link href={`/sites/${device.site_id}`} className="hover:underline">View site →</Link>} />
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Recent Telemetry
        </h2>
        <div className="overflow-hidden rounded-lg border" style={{ borderColor: "var(--border)" }}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                <th className="px-4 py-2 font-medium">Metric</th>
                <th className="px-4 py-2 font-medium">Value</th>
                <th className="px-4 py-2 font-medium">Quality</th>
                <th className="px-4 py-2 font-medium">Time</th>
              </tr>
            </thead>
            <tbody>
              {telemetry.slice(0, 15).map((point, i) => (
                <tr key={i} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                  <td className="px-4 py-2">{point.metric}</td>
                  <td className="px-4 py-2 tabular-nums">{point.value}</td>
                  <td className="px-4 py-2">
                    <span
                      style={{
                        color:
                          point.quality === "good"
                            ? "var(--status-good)"
                            : point.quality === "rejected"
                              ? "var(--status-critical)"
                              : "var(--status-warning)",
                      }}
                    >
                      {point.quality}
                    </span>
                  </td>
                  <td className="px-4 py-2" style={{ color: "var(--text-secondary)" }}>
                    {formatRelativeTime(point.timestamp)}
                  </td>
                </tr>
              ))}
              {telemetry.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center" style={{ color: "var(--text-muted)" }}>
                    No telemetry yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Recent Commands
        </h2>
        <div className="overflow-hidden rounded-lg border" style={{ borderColor: "var(--border)" }}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                <th className="px-4 py-2 font-medium">Command</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Result</th>
                <th className="px-4 py-2 font-medium">Requested</th>
              </tr>
            </thead>
            <tbody>
              {commands.map((cmd) => (
                <tr key={cmd.id} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                  <td className="px-4 py-2">{toolNameLabel(cmd.command_type)}</td>
                  <td className="px-4 py-2">{cmd.status}</td>
                  <td className="px-4 py-2" style={{ color: "var(--text-secondary)" }}>
                    {cmd.result ?? "—"}
                  </td>
                  <td className="px-4 py-2" style={{ color: "var(--text-secondary)" }}>
                    {formatRelativeTime(cmd.requested_at)}
                  </td>
                </tr>
              ))}
              {commands.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center" style={{ color: "var(--text-muted)" }}>
                    No commands sent yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Incidents
        </h2>
        <div className="flex flex-col gap-2">
          {incidents.map((incident) => (
            <Link
              key={incident.id}
              href="/incidents"
              className="rounded-lg border p-3 text-sm hover:shadow-sm"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}
            >
              <div className="flex items-center justify-between">
                <span className="font-medium">{incident.title}</span>
                <StatusBadge status={incident.status} />
              </div>
              {incident.root_cause && (
                <p className="mt-1" style={{ color: "var(--text-secondary)" }}>
                  {incident.root_cause}
                </p>
              )}
            </Link>
          ))}
          {incidents.length === 0 && (
            <p className="text-sm" style={{ color: "var(--text-muted)" }}>
              No incidents for this device.
            </p>
          )}
        </div>
      </section>
    </div>
  );
}

function InfoTile({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="rounded-lg border p-3" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}>
      <div className="text-xs" style={{ color: "var(--text-muted)" }}>
        {label}
      </div>
      <div className="mt-0.5 text-sm font-medium">{value}</div>
    </div>
  );
}
