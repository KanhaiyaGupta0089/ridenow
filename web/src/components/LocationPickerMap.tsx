import { useState } from "react";
import { MapContainer, TileLayer, Marker, useMapEvents } from "react-leaflet";
import L from "leaflet";
import type { LatLng } from "../api/trip";
import { reverseGeocode, type GeocodeResult } from "../api/geocoding";
import AddressSearchInput from "./AddressSearchInput";

function pinIcon(color: string): L.DivIcon {
  return L.divIcon({
    className: "",
    html: `<div style="width:18px;height:18px;border-radius:50% 50% 50% 0;background:${color};border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,0.4);transform:rotate(-45deg);"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 18],
  });
}

const PICKUP_ICON = pinIcon("#2563eb");
const DROP_ICON = pinIcon("#dc2626");

type SelectionMode = "pickup" | "drop";

function ClickHandler({ onMapClick }: { onMapClick: (latlng: LatLng) => void }) {
  useMapEvents({
    click(e) {
      onMapClick({ lat: e.latlng.lat, lng: e.latlng.lng });
    },
  });
  return null;
}

interface Props {
  pickup: LatLng;
  drop: LatLng;
  onPickupChange: (point: LatLng) => void;
  onDropChange: (point: LatLng) => void;
}

export default function LocationPickerMap({ pickup, drop, onPickupChange, onDropChange }: Props) {
  const [mode, setMode] = useState<SelectionMode>("pickup");
  const [locating, setLocating] = useState(false);
  const [pickupText, setPickupText] = useState("");
  const [dropText, setDropText] = useState("");

  async function setPointFromMap(point: LatLng, target: SelectionMode) {
    if (target === "pickup") {
      onPickupChange(point);
      setPickupText("Locating address…");
      setPickupText(await reverseGeocode(point.lat, point.lng));
    } else {
      onDropChange(point);
      setDropText("Locating address…");
      setDropText(await reverseGeocode(point.lat, point.lng));
    }
  }

  function handleMapClick(point: LatLng) {
    setPointFromMap(point, mode);
  }

  function handleUseMyLocation() {
    if (!("geolocation" in navigator)) return;
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        await setPointFromMap({ lat: position.coords.latitude, lng: position.coords.longitude }, "pickup");
        setLocating(false);
      },
      () => setLocating(false),
      { enableHighAccuracy: true, timeout: 8000 }
    );
  }

  function handlePickupSelect(result: GeocodeResult) {
    onPickupChange({ lat: result.lat, lng: result.lng });
  }

  function handleDropSelect(result: GeocodeResult) {
    onDropChange({ lat: result.lat, lng: result.lng });
  }

  return (
    <div className="location-picker">
      <div className="address-fields">
        <AddressSearchInput
          placeholder="Search pickup location"
          value={pickupText}
          onChange={setPickupText}
          onSelect={handlePickupSelect}
        />
        <AddressSearchInput
          placeholder="Search drop location"
          value={dropText}
          onChange={setDropText}
          onSelect={handleDropSelect}
        />
      </div>

      <div className="picker-mode-toggle">
        <button type="button" className={mode === "pickup" ? "active" : ""} onClick={() => setMode("pickup")}>
          <span className="picker-dot pickup" /> Set pickup on map
        </button>
        <button type="button" className={mode === "drop" ? "active" : ""} onClick={() => setMode("drop")}>
          <span className="picker-dot drop" /> Set drop on map
        </button>
        <button type="button" className="locate-button" onClick={handleUseMyLocation} disabled={locating}>
          {locating ? "Locating…" : "📍 Use my location"}
        </button>
      </div>

      <div className="trip-map picker-map">
        <MapContainer center={[pickup.lat, pickup.lng]} zoom={13} scrollWheelZoom style={{ height: "100%", width: "100%" }}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Marker
            position={[pickup.lat, pickup.lng]}
            icon={PICKUP_ICON}
            draggable
            eventHandlers={{ dragend: (e) => setPointFromMap(e.target.getLatLng(), "pickup") }}
          />
          <Marker
            position={[drop.lat, drop.lng]}
            icon={DROP_ICON}
            draggable
            eventHandlers={{ dragend: (e) => setPointFromMap(e.target.getLatLng(), "drop") }}
          />
          <ClickHandler onMapClick={handleMapClick} />
        </MapContainer>
      </div>
      <p className="picker-hint">
        Search an address, tap the map to set the {mode === "pickup" ? "pickup" : "drop"} point, or drag a pin directly.
      </p>
    </div>
  );
}
