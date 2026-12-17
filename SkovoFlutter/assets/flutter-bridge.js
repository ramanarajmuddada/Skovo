// App-only behaviour for the Flutter app. Runs inside the web app's page.
// Does nothing in a normal browser and never throws. Each helper hands the work
// to the Flutter side through window.flutter_inappwebview.callHandler(name, ...).
(function () {
  if (window.__skovoFlutter) return;
  function call(name) {
    var h = window.flutter_inappwebview;
    if (!h || typeof h.callHandler !== 'function') return null;
    return h.callHandler.apply(h, arguments);
  }
  window.__skovoFlutter = 1;

  // Flutter already keeps the page below the status bar (SafeArea), so the web
  // page must not leave that space a second time.
  var noInset = function () { document.documentElement.style.setProperty('--safe-top', '0px'); };
  if (document.documentElement) noInset(); else document.addEventListener('DOMContentLoaded', noInset);

  // Printing and documents. A WebView has no print dialog and no second window.
  window.print = function () { call('printPage'); };
  var open = window.open.bind(window);
  window.open = function (url) {
    var address = String(url || '');
    if (address.indexOf('blob:') === 0) {
      fetch(address).then(function (r) { return r.text(); }).then(function (html) { call('printDocument', html); });
      return null;
    }
    // Only the invoice on the Bookings screen writes into a blank window. Any other
    // window (a payment page, a link) is a real window and opens as one.
    if ((address && address !== 'about:blank') || location.pathname.indexOf('/bookings') !== 0) return open.apply(null, arguments);
    var html = '';
    return {                       // stands in for the window being written to
      document: {
        write: function (part) { html += part; },
        close: function () { call('printDocument', html); },
      },
      focus: function () {},
      close: function () {},
    };
  };

  // Sharing: the web app calls navigator.share; the phone's share sheet opens.
  if (!navigator.share) {
    navigator.share = function (data) {
      data = data || {};
      call('share', String(data.title || ''), [data.text, data.url].filter(Boolean).join('\n'));
      return Promise.resolve();
    };
  }

  // Files the page builds itself ("Download my data"): a click on a link with a
  // download name and a blob:/data: address. The bytes go to Flutter to save.
  var save = function (link) {
    var address = link.href || '';
    if (!link.hasAttribute('download') || !/^(blob|data):/.test(address)) return false;
    var name = link.getAttribute('download') || 'skovo-file';
    fetch(address).then(function (r) { return r.blob(); }).then(function (blob) {
      var reader = new FileReader();
      reader.onload = function () {
        call('saveFile', name, blob.type || '', String(reader.result).split(',')[1] || '');
      };
      reader.readAsDataURL(blob);
    });
    return true;
  };
  var proto = HTMLAnchorElement.prototype;
  var click = proto.click;
  proto.click = function () { if (!save(this)) click.call(this); };
  var dispatch = proto.dispatchEvent;       // jsPDF clicks a link that is not on the page
  proto.dispatchEvent = function (event) {
    if (event && event.type === 'click' && !this.isConnected && save(this)) return true;
    return dispatch.call(this, event);
  };
  document.addEventListener('click', function (event) {
    var link = event.target && event.target.closest && event.target.closest('a[download]');
    if (link && save(link)) event.preventDefault();
  }, true);
})();
