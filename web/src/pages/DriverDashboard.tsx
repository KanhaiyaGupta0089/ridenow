import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { useNotificationSocket } from "../contexts/useNotificationSocket";
import { createDriverProfile, getDriverProfile, updateDriverStatus, updateDriverLocation } from "../api/driver";
import { getActiveTripForDriver, acceptTrip, rejectTrip, startTrip, completeTrip } from "../api/trip";
import { ApiRequestError } from "../api/client";
import type { DriverStatus, Trip } from "../types";
import RideOfferModal from "../components/RideOfferModal";
import TripStatusBadge from "../components/TripStatusBadge";
import TripMap from "../components/TripMap";

const FALLBACK_LOCATION = { lat: 12.9716, lng: 77.5946 };

export default function DriverDashboard() {
  const { user, token, logout } = useAuth();
  const { showToast } = useToast();
  const [status, setStatus] = useState<DriverStatus>("offline");
  const [trip, setTrip] = useState<Trip | null>(null);
  const [otpInput, setOtpInput] = useState("");
  const [busy, setBusy] = useState(false);
  const pollRef = useRef<number | null>(null);
  const watchIdRef = useRef<number | null>(null);
  const liveNotifications = useNotificationSocket(token);

  useEffect(() => {
    if (!user) return;
    getDriverProfile(user.user_id)
      .then((profile) => setStatus(profile.status))
      .catch(async (err) => {
        if (err instanceof ApiRequestError && err.errorCode === "driver_not_found") {
          const profile = await createDriverProfile();
          setStatus(profile.status);
        }
      });
  }, [user]);

  async function refreshActiveTrip() {
    if (!user) return;
    try {
      const active = await getActiveTripForDriver(user.user_id);
      setTrip(active);
    } catch (err) {
      if (err instanceof ApiRequestError && err.errorCode === "no_active_trip") {
        setTrip(null);
      } else {
        console.error("Failed to refresh active trip:", err);
      }
    }
  }

  useEffect(() => {
    if (liveNotifications.length === 0) return;
    if (liveNotifications[0].type === "driver.matched") {
      refreshActiveTrip();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [liveNotifications]);

  useEffect(() => {
    if (!user || status !== "available") return;
    pollRef.current = window.setInterval(refreshActiveTrip, 10000);
    return () => {
      if (pollRef.current) window.clearInterval(pollRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, status]);

  // Continuously report real GPS position while online OR actively on a
  // trip — driver-service routes it into whichever geo-index (available
  // vs on-trip) matches the current status. Falls back to a fixed point
  // if geolocation is unavailable/denied, so the demo still works.
  useEffect(() => {
    if (!user || (status !== "available" && status !== "on_trip")) {
      if (watchIdRef.current !== null) {
        navigator.geolocation.clearWatch(watchIdRef.current);
        watchIdRef.current = null;
      }
      return;
    }

    if (!("geolocation" in navigator)) {
      updateDriverLocation(user.user_id, FALLBACK_LOCATION.lat, FALLBACK_LOCATION.lng);
      return;
    }

    watchIdRef.current = navigator.geolocation.watchPosition(
      (position) => {
        updateDriverLocation(user.user_id, position.coords.latitude, position.coords.longitude).catch(() => {});
      },
      () => {
        updateDriverLocation(user.user_id, FALLBACK_LOCATION.lat, FALLBACK_LOCATION.lng).catch(() => {});
      },
      { enableHighAccuracy: true, maximumAge: 5000 }
    );

    return () => {
      if (watchIdRef.current !== null) {
        navigator.geolocation.clearWatch(watchIdRef.current);
        watchIdRef.current = null;
      }
    };
  }, [user, status]);

  async function handleToggleAvailable() {
    if (!user) return;
    setBusy(true);
    try {
      const newStatus: DriverStatus = status === "available" ? "offline" : "available";
      const profile = await updateDriverStatus(user.user_id, newStatus);
      setStatus(profile.status);
      showToast(
        newStatus === "available" ? "You're online — looking for rides nearby" : "You're offline",
        newStatus === "available" ? "success" : "info"
      );
    } catch (err) {
      showToast(err instanceof ApiRequestError ? err.message : "Could not update status", "error");
    } finally {
      setBusy(false);
    }
  }

  async function handleAccept() {
    if (!trip || !user) return;
    setBusy(true);
    try {
      setTrip(await acceptTrip(trip.id));
      const profile = await updateDriverStatus(user.user_id, "on_trip");
      setStatus(profile.status);
      showToast("Ride accepted — head to pickup", "success");
    } catch (err) {
      showToast(err instanceof ApiRequestError ? err.message : "Could not accept trip", "error");
    } finally {
      setBusy(false);
    }
  }

  async function handleReject() {
    if (!trip) return;
    setBusy(true);
    try {
      await rejectTrip(trip.id);
      setTrip(null);
      showToast("Ride declined", "info");
    } catch (err) {
      showToast(err instanceof ApiRequestError ? err.message : "Could not reject trip", "error");
    } finally {
      setBusy(false);
    }
  }

  async function handleStart() {
    if (!trip) return;
    setBusy(true);
    try {
      setTrip(await startTrip(trip.id, otpInput));
      setOtpInput("");
      showToast("Trip started", "success");
    } catch (err) {
      showToast(err instanceof ApiRequestError ? err.message : "Incorrect OTP", "error");
    } finally {
      setBusy(false);
    }
  }

  async function handleComplete() {
    if (!trip || !user) return;
    setBusy(true);
    try {
      setTrip(await completeTrip(trip.id));
      const profile = await updateDriverStatus(user.user_id, "available");
      setStatus(profile.status);
      showToast("Trip completed", "success");
    } catch (err) {
      showToast(err instanceof ApiRequestError ? err.message : "Could not complete trip", "error");
    } finally {
      setBusy(false);
    }
  }

  const showOfferModal = trip?.status === "offered";

  return (
    <div className="dashboard driver-theme">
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
        <div className={`availability-card ${status}`}>
          <div className="availability-info">
            <span className={`availability-dot ${status}`} />
            <div>
              <div className="availability-title">
                {status === "on_trip" ? "On a trip" : status === "available" ? "You're Online" : "You're Offline"}
              </div>
              <div className="availability-subtitle">
                {status === "on_trip"
                  ? "Location shared with rider"
                  : status === "available"
                  ? "Waiting for ride requests…"
                  : "Go online to start earning"}
              </div>
            </div>
          </div>
          <label className="toggle-switch">
            <input
              type="checkbox"
              checked={status === "available" || status === "on_trip"}
              onChange={handleToggleAvailable}
              disabled={busy || status === "on_trip"}
            />
            <span className="toggle-slider" />
          </label>
        </div>

        {trip && (trip.status === "accepted" || trip.status === "in_progress") && (
          <div className="card trip-card active-trip-card">
            <div className="trip-card-header">
              <h2>Current Trip</h2>
              <TripStatusBadge status={trip.status} />
            </div>

            <TripMap pickup={{ lat: trip.pickup_lat, lng: trip.pickup_lng }} drop={{ lat: trip.drop_lat, lng: trip.drop_lng }} />

            <div className="trip-fare-row">
              <span>Estimated fare</span>
              <strong>₹{trip.estimated_fare.toFixed(0)}</strong>
            </div>
            <div className="trip-fare-row">
              <span>Distance</span>
              <strong>{trip.estimated_distance_km.toFixed(1)} km</strong>
            </div>

            {trip.status === "accepted" && (
              <div className="otp-entry">
                <label>
                  Enter rider's OTP to start trip
                  <input
                    value={otpInput}
                    onChange={(e) => setOtpInput(e.target.value)}
                    maxLength={4}
                    placeholder="0000"
                    inputMode="numeric"
                  />
                </label>
                <button onClick={handleStart} disabled={busy || otpInput.length !== 4}>
                  Start Trip
                </button>
              </div>
            )}

            {trip.status === "in_progress" && (
              <button className="complete-button" onClick={handleComplete} disabled={busy}>
                🏁 Complete Trip
              </button>
            )}
          </div>
        )}

        {!trip && status === "available" && (
          <div className="card empty-state-card">
            <div className="pulse-dot" />
            <p>Searching for nearby ride requests…</p>
          </div>
        )}
      </main>

      {showOfferModal && trip && (
        <RideOfferModal trip={trip} onAccept={handleAccept} onReject={handleReject} busy={busy} />
      )}
    </div>
  );
}
