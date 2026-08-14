import { useRingtone } from "../hooks/useRingtone";
import { useVibration } from "../hooks/useVibration";
import type { Trip } from "../types";

interface Props {
  trip: Trip;
  onAccept: () => void;
  onReject: () => void;
  busy: boolean;
}

export default function RideOfferModal({ trip, onAccept, onReject, busy }: Props) {
  useRingtone(true);
  useVibration(true);

  return (
    <div className="offer-overlay">
      <div className="offer-card">
        <div className="offer-pulse-ring" />
        <div className="offer-header">
          <span className="offer-badge">New Ride Request</span>
        </div>

        <div className="offer-fare">
          <span className="offer-fare-amount">₹{trip.estimated_fare.toFixed(0)}</span>
          <span className="offer-fare-label">estimated fare</span>
        </div>

        <div className="offer-route">
          <div className="offer-route-point">
            <span className="offer-dot pickup" />
            <div>
              <div className="offer-route-label">Pickup</div>
              <div className="offer-route-coords">
                {trip.pickup_lat.toFixed(4)}, {trip.pickup_lng.toFixed(4)}
              </div>
            </div>
          </div>
          <div className="offer-route-connector" />
          <div className="offer-route-point">
            <span className="offer-dot drop" />
            <div>
              <div className="offer-route-label">Drop</div>
              <div className="offer-route-coords">
                {trip.drop_lat.toFixed(4)}, {trip.drop_lng.toFixed(4)}
              </div>
            </div>
          </div>
        </div>

        <div className="offer-meta">
          <span>📍 {trip.estimated_distance_km.toFixed(1)} km</span>
        </div>

        <div className="offer-actions">
          <button className="offer-reject" onClick={onReject} disabled={busy}>
            Decline
          </button>
          <button className="offer-accept" onClick={onAccept} disabled={busy}>
            Accept Ride
          </button>
        </div>
      </div>
    </div>
  );
}
