import { useEffect } from "react";

/** Vibrates the device in a repeating pattern while `active` — no-op on devices/browsers without vibration support (most desktops). */
export function useVibration(active: boolean) {
  useEffect(() => {
    if (!active || !("vibrate" in navigator)) return;

    navigator.vibrate([300, 200, 300, 200]);
    const interval = window.setInterval(() => navigator.vibrate([300, 200, 300, 200]), 1500);

    return () => {
      window.clearInterval(interval);
      navigator.vibrate(0);
    };
  }, [active]);
}
