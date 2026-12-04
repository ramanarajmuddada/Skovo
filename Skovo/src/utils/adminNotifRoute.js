// The admin screen a notification is about.
const BASE = '/skovo-platform-panel-admin';
const ROUTES = {
  achiever_application: `${BASE}/achiever-review`,
  achiever_document:    `${BASE}/achiever-review`,
  payout_request:       `${BASE}/payments?tab=payouts`,
  support_issue:        `${BASE}/support?tab=issues`,
};

export const adminRouteFor = (n) => ROUTES[n?.reference_type] || null;

// The button on a notification that opens that screen. Clicking a notification
// itself only opens the Notifications page; the admin chooses to go further.
const LABELS = {
  achiever_application: 'Open Achiever Review',
  achiever_document:    'Open Achiever Review',
  payout_request:       'Open payouts',
  support_issue:        'Open support',
};
export const adminRouteLabel = (n) => LABELS[n?.reference_type] || 'Open';

// The header bell and the Notifications page tell each other when read state or
// the list changes, so the badge never disagrees with the page.
export const NOTIFS_READ = 'skovo-admin-notifs-read';
export const NOTIFS_NEW = 'skovo-admin-notifs-new';
