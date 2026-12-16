// SKOVO for Android, built with Flutter.
//
// The student and achiever screens are the website's own (bundled into the app,
// so they open instantly and never show the landing page). Flutter provides the
// app around them: the window, the back button, the camera/file chooser, share,
// saving files, printing, and in-app payment pop-ups. The app talks to the live
// backend (api.skovoai.com) only; it never connects to the database itself.
import 'dart:async';
import 'dart:collection';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'package:path_provider/path_provider.dart';
import 'package:printing/printing.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

const _appHost = 'skovoai.com';
const _background = Color(0xFF020617);
const _files = MethodChannel('skovo/files');
const _upi = MethodChannel('skovo/upi');

// Cashfree's checkout offers PhonePe, Google Pay and other UPI apps inside a
// web view only when window.Android has these two methods. It reads the list
// synchronously, so the list is collected before the page loads.
String _upiScript(String apps) => '''
(function () {
  if (window.Android) return;
  var apps = ${jsonEncode(apps)};
  window.Android = {
    getAppList: function () { return apps; },
    openApp: function (app, link) {
      window.location.href = 'skovoupi://open?app=' + encodeURIComponent(app) + '&link=' + encodeURIComponent(link);
      return true;
    }
  };
})();
''';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.light,
    systemNavigationBarColor: _background,
    systemNavigationBarIconBrightness: Brightness.light,
  ));
  runApp(const SkovoApp());
}

class SkovoApp extends StatelessWidget {
  const SkovoApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'SKOVO',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(brightness: Brightness.dark, scaffoldBackgroundColor: _background),
        home: const SkovoHome(),
      );
}

// ── Serving the bundled website as https://skovoai.com ─────────────────────────
//
// Requests for skovoai.com are answered from the app's own files; everything
// else (the API, fonts, payment pages) goes to the network as usual. Using the
// real address keeps cookies, storage and cross-origin rules the same as on the
// website. A path with no file extension is a screen, so it gets index.html.

class BundledSite {
  static Set<String>? _names;

  static const _types = {
    'html': 'text/html', 'js': 'text/javascript', 'mjs': 'text/javascript', 'css': 'text/css',
    'json': 'application/json', 'svg': 'image/svg+xml', 'png': 'image/png', 'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg', 'webp': 'image/webp', 'gif': 'image/gif', 'ico': 'image/x-icon',
    'woff': 'font/woff', 'woff2': 'font/woff2', 'ttf': 'font/ttf', 'txt': 'text/plain',
    'webmanifest': 'application/manifest+json', 'map': 'application/json',
  };

  static Future<void> load() async {
    final manifest = await AssetManifest.loadFromAssetBundle(rootBundle);
    _names = manifest.listAssets().where((a) => a.startsWith('assets/www/')).toSet();
  }

  static Future<WebResourceResponse?> answer(WebResourceRequest request) async {
    final url = request.url;
    if (url.scheme != 'https' || (url.host != _appHost && url.host != 'www.$_appHost')) return null;
    if ((request.method ?? 'GET').toUpperCase() != 'GET') return null;
    final names = _names;
    if (names == null) return null;

    var path = Uri.decodeComponent(url.path);
    if (path.isEmpty || path == '/') path = '/index.html';
    var asset = 'assets/www$path';
    if (!names.contains(asset)) {
      final last = path.split('/').last;
      if (last.contains('.')) {
        return WebResourceResponse(contentType: 'text/plain', data: Uint8List(0), statusCode: 404, reasonPhrase: 'Not Found');
      }
      asset = 'assets/www/index.html';   // a screen of the single-page app
    }
    final bytes = (await rootBundle.load(asset)).buffer.asUint8List();
    final ext = asset.split('.').last.toLowerCase();
    final type = _types[ext] ?? 'application/octet-stream';
    final text = type.startsWith('text/') || type.contains('json') || type.contains('javascript');
    return WebResourceResponse(
      contentType: type,
      contentEncoding: text ? 'utf-8' : null,
      data: bytes,
      statusCode: 200,
      reasonPhrase: 'OK',
      headers: {'Cache-Control': asset.endsWith('index.html') ? 'no-cache' : 'max-age=31536000'},
    );
  }
}

