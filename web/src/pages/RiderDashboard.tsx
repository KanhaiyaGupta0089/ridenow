import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { useNotificationSocket } from "../contexts/useNotificationSocket";
import { createRiderProfile, getRiderProfile } from "../api/rider";
import { requestTrip, getTrip, getTripDriverLocation, type LatLng } from "../api/trip";
import { ApiRequestError } from "../api/client";
import type { Trip } from "../types";
import TripStatusBadge from "../components/TripStatusBadge";
import TripMap from "../components/TripMap";
import LocationPickerMap from "../components/LocationPickerMap";

const INITIAL_PICKUP: LatLng = { lat: 12.9716, lng: 77.5946 };
const INITIAL_DROP: LatLng = { lat: 12.98, lng: 77.6 };

export default function RiderDashboard() {
  const { user, token, logout } = useAuth();
  const { showToast } = useToast();
  const [pickup, setPickup] = useState<LatLng>(INITIAL_PICKUP);
  const [drop, setDrop] = useState<LatLng>(INITIAL_DROP);
  const [trip, setTrip] = useState<Trip | null>(null);
  const [driverLocation, setDriverLocation] = useState<LatLng | null>(null);
  const [requesting, setRequesting] = useState(false);
  const pollRef = useRef<number | null>(null);
  const driverPollRef = useRef<number | null>(null);
  const liveNotifications = useNotificationSocket(token);
  const lastNotificationCount = useRef(0);

  useEffect(() => {
    if (!user) return;
    getRiderProfile(user.user_id).catch(async (err) => {
      if (err instanceof ApiRequestError && err.errorCode === "rider_not_found") {
        await createRiderProfile();
      }
    });
  }, [user]);

  useEffect(() => {
    if (liveNotifications.length === 0 || liveNotifications.length === lastNotificationCount.current) return;
    lastNotificationCount.current = liveNotifications.length;
    const latest = liveNotifications[0];
    if (latest.type === "trip.completed") showToast("🏁 Trip completed", "success");
    if (latest.type === "payment.completed") showToast("💳 Payment successful", "success");
    if (latest.type === "payment.failed") showToast("❌ Payment failed", "error");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [liveNotifications]);

  useEffect(() => {
    return () => {
      if (pollRef.current) window.clearInterval(pollRef.current);
      if (driverPollRef.current) window.clearInterval(driverPollRef.current);
    };
  }, []);

  function pollTrip(tripId: string) {
    if (pollRef.current) window.clearInterval(pollRef.current);
    pollRef.current = window.setInterval(async () => {
      try {
        const updated = await getTrip(tripId);
        setTrip(updated);
        if (updated.status === "completed" || updated.status === "no_driver_found") {
          if (pollRef.current) window.clearInterval(pollRef.current);
        }
      } catch (err) {
        console.error("Failed to poll trip:", err);
      }
    }, 3000);
  }

  // Live driver position, polled only while the trip is actually underway
  // (accepted = driver en route to pickup, in_progress = driver en route to drop).
  useEffect(() => {
    if (driverPollRef.current) window.clearInterval(driverPollRef.current);
    if (!trip || (trip.status !== "accepted" && trip.status !== "in_progress")) {
      setDriverLocation(null);
      return;
    }

    async function poll() {
      try {
        const location = await getTripDriverLocation(trip!.id);
        setDriverLocation(location);
      } catch (err) {
        if (!(err instanceof ApiRequestError)) console.error("Failed to fetch driver location:", err);
      }
    }

    poll();
    driverPollRef.current = window.setInterval(poll, 3000);
    return () => {
      if (driverPollRef.current) window.clearInterval(driverPollRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [trip?.status, trip?.id]);

  async function handleRequestTrip() {
    setRequesting(true);
    try {
      const newTrip = await requestTrip({
        pickup_lat: pickup.lat,
        pickup_lng: pickup.lng,
        drop_lat: drop.lat,
        drop_lng: drop.lng,
      });
      setTrip(newTrip);
      pollTrip(newTrip.id);
    } catch (err) {
      showToast(err instanceof ApiRequestError ? err.message : "Could not request a trip", "error");
    } finally {
      setRequesting(false);
    }
  }

  return (
    <div className="dashboard rider-theme">
      <header className="dashboard-header">
        <div className="brand">
          <span className="brand-mark">R</span>
          <span className="brand-name">RideNow</span>
        </div>
        <div className="header-actions">
          <Link to="/history" className="icon-link" title="History">
            🕘
          </Link>
          <button className="secondary" onClick={logout}>
            Log out
          </button>
        </div>
      </header>

      <main className="dashboard-main">
        {!trip ? (
          <div className="card request-card">
            <h2>Where are you headed?</h2>

            <LocationPickerMap pickup={pickup} drop={drop} onPickupChange={setPickup} onDropChange={setDrop} />

            <button className="request-button" onClick={handleRequestTrip} disabled={requesting}>
              {requesting ? "Requesting…" : "Request Ride"}
            </button>
          </div>
        ) : trip.status === "completed" || trip.status === "no_driver_found" ? (
          <div className="card trip-card">
            <div className="trip-card-header">
              <h2>Trip Summary</h2>
              <TripStatusBadge status={trip.status} />
            </div>

            <TripMap pickup={{ lat: trip.pickup_lat, lng: trip.pickup_lng }} drop={{ lat: trip.drop_lat, lng: trip.drop_lng }} height={180} />

            {trip.status === "completed" && (
              <>
                <div className="trip-fare-row">
                  <span>Fare</span>
                  <strong>₹{trip.estimated_fare.toFixed(0)}</strong>
                </div>
                <div
                  className={`payment-banner ${
                    trip.payment_status === "paid" ? "payment-success" : "payment-failed"
                  }`}
                >
                  {trip.payment_status === "paid"
                    ? "💳 Payment successful"
                    : "❌ Payment failed — please retry"}
                </div>
              </>
            )}

            <button onClick={() => setTrip(null)}>Book another ride</button>
          </div>
        ) : (
          <div className="card trip-card">
            <div className="trip-card-header">
              <h2>Your Trip</h2>
              <TripStatusBadge status={trip.status} />
            </div>

            <TripMap
              pickup={{ lat: trip.pickup_lat, lng: trip.pickup_lng }}
              drop={{ lat: trip.drop_lat, lng: trip.drop_lng }}
              driverLocation={driverLocation}
            />

            <div className="trip-fare-row">
              <span>Estimated fare</span>
              <strong>₹{trip.estimated_fare.toFixed(0)}</strong>
            </div>
            <div className="trip-fare-row">
              <span>Distance</span>
              <strong>{trip.estimated_distance_km.toFixed(1)} km</strong>
            </div>

            {trip.status === "accepted" && trip.otp && (
              <div className="otp-display">
                <p>Share this OTP with your driver</p>
                <div className="otp-code">{trip.otp}</div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
