export interface GeocodeResult {
  displayName: string;
  lat: number;
  lng: number;
}

/**
 * Nominatim (OpenStreetMap's free geocoder) — no API key needed.
 * Usage policy requires identifying the app via a custom header and
 * keeping request volume light (we debounce input by 400ms to stay
 * well under the 1 req/sec guideline). Not meant for heavy production
 * traffic — a paid provider (Google Places, Mapbox) would replace this
 * at real scale.
 */
export async function searchAddress(query: string): Promise<GeocodeResult[]> {
  if (query.trim().length < 3) return [];

  const url = new URL("https://nominatim.openstreetmap.org/search");
  url.searchParams.set("q", query);
  url.searchParams.set("format", "json");
  url.searchParams.set("limit", "5");

  const response = await fetch(url.toString(), {
    headers: { "Accept-Language": "en" },
  });
  if (!response.ok) return [];

  const results = (await response.json()) as Array<{ display_name: string; lat: string; lon: string }>;
  return results.map((r) => ({
    displayName: r.display_name,
    lat: parseFloat(r.lat),
    lng: parseFloat(r.lon),
  }));
}

/** Reverse geocode a lat/lng into a human-readable address (used after map clicks/drags/geolocation). */
export async function reverseGeocode(lat: number, lng: number): Promise<string> {
  const url = new URL("https://nominatim.openstreetmap.org/reverse");
  url.searchParams.set("lat", String(lat));
  url.searchParams.set("lon", String(lng));
  url.searchParams.set("format", "json");

  const response = await fetch(url.toString(), {
    headers: { "Accept-Language": "en" },
  });
  if (!response.ok) return `${lat.toFixed(4)}, ${lng.toFixed(4)}`;

  const result = (await response.json()) as { display_name?: string };
  return result.display_name ?? `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
}