// ── Where the app lets the page go ─────────────────────────────────────────────

bool _isOurs(String host) =>
    host == _appHost || host.endsWith('.$_appHost') || host == 'cashfree.com' || host.endsWith('.cashfree.com');

Future<void> _openOutside(Uri uri) async {
  try {
    await launchUrl(uri, mode: LaunchMode.externalApplication);
  } catch (_) {/* nothing can open it */}
}

/// Used by every window of the app.
Future<NavigationActionPolicy> _decide(NavigationAction action) async {
  final uri = action.request.url;
  if (uri == null) return NavigationActionPolicy.ALLOW;
  final scheme = uri.scheme;
  if (scheme == 'about' || scheme == 'blob' || scheme == 'data' || scheme == 'javascript') return NavigationActionPolicy.ALLOW;
  if (scheme == 'skovoupi') {
    // Sent by the script below when the checkout asks for one UPI app.
    final q = Uri.parse(uri.toString()).queryParameters;
    try {
      await _upi.invokeMethod('open', {'package': q['app'], 'link': q['link']});
    } catch (_) {/* that app could not be opened */}
    return NavigationActionPolicy.CANCEL;
  }
  if (scheme != 'http' && scheme != 'https') {
    // upi://, tel:, mailto:, intent: ... belong to other apps (UPI apps, phone, mail).
    await _openOutside(Uri.parse(uri.toString()));
    return NavigationActionPolicy.CANCEL;
  }
  if (_isOurs(uri.host) || !action.isForMainFrame) return NavigationActionPolicy.ALLOW;
  // A bank or payment page the site redirected to (no tap involved) stays in the
  // app so the payment can finish; a link the person tapped opens in the browser.
  if (action.isRedirect == true || action.hasGesture == false) return NavigationActionPolicy.ALLOW;
  await _openOutside(Uri.parse(uri.toString()));
  return NavigationActionPolicy.CANCEL;
}

InAppWebViewSettings _settings() => InAppWebViewSettings(
      useShouldInterceptRequest: true,
      // The checkout asks for a UPI app from inside a frame. Without this the
      // frame also tries to load the address itself and shows "Web page not
      // available". _decide still receives it and opens the app.
      regexToCancelSubFramesLoading: r'^(skovoupi|upi|tez|gpay|phonepe|paytmmp|credpay|bhim|intent):.*',
      javaScriptCanOpenWindowsAutomatically: true,
      supportMultipleWindows: true,
      mediaPlaybackRequiresUserGesture: false,
      mixedContentMode: MixedContentMode.MIXED_CONTENT_NEVER_ALLOW,
      allowFileAccess: false,
      allowContentAccess: true,
      isInspectable: kDebugMode,
      transparentBackground: false,
      supportZoom: false,
    );

class SkovoHome extends StatefulWidget {
  const SkovoHome({super.key});

  @override
  State<SkovoHome> createState() => _SkovoHomeState();
}

class _SkovoHomeState extends State<SkovoHome> {
  InAppWebViewController? _web;
  UnmodifiableListView<UserScript>? _scripts;
  bool _ready = false;
  DateTime? _lastBack;

  @override
  void initState() {
    super.initState();
    _prepare();
  }

  Future<void> _prepare() async {
    await BundledSite.load();
    final bridge = await rootBundle.loadString('assets/flutter-bridge.js');
    var apps = '[]';
    try {
      apps = await _upi.invokeMethod<String>('list') ?? '[]';
    } catch (_) {/* no list: the checkout shows the QR code only */}
    _scripts = UnmodifiableListView([
      // All frames: the checkout runs in a frame of its own.
      UserScript(source: _upiScript(apps), injectionTime: UserScriptInjectionTime.AT_DOCUMENT_START, forMainFrameOnly: false),
      UserScript(source: bridge, injectionTime: UserScriptInjectionTime.AT_DOCUMENT_START, forMainFrameOnly: true),
    ]);
    if (mounted) setState(() => _ready = true);
  }

