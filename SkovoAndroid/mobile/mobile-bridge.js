// App-only behaviour, loaded by the Android app after the web app.
// Does nothing in a normal browser, and never throws: if a native call is not
// available the app simply keeps the default look.
(function () {
  var cap = window.Capacitor;
  if (!cap || typeof cap.isNativePlatform !== 'function' || !cap.isNativePlatform()) return;

  // Status-bar icons follow the web app's dark / light theme.
  function syncSystemBars() {
    try {
      var bars = cap.Plugins && cap.Plugins.SystemBars;
      if (!bars) return;
      var dark = document.documentElement.classList.contains('dark');
      bars.setStyle({ style: dark ? 'DARK' : 'LIGHT' });
    } catch (e) { /* keep the default */ }
  }

  syncSystemBars();
  try {
    new MutationObserver(syncSystemBars).observe(document.documentElement, {
      attributes: true, attributeFilter: ['class'],
    });
  } catch (e) { /* older WebView */ }
})();
