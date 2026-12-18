import { useEffect, useRef } from 'react';
import { onLive, startLive, stopLive } from '../services/live';

/**
 * Re-runs `refresh` when the server says one of `topics` changed.
 *
 * `refresh` must be quiet (no skeletons, keep what is on screen on failure).
 * Bursts are merged into one call, and each device waits a random moment so a
 * change seen by many people does not hit the server all at once.
 */
export default function useLive(topics, refresh) {
  const latest = useRef(refresh);
  const wanted = useRef(topics);
  useEffect(() => { latest.current = refresh; wanted.current = topics; });

  useEffect(() => {
    let timer = null;
    const off = onLive((changed) => {
      if (!wanted.current.length) return;
      if (!changed.includes('*') && !wanted.current.some((t) => changed.includes(t))) return;
      if (document.visibilityState === 'hidden') return;     // it refreshes when the app returns
      clearTimeout(timer);
      timer = setTimeout(() => latest.current(), 250 + Math.random() * 750);
    });
    return () => { off(); clearTimeout(timer); };
  }, []);
}

/** Keeps the live connection open while a signed-in layout is on screen. */
export function useLiveConnection() {
  useEffect(() => { startLive(); return () => stopLive(); }, []);
}
