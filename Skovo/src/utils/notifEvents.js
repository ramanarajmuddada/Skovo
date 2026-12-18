import { useCallback, useEffect, useState } from 'react';
import useLive from '../hooks/useLive';

/**
 * Keeps every notification bell in step with what the reader just did.
 *
 * The bells (student header, achiever header) used to load the unread count
 * once, when the layout mounted. Marking notifications read on the
 * Notifications page changed the server but not the bell, so the old number
 * stayed until the app was restarted — and on the phone app, which is rarely
 * restarted, that looked like "Mark all as read" did nothing.
 *
 * Now a page that changes read state calls notifsChanged(unread?) after the
 * server confirms it. Bells listening through useUnreadCount() show the
 * page's number at once (when it is given) and then re-read the true count
 * from the server. Bells also re-read when the app comes back to the
 * foreground, so a change made on another device shows up too.
 */
const EVENT = 'skovo:notifs-changed';

export function notifsChanged(unread) {
  try {
    window.dispatchEvent(new CustomEvent(EVENT, { detail: { unread: Number.isFinite(unread) ? unread : null } }));
  } catch { /* very old WebView: the bell catches up on its next refresh */ }
}

/**
 * The unread count for a bell. `client` is the portal's API client.
 * Returns [count, setCount, refresh].
 */
export function useUnreadCount(client) {
  const [count, setCount] = useState(0);

  const refresh = useCallback(() => {
    client.get('/notifications/unread-count')
      .then(({ data }) => { if (data && data.bool) setCount(data.response.count || 0); })
      .catch(() => {});
  }, [client]);

  useEffect(() => {
    refresh();
    const onChanged = (e) => {
      const n = e && e.detail ? e.detail.unread : null;
      if (Number.isFinite(n)) setCount(Math.max(0, n));
      refresh();
    };
    const onVisible = () => { if (document.visibilityState === 'visible') refresh(); };
    window.addEventListener(EVENT, onChanged);
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('focus', onVisible);
    return () => {
      window.removeEventListener(EVENT, onChanged);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('focus', onVisible);
    };
  }, [refresh]);

  useLive(['notifications'], refresh);   // a new notification moves the badge at once

  return [count, setCount, refresh];
}
