// App-only behaviour, loaded by the Android app after the web app.
// Does nothing in a normal browser, and never throws: if a native call is not
// available the app simply keeps the default look.
//
// System bars. On Android 15+ the app sits between the status bar and the
// bottom navigation bar (Capacitor pads it; see MainActivity.java). The two
// bands are painted in the colours of the page's own top and bottom edges, so
// the navbar looks as it does on the website, and the bar icons are made light
// or dark to stay readable on them. On Android 14 and older there are no bands
// and only the icon colour applies.
(function () {
  var cap = window.Capacitor;
  if (!cap || typeof cap.isNativePlatform !== 'function' || !cap.isNativePlatform()) return;

  var FALLBACK_DARK = '#020617', FALLBACK_LIGHT = '#ffffff';
  var last = '';

  function parseRgb(s) {
    var m = /rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)/.exec(s || '');
    if (!m) return null;
    var a = m[4] === undefined ? 1 : (m[4].slice(-1) === '%' ? parseFloat(m[4]) / 100 : parseFloat(m[4]));
    return { r: +m[1], g: +m[2], b: +m[3], a: a };
  }
  function hex(c) {
    return '#' + [c.r, c.g, c.b].map(function (v) {
      var h = Math.max(0, Math.min(255, Math.round(v))).toString(16);
      return h.length === 1 ? '0' + h : h;
    }).join('');
  }
  function isLight(c) { return (0.299 * c.r + 0.587 * c.g + 0.114 * c.b) > 150; }

  // The first mostly-opaque background colour at (x, y), walking up from the
  // element there. Semi-transparent bars (backdrop blur) count as their colour.
  function colourAt(x, y) {
    var el = document.elementFromPoint(x, y);
    while (el && el.nodeType === 1) {
      var c = parseRgb(getComputedStyle(el).backgroundColor);
      if (c && c.a >= 0.5) return c;
      el = el.parentElement;
    }
    var dark = document.documentElement.classList.contains('dark');
    return parseRgb(dark ? 'rgb(2,6,23)' : 'rgb(255,255,255)');
  }

  function sync() {
    try {
      var w = window.innerWidth, h = window.innerHeight;
      var top = colourAt(w / 2, 1), bottom = colourAt(w / 2, h - 2);
      var key = hex(top) + hex(bottom);
      if (key === last) return;
      last = key;
      if (window.SkovoBars && typeof window.SkovoBars.setColors === 'function') {
        window.SkovoBars.setColors(hex(top), hex(bottom));
      }
      var bars = cap.Plugins && cap.Plugins.SystemBars;
      if (bars) {
        // DARK = light icons, for a dark background.
        bars.setStyle({ style: isLight(top) ? 'LIGHT' : 'DARK', bar: 'StatusBar' });
        bars.setStyle({ style: isLight(bottom) ? 'LIGHT' : 'DARK', bar: 'NavigationBar' });
      }
    } catch (e) { /* keep the current look */ }
  }

  // Re-check after anything that can change the colour at the edges: theme,
  // navigation, content changes, scrolling (bars that turn solid on scroll).
  var timer = null;
  function soon() { if (timer) return; timer = setTimeout(function () { timer = null; sync(); }, 150); }

  try {
    new MutationObserver(soon).observe(document.documentElement, {
      attributes: true, childList: true, subtree: true, attributeFilter: ['class', 'style'],
    });
  } catch (e) { /* older WebView */ }
  ['pushState', 'replaceState'].forEach(function (k) {
    var orig = history[k];
    if (typeof orig !== 'function') return;
    history[k] = function () { var r = orig.apply(this, arguments); soon(); return r; };
  });
  window.addEventListener('popstate', soon);
  window.addEventListener('scroll', soon, { passive: true });
  window.addEventListener('resize', soon);
  window.addEventListener('load', soon);
  document.addEventListener('visibilitychange', soon);
  if (document.readyState !== 'loading') sync(); else document.addEventListener('DOMContentLoaded', sync);
})();
