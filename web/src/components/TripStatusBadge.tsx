import type { TripStatus } from "../types";

const STATUS_CONFIG: Record<TripStatus, { label: string; icon: string; className: string }> = {
  requested: { label: "Finding a driver…", icon: "🔍", className: "status-pending" },
  offered: { label: "Waiting for driver", icon: "📨", className: "status-pending" },
  accepted: { label: "Driver on the way", icon: "🚗", className: "status-active" },
  in_progress: { label: "Trip in progress", icon: "🛣️", className: "status-active" },
  completed: { label: "Trip completed", icon: "✅", className: "status-done" },
  no_driver_found: { label: "No driver found", icon: "⚠️", className: "status-failed" },
  cancelled: { label: "Cancelled", icon: "🚫", className: "status-failed" },
};

export default function TripStatusBadge({ status }: { status: TripStatus }) {
  const config = STATUS_CONFIG[status];
  return (
    <span className={`status-badge ${config.className}`}>
      <span className="status-icon">{config.icon}</span>
      {config.label}
    </span>
  );
}
