/**
 * Cashfree checkout, in one place.
 *
 * The three paid flows — 1-on-1 sessions, cohorts, courses — each had their own
 * copy of the gateway dance: load the SDK, build the options object, open it,
 * handle dismissal. Three copies meant three chances to get the abandon path
 * subtly different, and the abandon path is the one that decides whether a
 * held seat comes back.
 *
 * The server is the source of truth for whether a payment succeeded.
 */

import { api } from './api';

const FINAL = ['paid', 'settled', 'failed', 'expired', 'refunded'];
const SDK_URL = 'https://sdk.cashfree.com/js/v3/cashfree.js';

let sdkPromise = null;

/** Load the Cashfree SDK once, no matter how many flows ask for it. */
export function loadCashfree() {
  if (window.Cashfree) return Promise.resolve(true);
  if (sdkPromise) return sdkPromise;

  sdkPromise = new Promise(resolve => {
    const s = document.createElement('script');
    s.src = SDK_URL;
    s.onload = () => resolve(Boolean(window.Cashfree));
    s.onerror = () => { sdkPromise = null; resolve(false); };
    document.body.appendChild(s);
  });
  return sdkPromise;
}

/** The signed-in user, or an empty object. localStorage can hold junk. */
export function currentUser() {
  try {
    return JSON.parse(localStorage.getItem('user') || '{}');
  } catch {
    return {};
  }
}

/**
 * Cashfree requires customer_phone to create an order, and SKOVO accounts can
 * be created with an email alone — every existing account has phone unset. So
 * checkout collects it rather than assuming the profile has one.
 *
 * Indian mobile numbers: 10 digits starting 6-9. Anything else is rejected here
 * rather than at the gateway, where the error is opaque.
 */
export function normalisePhone(input) {
  const digits = String(input || '').replace(/\D/g, '');
  const local = digits.length === 12 && digits.startsWith('91')
    ? digits.slice(2)
    : digits;
  return /^[6-9]\d{9}$/.test(local) ? local : null;
}

export function needsPhone(user = currentUser()) {
  return !normalisePhone(user.phone);
}

/**
 * Open Cashfree checkout, then show the payment result page.
 *
 * The page changes as soon as either the checkout window closes or the server
 * says the order is settled. The second matters for a QR code scanned with
 * another phone: the window can stay open long after the money has moved.
 * Nothing here decides that a payment succeeded; the result page asks the
 * server, which asks Cashfree.
 *
 * `mode` must match the credentials the server used, so it comes from the server.
 */
export async function openCheckout({ paymentSessionId, mode, orderId, redirectTarget = '_modal' }) {
  const ok = await loadCashfree();
  if (!ok) throw new Error('Could not load the payment gateway. Check your connection and retry.');
  if (!paymentSessionId) throw new Error('No payment session was returned by the server.');

  const cashfree = window.Cashfree({ mode: mode === 'production' ? 'production' : 'sandbox' });

  let open = true;
  const settled = (async () => {
    while (open) {
      await new Promise(r => setTimeout(r, 3000));
      try {
        const { data } = await api.get(`/payments/orders/${orderId}`);
        if (FINAL.includes(data?.response?.status)) return;
      } catch { /* a network blip is not an answer */ }
    }
  })();

  try {
    await Promise.race([cashfree.checkout({ paymentSessionId, redirectTarget }), settled]);
  } finally {
    open = false;
  }
  // A full page load, so the checkout window is removed with the old page.
  window.location.assign(`/payment-result?order=${encodeURIComponent(orderId)}`);
  await new Promise(() => {});     // the caller has nothing left to do
}
