import { useEffect, useRef, useState } from "react";
import { getWebSocketUrl } from "../api/client";
import type { AppNotification } from "../types";

export function useNotificationSocket(token: string | null) {
  const [liveNotifications, setLiveNotifications] = useState<AppNotification[]>([]);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!token) return;

    const socket = new WebSocket(getWebSocketUrl(token));
    socketRef.current = socket;

    socket.onmessage = (event) => {
      const notification = JSON.parse(event.data) as AppNotification;
      setLiveNotifications((prev) => [notification, ...prev]);
    };

    return () => {
      socket.close();
    };
  }, [token]);

  return liveNotifications;
}
