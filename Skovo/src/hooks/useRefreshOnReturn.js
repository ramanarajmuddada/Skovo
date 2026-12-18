import { useEffect, useRef } from 'react';
import useLive from './useLive';

/**
 * Calls `refresh` when the screen is looked at again after being away.
 *
 * The phone app is rarely closed for real: it goes to the background and comes
 * back with the screen exactly as it was left, so a class that had since ended
 * still showed "End session". `refresh` should be quiet -- no skeletons, and
 * keep what is on screen if the request fails.
 */
export default function useRefreshOnReturn(refresh, liveTopics = []) {
  const latest = useRef(refresh);
  useEffect(() => { latest.current = refresh; });
  useLive(liveTopics, () => latest.current());   // and when the server says these topics changed

  useEffect(() => {
    let hiddenAt = null;
    const onChange = () => {
      if (document.visibilityState === 'hidden') { hiddenAt = Date.now(); return; }
      // A glance at another app for a moment is not worth a request.
      if (hiddenAt && Date.now() - hiddenAt > 3000) latest.current();
      hiddenAt = null;
    };
    document.addEventListener('visibilitychange', onChange);
    return () => document.removeEventListener('visibilitychange', onChange);
  }, []);
}
