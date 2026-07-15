"use client";

import { useState } from "react";
import { Incident } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";
import { formatRelativeTime, toolNameLabel } from "@/lib/format";

const SEVERITY_COLOR: Record<string, string> = {
  low: "var(--text-muted)",
  medium: "var(--status-warning)",
  high: "var(--status-serious)",
  critical: "var(--status-critical)",
};

export function IncidentCard({
  incident,
  onApprove,
  onReject,
  onInvestigate,
}: {
  incident: Incident;
  onApprove: () => void | Promise<void>;
  onReject: () => void | Promise<void>;
  onInvestigate: () => void | Promise<void>;
}) {
  const [busy, setBusy] = useState(false);

  const run = async (fn: () => void) => {
    setBusy(true);
    try {
      await fn();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rounded-lg border p-4" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <span
            className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide"
            style={{ color: "var(--text-secondary)" }}
          >
            <span
              aria-hidden
              className="inline-block h-1.5 w-1.5 rounded-full"
              style={{ backgroundColor: SEVERITY_COLOR[incident.severity] }}
            />
            {incident.severity}
          </span>
          <h3 className="text-base font-medium">{incident.title}</h3>
        </div>
        <StatusBadge status={incident.status} />
      </div>

      {incident.root_cause ? (
        <div className="mt-3 text-sm" style={{ color: "var(--text-secondary)" }}>
          <span className="font-medium" style={{ color: "var(--text-primary)" }}>
            AI diagnosis:{" "}
          </span>
          {incident.root_cause}
          {incident.ai_confidence !== null && (
            <span className="ml-1" style={{ color: "var(--text-muted)" }}>
              ({Math.round(incident.ai_confidence * 100)}% confidence)
            </span>
          )}
        </div>
      ) : (
        <div className="mt-3 text-sm" style={{ color: "var(--text-muted)" }}>
          AI diagnosis: pending or temporarily unavailable.
        </div>
      )}

      {incident.recommended_action && (
        <div className="mt-1 text-sm" style={{ color: "var(--text-secondary)" }}>
          <span className="font-medium" style={{ color: "var(--text-primary)" }}>
            Recommended action:{" "}
          </span>
          {toolNameLabel(incident.recommended_action)}
        </div>
      )}

      <div className="mt-3 flex items-center gap-3">
        {incident.status === "awaiting_approval" && (
          <>
            <button
              disabled={busy}
              onClick={() => run(onApprove)}
              className="rounded-md px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
              style={{ backgroundColor: "var(--status-good)" }}
            >
              Approve fix
            </button>
            <button
              disabled={busy}
              onClick={() => run(onReject)}
              className="rounded-md border px-3 py-1.5 text-sm font-medium disabled:opacity-50"
              style={{ borderColor: "var(--border)" }}
            >
              Reject
            </button>
          </>
        )}
        {incident.status === "open" && (
          <button
            disabled={busy}
            onClick={() => run(onInvestigate)}
            className="rounded-md px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
            style={{ backgroundColor: "var(--series-1)" }}
          >
            Investigate now
          </button>
        )}
        <span className="ml-auto text-xs" style={{ color: "var(--text-muted)" }}>
          Opened {formatRelativeTime(incident.created_at)}
        </span>
      </div>
    </div>
  );
}
