// The web app's own Vite config, plus what differs in the Android app. The web
// app's files are not touched: these changes are made in memory while building.
//
//  * There is no landing page. "/" goes straight to the Login screen, or to the
//    achiever portal for a signed-in achiever. (A signed-in student never gets
//    here: the web app already sends them to their dashboard.)
//  * The landing page was the only way to reach the achiever sign-in, so the two
//    sign-in screens link to each other.
import base from '../../Skovo/vite.config.js';

const NO_LANDING = `
import { Navigate } from 'react-router-dom';
export default function LandingPage() {
  const achiever = localStorage.getItem('achiever_access_token');
  return <Navigate to={achiever ? '/skovo-achiever-portal' : '/login'} replace />;
}
`;

const link = (question, to, label) => `
      <p className="mt-4 text-center text-sm text-slate-500">
        ${question}{' '}
        <Link to="${to}" className="font-semibold inline-block py-2" style={{ color: 'var(--accent)' }}>${label}</Link>
      </p>
`;

// file -> the closing tag the link goes in front of
const SWITCHES = {
  '/src/pages/Login.jsx': ['</AuthLayout>', link('Are you an achiever?', '/skovo-achiever-portal/login', 'Achiever sign in')],
  '/src/pages/achiever/AchieverLogin.jsx': ['</AchieverAuthLayout>', link('Are you a student?', '/login', 'Student sign in')],
};

const changed = new Set();

const appOnly = {
  name: 'skovo-android-app',
  enforce: 'pre',
  transform(code, id) {
    const file = id.split('?')[0].replace(/\\/g, '/');
    if (file.endsWith('/src/pages/LandingPage.jsx')) {
      changed.add('landing');
      return { code: NO_LANDING, map: null };
    }
    const key = Object.keys(SWITCHES).find((k) => file.endsWith(k));
    if (!key) return null;
    const [tag, extra] = SWITCHES[key];
    // The last one is the sign-in form; an earlier one is the code-entry step.
    // Fail loudly if the screen changes shape, rather than ship without the link.
    const at = code.lastIndexOf(tag);
    if (at < 0) this.error(`${key}: no ${tag}`);
    changed.add(key);
    return { code: code.slice(0, at) + extra + code.slice(at), map: null };
  },
  buildEnd(error) {
    if (!error && changed.size !== 1 + Object.keys(SWITCHES).length) {
      this.error(`App-only changes not applied: only ${[...changed].join(', ') || 'none'}`);
    }
  },
};

export default { ...base, plugins: [appOnly, ...base.plugins] };
