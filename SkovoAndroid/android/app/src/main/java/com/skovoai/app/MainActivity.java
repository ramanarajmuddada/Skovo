package com.skovoai.app;

import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import androidx.annotation.NonNull;
import com.getcapacitor.BridgeActivity;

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
