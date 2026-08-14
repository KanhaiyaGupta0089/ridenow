import { api } from "./client";
import type { Trip } from "../types";

export interface CreateTripPayload {
  pickup_lat: number;
  pickup_lng: number;
  drop_lat: number;
  drop_lng: number;
}

export function requestTrip(payload: CreateTripPayload) {
  return api.post<Trip>("/trips", payload);
}

export function getTrip(tripId: string) {
  return api.get<Trip>(`/trips/${tripId}`);
}

export function listMyTrips() {
  return api.get<Trip[]>("/trips");
}

export function getActiveTripForDriver(driverId: string) {
  return api.get<Trip>(`/trips/active-for-driver/${driverId}`);
}

export function acceptTrip(tripId: string) {
  return api.post<Trip>(`/trips/${tripId}/accept`);
}

export function rejectTrip(tripId: string) {
  return api.post<Trip>(`/trips/${tripId}/reject`);
}

export function startTrip(tripId: string, otp: string) {
  return api.post<Trip>(`/trips/${tripId}/start`, { otp });
}

export function completeTrip(tripId: string) {
  return api.post<Trip>(`/trips/${tripId}/complete`);
}

export interface LatLng {
  lat: number;
  lng: number;
}

export function getTripDriverLocation(tripId: string) {
  return api.get<LatLng>(`/trips/${tripId}/driver-location`);
}
