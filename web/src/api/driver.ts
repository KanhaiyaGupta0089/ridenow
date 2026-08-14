import { api } from "./client";
import type { DriverProfile, DriverStatus } from "../types";

export function createDriverProfile(vehicleNumber?: string) {
  return api.post<DriverProfile>("/drivers", { vehicle_number: vehicleNumber ?? null });
}

export function getDriverProfile(userId: string) {
  return api.get<DriverProfile>(`/drivers/${userId}`);
}

export function updateDriverStatus(userId: string, status: DriverStatus) {
  return api.patch<DriverProfile>(`/drivers/${userId}/status`, { status });
}

export function updateDriverLocation(userId: string, lat: number, lng: number) {
  return api.patch<{ status: string }>(`/drivers/${userId}/location`, { lat, lng });
}
