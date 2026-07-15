export function StatCard({
  label,
  value,
  sub,
  accent,
}: {
  label: string;
  value: string;
  sub?: string;
  accent?: string;
}) {
  // Values always use a text token, never a series/status color directly —
  // several status hues (warning, serious) fall below 3:1 contrast on the
  // light surface. The accent shows as a small indicator dot instead, so
  // identity is never carried by low-contrast text alone.
  return (
    <div
      className="rounded-lg border p-4"
      style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}
    >
      <div className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
        {accent && (
          <span aria-hidden className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: accent }} />
        )}
        {label}
      </div>
      <div className="mt-1 text-2xl font-semibold tabular-nums" style={{ color: "var(--text-primary)" }}>
        {value}
      </div>
      {sub && (
        <div className="mt-0.5 text-xs" style={{ color: "var(--text-secondary)" }}>
          {sub}
        </div>
      )}
    </div>
  );
}
