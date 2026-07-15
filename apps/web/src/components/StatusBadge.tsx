const STATUS_CONFIG: Record<string, { label: string; color: string; icon: string }> = {
  healthy: { label: "Healthy", color: "var(--status-good)", icon: "●" },
  degraded: { label: "Degraded", color: "var(--status-warning)", icon: "▲" },
  data_quality_warning: { label: "Data Quality Warning", color: "var(--status-warning)", icon: "▲" },
  offline: { label: "Offline", color: "var(--status-critical)", icon: "■" },
  open: { label: "Open", color: "var(--status-critical)", icon: "■" },
  investigating: { label: "Investigating", color: "var(--status-warning)", icon: "▲" },
  awaiting_approval: { label: "Awaiting Approval", color: "var(--status-warning)", icon: "▲" },
  resolved: { label: "Resolved", color: "var(--status-good)", icon: "●" },
  escalated: { label: "Escalated", color: "var(--status-serious)", icon: "▲" },
};

export function StatusBadge({ status }: { status: string }) {
  const config = STATUS_CONFIG[status] || { label: status, color: "var(--text-muted)", icon: "●" };
  // The icon carries the status color; the label stays in a text token so it
  // stays legible even for hues (warning, serious) that fall below 3:1 on
  // the light surface — see components/StatCard.tsx for the same rule.
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium"
      style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
    >
      <span aria-hidden style={{ fontSize: "0.6rem", color: config.color }}>
        {config.icon}
      </span>
      {config.label}
    </span>
  );
}
