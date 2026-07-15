export function formatKw(value: number): string {
  return `${value.toFixed(1)} kW`;
}

export function formatEur(value: number): string {
  return `€${value.toFixed(2)}`;
}

export function formatPct(value: number): string {
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(1)}%`;
}

export function formatRelativeTime(iso: string | null): string {
  if (!iso) return "never";
  const seconds = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 5) return "just now";
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ago`;
}

export function deviceTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    solar: "Solar Inverter",
    battery: "Battery",
    ev_charger: "EV Charger",
    heat_pump: "Heat Pump",
    meter: "Smart Meter",
  };
  return labels[type] || type;
}

export function toolNameLabel(tool: string): string {
  return tool
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}
