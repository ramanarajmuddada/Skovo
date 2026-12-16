package com.skovoai.app;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.webkit.JavascriptInterface;
import java.util.Arrays;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Cashfree's checkout offers PhonePe, Google Pay and other UPI apps inside a
 * WebView only when the app provides window.Android with these two methods.
 * Every page in the WebView can call them, so both accept UPI addresses only.
 */
class UpiApps {

    private static final List<String> SCHEMES =
        Arrays.asList("upi", "tez", "gpay", "phonepe", "paytmmp", "credpay", "bhim");

    private final Activity activity;

    UpiApps(Activity activity) {
        this.activity = activity;
    }

    private static Intent view(String link) {
        if (link == null) return null;
        Uri uri = Uri.parse(link);
        return SCHEMES.contains(uri.getScheme()) ? new Intent(Intent.ACTION_VIEW, uri) : null;
    }

    @JavascriptInterface
    public String getAppList(String link) {
        JSONArray apps = new JSONArray();
        Intent intent = view(link);
        if (intent == null) return apps.toString();
        PackageManager pm = activity.getPackageManager();
        for (ResolveInfo info : pm.queryIntentActivities(intent, 0)) {
            try {
                apps.put(new JSONObject()
                    .put("appName", info.loadLabel(pm).toString())
                    .put("appPackage", info.activityInfo.packageName));
            } catch (Exception ignored) {
                // leave this one out
            }
        }
        return apps.toString();
    }

    @JavascriptInterface
    public boolean openApp(String appPackage, String link) {
        Intent intent = view(link);
        if (intent == null) return false;
        intent.setPackage(appPackage);
        try {
            activity.startActivity(intent);
            return true;
        } catch (Exception e) {
            return false;
        }
    }
}
