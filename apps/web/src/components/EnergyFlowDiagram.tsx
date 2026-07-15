import { Device } from "@/lib/api";
import { deviceTypeLabel } from "@/lib/format";

interface FlowNode {
  device?: Device;
  label: string;
  kw: number | null;
}

function Node({ node }: { node: FlowNode }) {
  const isDown = node.device?.status === "offline";
  return (
    <div
      className="flex min-w-[110px] flex-col items-center gap-1 rounded-lg border px-4 py-3 text-center"
      style={{
        borderColor: isDown ? "var(--status-critical)" : "var(--border)",
        backgroundColor: "var(--surface-1)",
        opacity: isDown ? 0.55 : 1,
      }}
    >
      <span className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
        {node.label}
      </span>
      <span className="text-lg font-semibold tabular-nums">
        {node.kw === null ? "—" : `${node.kw.toFixed(1)} kW`}
      </span>
    </div>
  );
}

export function EnergyFlowDiagram({
  power,
}: {
  power: Record<string, { device: Device; kw: number } | undefined>;
}) {
  const solar = power.solar;
  const battery = power.battery;
  const ev = power.ev_charger;
  const heatPump = power.heat_pump;
  const meter = power.meter;

  return (
    <div className="flex flex-col items-center gap-4 py-4">
      <Node node={{ device: solar?.device, label: deviceTypeLabel("solar"), kw: solar?.kw ?? null }} />
      <span aria-hidden style={{ color: "var(--text-muted)" }}>
        ↓
      </span>

      <div className="flex items-center gap-6">
        <Node
          node={{
            label: "Home + Grid",
            kw: meter ? Math.abs(meter.kw) : null,
          }}
        />
        <span aria-hidden style={{ color: "var(--text-muted)" }}>
          ↔
        </span>
        <Node node={{ device: battery?.device, label: deviceTypeLabel("battery"), kw: battery?.kw ?? null }} />
      </div>

      <div className="flex gap-6">
        <Node node={{ device: ev?.device, label: deviceTypeLabel("ev_charger"), kw: ev?.kw ?? null }} />
        <Node node={{ device: heatPump?.device, label: deviceTypeLabel("heat_pump"), kw: heatPump?.kw ?? null }} />
      </div>
    </div>
  );
}