  void _handlers(InAppWebViewController c) {
    c.addJavaScriptHandler(handlerName: 'share', callback: (args) async {
      final title = args.isNotEmpty ? '${args[0]}' : '';
      final text = args.length > 1 ? '${args[1]}' : '';
      await SharePlus.instance.share(ShareParams(text: text, subject: title.isEmpty ? null : title));
    });
    c.addJavaScriptHandler(handlerName: 'saveFile', callback: (args) async {
      final name = '${args[0]}', type = '${args[1]}', data = '${args[2]}';
      await _saveFile(name, type, data);
    });
    c.addJavaScriptHandler(handlerName: 'printPage', callback: (args) async {
      await c.printCurrentPage();
    });
    c.addJavaScriptHandler(handlerName: 'printDocument', callback: (args) async {
      final html = '${args[0]}';
      await Printing.layoutPdf(onLayout: (format) => Printing.convertHtml(format: format, html: html));
    });
  }

  Future<void> _saveFile(String name, String type, String base64Data) async {
    try {
      final saved = await _files.invokeMethod<bool>('saveToDownloads', {'name': name, 'type': type, 'base64': base64Data});
      if (saved == true) {
        _toast('Saved to Downloads: $name');
        return;
      }
    } catch (_) {
      _toast('Could not save the file.');
      return;
    }
    // Android 9 and older: hand the file to the share sheet.
    final dir = await getTemporaryDirectory();
    final safe = name.replaceAll(RegExp(r'[^A-Za-z0-9._ -]'), '_');
    final file = File('${dir.path}/${safe.isEmpty ? 'skovo-file' : safe}');
    await file.writeAsBytes(base64Decode(base64Data));
    await SharePlus.instance.share(ShareParams(files: [XFile(file.path, mimeType: type.isEmpty ? null : type)]));
  }

  void _toast(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message), duration: const Duration(seconds: 3)));
  }

  Future<bool> _onCreateWindow(InAppWebViewController c, CreateWindowAction action) async {
    final uri = action.request.url;
    // A real outside address (a document link, an application form) opens in the
    // browser. Anything else (a blank window, a payment page) opens in the app.
    if (uri != null && (uri.scheme == 'http' || uri.scheme == 'https') && !_isOurs(uri.host)) {
      await _openOutside(Uri.parse(uri.toString()));
      return true;
    }
    if (!mounted) return false;
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => PopupPage(windowId: action.windowId)));
    return true;
  }

  Future<void> _back() async {
    final c = _web;
    if (c != null && await c.canGoBack()) {
      await c.goBack();
      return;
    }
    final now = DateTime.now();
    if (_lastBack != null && now.difference(_lastBack!) < const Duration(seconds: 2)) {
      SystemNavigator.pop();
    } else {
      _lastBack = now;
      _toast('Press back again to exit');
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_ready) return const Scaffold(backgroundColor: _background);
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _back();
      },
      child: Scaffold(
        backgroundColor: _background,
        body: SafeArea(
          child: InAppWebView(
            initialUrlRequest: URLRequest(url: WebUri('https://$_appHost/')),
            initialSettings: _settings(),
            initialUserScripts: _scripts,
            onWebViewCreated: (c) {
              _web = c;
              _handlers(c);
            },
            shouldInterceptRequest: (c, request) => BundledSite.answer(request),
            shouldOverrideUrlLoading: (c, action) => _decide(action),
            onCreateWindow: _onCreateWindow,
            onPermissionRequest: (c, request) async =>
                PermissionResponse(resources: request.resources, action: PermissionResponseAction.DENY),
          ),
        ),
      ),
    );
  }
}

/// A second window the page opened (for example a payment page).
class PopupPage extends StatelessWidget {
  const PopupPage({super.key, required this.windowId});
  final int windowId;

  @override
  Widget build(BuildContext context) => Scaffold(
        backgroundColor: Colors.white,
        appBar: AppBar(
          backgroundColor: _background,
          leading: IconButton(icon: const Icon(Icons.close), onPressed: () => Navigator.of(context).maybePop()),
        ),
        body: SafeArea(
          child: InAppWebView(
            windowId: windowId,
            initialSettings: _settings(),
            shouldInterceptRequest: (c, request) => BundledSite.answer(request),
            shouldOverrideUrlLoading: (c, action) => _decide(action),
            onCloseWindow: (c) {
              if (context.mounted) Navigator.of(context).maybePop();
            },
          ),
        ),
      );
}
