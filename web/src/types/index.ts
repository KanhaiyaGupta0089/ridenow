export type Role = "rider" | "driver";

export interface AuthUser {
  user_id: string;
  role: Role;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface RiderProfile {
  id: string;
  user_id: string;
  default_pickup_address: string | null;
  rating: number;
}

export type DriverStatus = "offline" | "available" | "on_trip";

export interface DriverProfile {
  id: string;
  user_id: string;
  vehicle_number: string | null;
  rating: number;
  status: DriverStatus;
}

export type TripStatus =
  | "requested"
  | "offered"
  | "accepted"
  | "in_progress"
  | "completed"
  | "no_driver_found"
  | "cancelled";

export type PaymentStatus = "pending" | "paid" | "payment_failed";

export interface Trip {
  id: string;
  rider_id: string;
  driver_id: string | null;
  pickup_lat: number;
  pickup_lng: number;
  drop_lat: number;
  drop_lng: number;
  estimated_fare: number;
  estimated_distance_km: number;
  status: TripStatus;
  payment_status: PaymentStatus;
  otp: string | null; // only ever populated for the rider — gateway strips it for everyone else
}

export interface AppNotification {
  id: string;
  type: string;
  payload: Record<string, unknown>;
  is_read: boolean;
  created_at: string;
}

export interface ApiError {
  error_code: string;
  message: string;
  incident_id?: string;
}
