package com.skovoai.app;

import android.content.ContentValues;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.print.PrintAttributes;
import android.print.PrintManager;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.core.content.FileProvider;
import com.getcapacitor.BridgeActivity;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;

/**
 * On Android 15+ the app is drawn edge to edge. The page does not ask for
 * viewport-fit=cover (see scripts/build-web.mjs), so Capacitor's SystemBars
 * pads the WebView's parent by the status bar and the bottom navigation bar,
 * and nothing sits under them. Those two padded bands show this view's
 * background, which mobile-bridge.js keeps in the colours of the page's own
 * top and bottom edges. Android 14 and older are not edge to edge: no bands.
 */
public class MainActivity extends BridgeActivity {

    private final BandsDrawable bands = new BandsDrawable();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        WebView web = getBridge().getWebView();
        View parent = (View) web.getParent();
        parent.setBackground(bands);
        web.addJavascriptInterface(new Bars(), "SkovoBars");
        web.addJavascriptInterface(new Printing(), "SkovoPrint");
        web.addJavascriptInterface(new Sharing(), "SkovoShare");
        web.addJavascriptInterface(new Saving(), "SkovoFiles");
        web.addJavascriptInterface(new UpiApps(this), "Android");
        web.setWebChromeClient(new UploadChromeClient(getBridge()));
    }

    /** The page being printed; held so it survives until Android has read it. */
    private WebView printPage;

    /**
     * A WebView has no print dialog and no second window, so mobile-bridge.js
     * sends both here. Android's print screen offers "Save as PDF".
     */
    private class Printing {
        /** window.print(): the screen the user is on. */
        @JavascriptInterface
        public void page() {
            runOnUiThread(() -> print(getBridge().getWebView()));
        }

        /** An invoice or credit note the web app opens in a new window. */
        @JavascriptInterface
        public void document(String html) {
            runOnUiThread(() -> {
                printPage = new WebView(MainActivity.this);   // scripts stay off
                printPage.setWebViewClient(new WebViewClient() {
                    @Override
                    public void onPageFinished(WebView view, String url) {
                        print(view);
                    }
                });
                printPage.loadDataWithBaseURL("https://skovoai.com/", html, "text/html", "utf-8", null);
            });
        }
    }

    private void print(WebView view) {
        PrintManager manager = (PrintManager) getSystemService(PRINT_SERVICE);
        manager.print("SKOVO", view.createPrintDocumentAdapter("SKOVO"), new PrintAttributes.Builder().build());
    }

    /** navigator.share, which a WebView does not have: Android's share sheet. */
    private class Sharing {
        @JavascriptInterface
        public void text(String title, String text) {
            runOnUiThread(() -> {
                Intent send = new Intent(Intent.ACTION_SEND);
                send.setType("text/plain");
                send.putExtra(Intent.EXTRA_SUBJECT, title);
                send.putExtra(Intent.EXTRA_TEXT, text);
                startActivity(Intent.createChooser(send, title.isEmpty() ? null : title));
            });
        }
    }

    /**
     * A file the page builds itself ("Download my data"). A WebView cannot
     * download it, so mobile-bridge.js hands the bytes over. Android 10+ puts it
     * in Downloads; older versions offer the share sheet, which needs no storage
     * permission.
     */
    private class Saving {
        @JavascriptInterface
        public void save(String name, String type, String base64) {
            try {
                String safe = name.replaceAll("[^A-Za-z0-9._ -]", "_");
                if (safe.isEmpty()) safe = "skovo-file";
                String mime = type.isEmpty() ? "application/octet-stream" : type;
                byte[] bytes = Base64.decode(base64, Base64.DEFAULT);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    ContentValues row = new ContentValues();
                    row.put(MediaStore.Downloads.DISPLAY_NAME, safe);
                    row.put(MediaStore.Downloads.MIME_TYPE, mime);
                    Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, row);
                    try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                        out.write(bytes);
                    }
                    toast("Saved to Downloads: " + safe);
                } else {
                    File file = new File(getCacheDir(), safe);
                    try (OutputStream out = new FileOutputStream(file)) {
                        out.write(bytes);
                    }
                    Uri uri = FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".fileprovider", file);
                    Intent send = new Intent(Intent.ACTION_SEND);
                    send.setType(mime);
                    send.putExtra(Intent.EXTRA_STREAM, uri);
                    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    runOnUiThread(() -> startActivity(Intent.createChooser(send, null)));
                }
            } catch (Exception e) {
                toast("Could not save the file.");
            }
        }
    }

    private void toast(String message) {
        runOnUiThread(() -> Toast.makeText(this, message, Toast.LENGTH_LONG).show());
    }

    /** Called from mobile-bridge.js: setColors("#0f172a", "#ffffff"). */
    private class Bars {
        @JavascriptInterface
        public void setColors(String top, String bottom) {
            final int t = parse(top), b = parse(bottom);
            runOnUiThread(() -> bands.set(t, b));
        }
    }

    private static int parse(String hex) {
        try {
            return Color.parseColor(hex);
        } catch (Exception e) {
            return Color.parseColor("#020617");
        }
    }

    /** Top half one colour, bottom half another. Only the padded edges show. */
    private static class BandsDrawable extends Drawable {
        private final Paint top = new Paint();
        private final Paint bottom = new Paint();

        BandsDrawable() {
            top.setColor(Color.parseColor("#020617"));
            bottom.setColor(Color.parseColor("#020617"));
        }

        void set(int t, int b) {
            if (top.getColor() == t && bottom.getColor() == b) return;
            top.setColor(t);
            bottom.setColor(b);
            invalidateSelf();
        }

        @Override
        public void draw(@NonNull Canvas c) {
            Rect r = getBounds();
            int mid = r.top + r.height() / 2;
            c.drawRect(r.left, r.top, r.right, mid, top);
            c.drawRect(r.left, mid, r.right, r.bottom, bottom);
        }

        @Override
        public void setAlpha(int alpha) {}

        @Override
        public void setColorFilter(ColorFilter cf) {}

        @Override
        public int getOpacity() {
            return PixelFormat.OPAQUE;
        }
    }
}
