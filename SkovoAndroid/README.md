# SKOVO Android app (`SkovoAndroid`)

The SKOVO web app for **students and achievers**, packaged as an Android app with
[Capacitor](https://capacitorjs.com). It is the same code and the same backend as
`skovoai.com`; the web app's folder (`../Skovo`) is read, never modified.

> This folder is called `SkovoAndroid` because Windows treats `Skovomobile` and the
> existing `SkovoMobile` (the old Expo prototype) as the same name. Rename it if you
> like; nothing depends on the folder name.

| | |
|---|---|
| App name | SKOVO |
| Application ID | `com.skovoai.app` (**cannot be changed after the first Play upload**) |
| Version | 1.0.0 (`versionCode` 1, in `android/app/build.gradle`) |
| Android | min 7.0 (API 24), target and compile **API 36** (Play's 2026 requirement) |
| Backend | `https://api.skovoai.com/v1`, set in the web app's `.env.web` |

## How it works

- `npm run build:web` runs the web app's own build (`vite build --mode web`, identical
  to `npm run build:web` there) and writes the result to `www/`. `mobile/mobile-bridge.js`
  (status-bar colours) is added to the built `index.html`.
- `capacitor.config.json` serves that bundle inside the app under the hostname
  `skovoai.com`. That is deliberate: the backend already allows that origin (no CORS
  change), copied/shared links (referrals, public profiles) read `https://skovoai.com/...`,
  and a payment that returns to `https://skovoai.com/...` lands back inside the app.
- Links to other sites (meeting links, document previews, mailto/tel) open in the
  phone's browser or app.
- The admin portal is not part of this app (it lives on `skovoai.info`).

## One-time setup on a computer

You need Node 22+, JDK 21 and the Android SDK (platform 36, build-tools 36.0.0).
This machine already has them in `C:\Users\<you>\skovo-android-tools` (the scripts look
there if `JAVA_HOME` / `ANDROID_HOME` are not set). Check with:

```
npm install
npm run doctor
```

The web app's packages must be installed too: `cd ../Skovo && npm ci --legacy-peer-deps`.

## Commands

| Command | What it does |
|---|---|
| `npm run build:apk` | debug APK for testing: `android/app/build/outputs/apk/debug/app-debug.apk` |
| `npm run build:aab` | signed release bundle for Google Play: `android/app/build/outputs/bundle/release/app-release.aab` |
| `npm run sync` | rebuild the web bundle and copy it into the Android project |
| `npm run open` | open the project in Android Studio |
| `npm run icons` | regenerate the icon and splash images from the web app's logo |
| `npm run doctor` | check the build environment |

After any change to the web app, run `npm run build:aab` again: it rebuilds the web bundle
first. Before every Play upload, **raise `versionCode`** in `android/app/build.gradle`.

## Signing key

The release bundle is signed with an *upload key* created for this project:

- `keystore/skovo-upload.jks` and `keystore.properties` (holds its password)
- both are git-ignored. **Back them up somewhere safe (not only on this computer).**
- In Play Console, enrol in **Play App Signing** (the default). Google then holds the real
  signing key and this one only proves uploads are yours, so a lost upload key can be reset.
  Without it, losing this key means you can never update the app.

SHA-256 fingerprint of the upload key (Play Console shows it too):
`D8:6C:43:B0:3D:25:4E:22:AC:DD:33:74:AB:30:57:31:9B:BB:4F:A5:ED:F5:4C:51:F9:95:00:01:0F:85:8B:B8`

## Publishing to Google Play

Everything for the store is in `store/`. Start with `store/INFORMATION_NEEDED.md`, then follow
`store/SUBMISSION_GUIDE.md`. More detail on how the app is built: `docs/APP_DOCUMENTATION.md`.
The app has not been published.
