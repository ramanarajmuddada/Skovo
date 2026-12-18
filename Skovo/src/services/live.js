/**
 * Live updates. One socket per signed-in app; the server says "these topics
 * changed" and every open screen that shows one of them refetches quietly
 * through the normal API. No data rides on the socket.
 *
 * Safety nets so nothing stays stale:
 *  - on (re)connect, and when the app returns from the background after a
 *    while, every screen refreshes ('*');
 *  - while the socket is down, screens refresh every 45 s.
 */
import { io } from 'socket.io-client';
import { SOCKET_URL } from './api';

const listeners = new Set();
let socket = null;
let users = 0;
let everConnected = false;
let hiddenAt = null;
let fallback = null;

const token = () => localStorage.getItem('access_token')
  || localStorage.getItem('achiever_access_token')
  || localStorage.getItem('admin_access_token') || '';

function dispatch(topics) {
  listeners.forEach((fn) => { try { fn(topics); } catch { /* one screen must not stop the rest */ } });
}

function onVisibility() {
  if (document.visibilityState === 'hidden') { hiddenAt = Date.now(); return; }
  const away = hiddenAt ? Date.now() - hiddenAt : 0;
  hiddenAt = null;
  if (socket && !socket.connected) socket.connect();
  if (away > 3000) dispatch(['*']);
}

export function startLive() {
  users += 1;
  if (socket || !token()) return;
  try {
    socket = io(SOCKET_URL, {
      // A function, so a reconnect after the token was refreshed uses the new one.
      auth: (cb) => cb({ token: token() }),
      transports: ['websocket', 'polling'],
      reconnection: true, reconnectionDelay: 1000, reconnectionDelayMax: 15000,
    });
  } catch { socket = null; return; }
  socket.on('connect', () => {
    socket.emit('join_live');
    if (everConnected) dispatch(['*']);          // missed anything while offline
    everConnected = true;
  });
  socket.on('live', (msg) => dispatch((msg && msg.topics) || ['*']));
  document.addEventListener('visibilitychange', onVisibility);
  fallback = setInterval(() => {
    if (document.visibilityState === 'visible' && socket && !socket.connected) dispatch(['*']);
  }, 45000);
}

export function stopLive() {
  users = Math.max(0, users - 1);
  if (users > 0 || !socket) return;
  socket.disconnect();
  socket = null;
  everConnected = false;
  document.removeEventListener('visibilitychange', onVisibility);
  clearInterval(fallback);
}

/** Subscribe to every change; returns the unsubscribe function. */
export function onLive(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
