import { useEffect, useLayoutEffect, useRef } from 'react';
import { useLocation, useNavigationType } from 'react-router-dom';

/**
 * Scroll handling for the portal's scrolling pane on navigation:
 *   - a new page (link, button, redirect) opens at the top;
 *   - Back / Forward (browser buttons, the phone's back button) returns to the
 *     exact position the reader left that page at.
 *
 * The portals do not scroll the window. The shell is `h-screen overflow-hidden`
 * and the scrolling element is the `<main>` inside it, so neither the browser's
 * own scroll restoration nor React Router's `ScrollRestoration` — both of which
 * act on the window — does anything here. `<main>` is stable across navigation
 * (`PageTransition` remounts only its children), so without this its offset
 * would carry over from page to page: leave the colleges list scrolled halfway,
 * open College Predictor, and its form sits above the viewport.
 *
 * Positions are kept per history entry (`location.key`), so going back to the
 * dashboard twice in different places restores each one correctly. They also
 * survive a reload of the tab (sessionStorage), best effort.
 *
 * Restoring has to wait for the page: the dashboard remounts and shows
 * skeletons first, so the saved offset may not exist yet. The target is
 * re-applied each frame until the content is tall enough and has stopped
 * changing size, for up to 5 seconds — and never fights the reader: the first
 * touch, wheel or key press cancels it.
 *
 * useLayoutEffect: runs before paint, so a new page is never shown at the old
 * offset first.
 *
 * A new query string on the same path (filters, tabs, table pages) keeps the
 * current position: it is the same page, and jumping to the top when someone
 * pages a table would be worse.
 *
 * @param {React.RefObject<HTMLElement>} ref - the scrolling element.
 */
const STORE = 'skovo.scroll.v1';
const MAX_ENTRIES = 50;

let saved = null;
function positions() {
  if (saved) return saved;
  saved = {};
  try { saved = JSON.parse(sessionStorage.getItem(STORE) || '{}') || {}; } catch { saved = {}; }
  return saved;
}
function remember(key, top) {
  const p = positions();
  delete p[key];
  p[key] = Math.max(0, Math.round(top));
  const keys = Object.keys(p);
  if (keys.length > MAX_ENTRIES) keys.slice(0, keys.length - MAX_ENTRIES).forEach((k) => delete p[k]);
  try { sessionStorage.setItem(STORE, JSON.stringify(p)); } catch { /* private mode: memory only */ }
}

export default function useScrollTopOnNavigate(ref) {
  const location = useLocation();
  const navType = useNavigationType();
  const keyRef = useRef(location.key);
  const pathRef = useRef(null);
  const lastTop = useRef(0);
  const restoring = useRef(null);

  // Track where the reader is on the current entry.
  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const onScroll = () => {
      if (restoring.current) return; // our own writes while restoring
      lastTop.current = el.scrollTop;
      remember(keyRef.current, el.scrollTop);
    };
    el.addEventListener('scroll', onScroll, { passive: true });
    return () => el.removeEventListener('scroll', onScroll);
  }, [ref]);

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    // Leaving the previous entry: keep its last position (read from the
    // listener, since the new page may already have clamped scrollTop).
    if (keyRef.current !== location.key) remember(keyRef.current, lastTop.current);
    keyRef.current = location.key;
    const samePage = pathRef.current === location.pathname;
    pathRef.current = location.pathname;
    // Same page, new query string (filter, tab, table page): stay where you are.
    if (samePage && navType !== 'POP') { remember(location.key, el.scrollTop); return undefined; }

    const target = navType === 'POP' ? positions()[location.key] : undefined;
    // Not scrollTo({ behavior: 'smooth' }): assigning scrollTop is exempt from
    // a `scroll-behavior: smooth` stylesheet, so there is no visible glide.
    if (!target) {
      el.scrollTop = 0;
      lastTop.current = 0;
      return undefined;
    }

    let frame = 0;
    let lastHeight = -1;
    let stableSince = 0;
    const started = performance.now();
    const stop = () => {
      if (!restoring.current) return;
      cancelAnimationFrame(frame);
      restoring.current = null;
      ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach((t) => el.removeEventListener(t, stop));
      lastTop.current = el.scrollTop;
    };
    restoring.current = stop;
    ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach((t) => el.addEventListener(t, stop, { passive: true }));

    const step = (now) => {
      el.scrollTop = target;
      const reached = Math.abs(el.scrollTop - target) <= 1;
      if (el.scrollHeight !== lastHeight) { lastHeight = el.scrollHeight; stableSince = now; }
      if ((reached && now - stableSince > 400) || now - started > 5000) { stop(); return; }
      frame = requestAnimationFrame(step);
    };
    el.scrollTop = target;
    frame = requestAnimationFrame(step);
    return stop;
  }, [location.pathname, location.key, navType, ref]); // eslint-disable-line react-hooks/exhaustive-deps
}
