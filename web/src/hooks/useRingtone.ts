import { useEffect, useRef } from "react";

/**
 * Plays a looping two-tone "incoming call" style ring while `active` is true,
 * synthesized with the Web Audio API (no audio file to bundle/host).
 */
export function useRingtone(active: boolean) {
  const audioCtxRef = useRef<AudioContext | null>(null);
  const intervalRef = useRef<number | null>(null);

  useEffect(() => {
    if (!active) return;

    const AudioContextClass = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    const ctx = new AudioContextClass();
    audioCtxRef.current = ctx;

    function playRingBurst() {
      const now = ctx.currentTime;
      [0, 0.3].forEach((offset) => {
        const oscillator = ctx.createOscillator();
        const gain = ctx.createGain();
        oscillator.type = "sine";
        oscillator.frequency.setValueAtTime(880, now + offset);
        gain.gain.setValueAtTime(0, now + offset);
        gain.gain.linearRampToValueAtTime(0.25, now + offset + 0.02);
        gain.gain.linearRampToValueAtTime(0, now + offset + 0.25);
        oscillator.connect(gain);
        gain.connect(ctx.destination);
        oscillator.start(now + offset);
        oscillator.stop(now + offset + 0.3);
      });
    }

    playRingBurst();
    intervalRef.current = window.setInterval(playRingBurst, 1500);

    return () => {
      if (intervalRef.current) window.clearInterval(intervalRef.current);
      ctx.close();
    };
  }, [active]);
}
