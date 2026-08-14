import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Polyline, useMap } from "react-leaflet";
import L from "leaflet";
import type { LatLng } from "../api/trip";

// Leaflet's default marker icons reference image files that Vite's bundler
// doesn't resolve automatically — build custom colored pin icons via inline
// SVG data URIs instead of relying on the (broken-by-default) image paths.
function pinIcon(color: string): L.DivIcon {
  return L.divIcon({
    className: "",
    html: `<div style="width:16px;height:16px;border-radius:50%;background:${color};border:3px solid white;box-shadow:0 1px 4px rgba(0,0,0,0.4);"></div>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  });
}

function carIcon(): L.DivIcon {
  return L.divIcon({
    className: "",
    html: `<div style="font-size:22px;transform:translate(-50%,-50%);">🚗</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
}

const PICKUP_ICON = pinIcon("#2563eb");
const DROP_ICON = pinIcon("#dc2626");
const CAR_ICON = carIcon();

function FitBounds({ points }: { points: LatLng[] }) {
  const map = useMap();
  useEffect(() => {
    if (points.length === 0) return;
    const bounds = L.latLngBounds(points.map((p) => [p.lat, p.lng]));
    map.fitBounds(bounds, { padding: [40, 40] });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify(points)]);
  return null;
}

interface Props {
  pickup: LatLng;
  drop: LatLng;
  driverLocation?: LatLng | null;
  height?: number;
}

export default function TripMap({ pickup, drop, driverLocation, height = 260 }: Props) {
  const boundsPoints = driverLocation ? [pickup, drop, driverLocation] : [pickup, drop];

  return (
    <div className="trip-map" style={{ height }}>
      <MapContainer center={[pickup.lat, pickup.lng]} zoom={13} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Marker position={[pickup.lat, pickup.lng]} icon={PICKUP_ICON} />
        <Marker position={[drop.lat, drop.lng]} icon={DROP_ICON} />
        <Polyline positions={[[pickup.lat, pickup.lng], [drop.lat, drop.lng]]} pathOptions={{ color: "#767b8a", dashArray: "6 8", weight: 2 }} />
        {driverLocation && <Marker position={[driverLocation.lat, driverLocation.lng]} icon={CAR_ICON} />}
        <FitBounds points={boundsPoints} />
      </MapContainer>
    </div>
  );
}
