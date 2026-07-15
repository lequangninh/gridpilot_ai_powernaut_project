"use client";

import { useCallback, useEffect, useState } from "react";
import { api, Incident } from "@/lib/api";
import { IncidentCard } from "@/components/IncidentCard";
import { StatCard } from "@/components/StatCard";
import { useLiveEvents } from "@/lib/useLiveEvents";

const OPEN_STATUSES = ["open", "investigating", "awaiting_approval"];

export default function IncidentsPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.incidents();
      setIncidents(data);
      setError(null);
    } catch {
      setError("Could not load incidents.");
    }
  }, []);

  useEffect(() => {
    load();
    const interval = setInterval(load, 5000);
    return () => clearInterval(interval);
  }, [load]);

  useLiveEvents({ onIncidentUpdate: () => load() });

  const open = incidents.filter((i) => OPEN_STATUSES.includes(i.status));
  const closed = incidents.filter((i) => !OPEN_STATUSES.includes(i.status));

  if (error) {
    return <div className="text-sm" style={{ color: "var(--status-critical)" }}>{error}</div>;
  }

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-xl font-semibold">AI Operations Center</h1>
        <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
          The AI agent investigates incidents automatically. Level-1 actions execute on their own; Level-2 actions
          wait for your approval here.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatCard label="Open Incidents" value={String(open.length)} accent="var(--status-critical)" />
        <StatCard
          label="Awaiting Approval"
          value={String(incidents.filter((i) => i.status === "awaiting_approval").length)}
          accent="var(--status-warning)"
        />
        <StatCard label="Resolved" value={String(incidents.filter((i) => i.status === "resolved").length)} accent="var(--status-good)" />
        <StatCard label="Escalated" value={String(incidents.filter((i) => i.status === "escalated").length)} accent="var(--status-serious)" />
      </div>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
          Open ({open.length})
        </h2>
        <div className="flex flex-col gap-3">
          {open.map((incident) => (
            <IncidentCard
              key={incident.id}
              incident={incident}
              onApprove={async () => {
                await api.approveAction(incident.id, true);
                load();
              }}
              onReject={async () => {
                await api.approveAction(incident.id, false);
                load();
              }}
              onInvestigate={async () => {
                await api.investigateIncident(incident.id);
                load();
              }}
            />
          ))}
          {open.length === 0 && (
            <p className="text-sm" style={{ color: "var(--text-muted)" }}>
              No open incidents. The fleet is healthy.
            </p>
          )}
        </div>
      </section>

      {closed.length > 0 && (
        <section>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
            History
          </h2>
          <div className="flex flex-col gap-3">
            {closed.map((incident) => (
              <IncidentCard
                key={incident.id}
                incident={incident}
                onApprove={() => Promise.resolve()}
                onReject={() => Promise.resolve()}
                onInvestigate={() => Promise.resolve()}
              />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
