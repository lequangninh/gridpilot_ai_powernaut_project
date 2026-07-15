"use client";

import { useEffect, useRef } from "react";
import { API_URL } from "./api";

export interface DeviceUpdateEvent {
  device_id: string;
  site_id?: string;
  device_type?: string;
  status: string;
  power_kw?: number;
  metrics?: Record<string, number>;
  timestamp?: string;
}

export interface IncidentUpdateEvent {
  incident_id: string;
  device_id?: string;
  severity?: string;
  status: string;
}

interface Handlers {
  onDeviceUpdate?: (event: DeviceUpdateEvent) => void;
  onIncidentUpdate?: (event: IncidentUpdateEvent) => void;
}

/**
 * Subscribes to GridPilot's SSE stream (see docs/adr/002-sse-over-websocket.md)
 * for live device + incident updates. Falls back silently — the rest of the
 * dashboard still works from polled REST calls if the stream drops.
 */
export function useLiveEvents(handlers: Handlers) {
  const handlersRef = useRef(handlers);
  handlersRef.current = handlers;

  useEffect(() => {
    const source = new EventSource(`${API_URL}/api/v1/devices/stream`);

    source.addEventListener("device_update", (event) => {
      try {
        const data = JSON.parse((event as MessageEvent).data) as DeviceUpdateEvent;
        handlersRef.current.onDeviceUpdate?.(data);
      } catch {
        // ignore malformed events
      }
    });

    source.addEventListener("incident_update", (event) => {
      try {
        const data = JSON.parse((event as MessageEvent).data) as IncidentUpdateEvent;
        handlersRef.current.onIncidentUpdate?.(data);
      } catch {
        // ignore malformed events
      }
    });

    source.onerror = () => {
      // EventSource retries automatically; nothing to do here.
    };

    return () => source.close();
  }, []);
}
