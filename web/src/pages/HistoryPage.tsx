import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { listMyTrips } from "../api/trip";
import { listNotifications } from "../api/notifications";
import type { Trip, AppNotification } from "../types";
import TripStatusBadge from "../components/TripStatusBadge";

const NOTIFICATION_LABELS: Record<string, string> = {
  "trip.completed": "🏁 Trip completed",
  "payment.completed": "💳 Payment successful",
  "payment.failed": "❌ Payment failed",
  "driver.matched": "🚗 Driver matched",
};

export default function HistoryPage() {
  const { user } = useAuth();
  const [trips, setTrips] = useState<Trip[]>([]);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) return;
    Promise.all([listMyTrips(), listNotifications(user.user_id)])
      .then(([tripsData, notificationsData]) => {
        setTrips(tripsData);
        setNotifications(notificationsData);
      })
      .finally(() => setLoading(false));
  }, [user]);

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>📜 History</h1>
        <Link to={user?.role === "rider" ? "/rider" : "/driver"} className="secondary-link">
          ← Back to dashboard
        </Link>
      </header>

      <main className="dashboard-main history-grid">
        <section className="card">
          <h2>Past Trips</h2>
          {loading ? (
            <p className="empty-state">Loading…</p>
          ) : trips.length === 0 ? (
            <p className="empty-state">No trips yet</p>
          ) : (
            <ul className="history-list">
              {trips.map((trip) => (
                <li key={trip.id}>
                  <div>
                    <strong>{trip.id.slice(0, 8)}</strong>
                    <span className="trip-route-mini">
                      {trip.pickup_lat.toFixed(3)},{trip.pickup_lng.toFixed(3)} →{" "}
                      {trip.drop_lat.toFixed(3)},{trip.drop_lng.toFixed(3)}
                    </span>
                  </div>
                  <TripStatusBadge status={trip.status} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h2>Notifications</h2>
          {loading ? (
            <p className="empty-state">Loading…</p>
          ) : notifications.length === 0 ? (
            <p className="empty-state">No notifications yet</p>
          ) : (
            <ul className="history-list">
              {notifications.map((n) => (
                <li key={n.id}>
                  <span>{NOTIFICATION_LABELS[n.type] ?? n.type}</span>
                  <time>{new Date(n.created_at).toLocaleString()}</time>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
    </div>
  );
}
