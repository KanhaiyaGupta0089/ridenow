import { api } from "./client";
import type { AppNotification } from "../types";

export function listNotifications(userId: string) {
  return api.get<AppNotification[]>(`/notifications/${userId}`);
}
