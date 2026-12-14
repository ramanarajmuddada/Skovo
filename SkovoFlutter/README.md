# SKOVO Flutter app (Android)

A Flutter app for students and achievers. App id `com.skovoai.skovo`, so it installs
next to the other SKOVO Android app instead of replacing it.

## How it works

The screens are the website's own, bundled inside the app (`assets/www`) and shown in a
WebView at `https://skovoai.com`. Flutter provides what the phone needs around them
(`lib/main.dart`): back button, file and camera chooser, share, saving files, printing,
and payment pages that stay inside the app. The app talks to `api.skovoai.com` only and
holds no database credentials.

The screens are **not** rewritten as native Flutter widgets. They can be replaced one at
a time later.

## Build

1. After any website change: `node tool/update_web.mjs`
2. `flutter build apk --release`
3. APK: `build/app/outputs/flutter-apk/app-release.apk`

Release signing reads `../SkovoAndroid/keystore.properties` (never commit it). Without
that file the build is signed with a debug key.

## Tools on this PC

Flutter, the Android SDK and JDK 21 are in the `skovo-android-tools` folder
in your user folder.

`flutter_inappwebview` is pinned to 6.2.0-beta.3: the stable 6.1.5 does not build with
the current Android build tools.
