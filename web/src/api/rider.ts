import { api } from "./client";
import type { RiderProfile } from "../types";

export function createRiderProfile(defaultPickupAddress?: string) {
  return api.post<RiderProfile>("/riders", { default_pickup_address: defaultPickupAddress ?? null });
}

export function getRiderProfile(userId: string) {
  return api.get<RiderProfile>(`/riders/${userId}`);
}
