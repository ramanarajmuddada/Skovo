# SKOVO Android app: documentation

## What it is
The SKOVO website for **students and achievers**, packaged as an Android app with Capacitor 8.
It is the same code and the same backend as `skovoai.com`, apart from the differences listed
below. There is no separate mobile
codebase to keep in step: rebuilding the app picks up the latest web code. The admin and
super-admin portals (`skovoai.info`) are not in the app.

## Folder layout
```
SkovoAndroid/
  capacitor.config.json   app ID, name, hostname, splash settings
  package.json            scripts: build:web, build:apk, build:aab, icons, store:assets, doctor
  scripts/                build helpers (web bundle, Gradle, icons, store graphics, env check)
  mobile/mobile-bridge.js app-only behaviour (status-bar colour follows light/dark theme)
  resources/              icon and splash source images
  android/                the Android (Gradle) project
  www/                    built web bundle (generated, git-ignored)
  keystore/ + keystore.properties   upload signing key (git-ignored, back it up)
  store/                  everything needed for Google Play
  docs/                   this file and the test report
```
The web app lives in `../Skovo` and is only read. `scripts/build-web.mjs` runs its normal
production build (`vite build --mode web`) with the output redirected into `www/`.

## How the pieces fit
1. Web build → `www/` (the same bundle skovoai.com serves).
2. `cap sync` copies `www/` into `android/app/src/main/assets/public`.
3. Gradle builds an APK (testing) or a signed AAB (store).
4. At runtime Android's WebView serves the bundle from the app under `https://skovoai.com`.
   The backend already allows that origin, so there is no CORS change. API calls go to
   `https://api.skovoai.com/v1`.

## Differences from the website
- No landing page. The app opens on the Login screen; a signed-in student or achiever goes
  to their own portal. The student and achiever Login screens link to each other
  (`mobile/vite.app.config.mjs`, applied while building; the web app's files are not edited).
- Photo uploads offer the camera as well as the gallery; large camera photos are shrunk
  first (`UploadChromeClient.java`).
- Share opens Android's share sheet, and "Download my data" saves to Downloads
  (`mobile/mobile-bridge.js`, `MainActivity.java`).

## Configuration worth knowing
| Setting | Where | Value |
|---|---|---|
| Application ID | `capacitor.config.json`, `android/app/build.gradle` | `com.skovoai.app` (permanent) |
| Version | `android/app/build.gradle` | `versionCode 1`, `versionName 1.0.0` |
| Android versions | `android/variables.gradle` | min 24 (Android 7), target and compile 36 |
| Permissions | `AndroidManifest.xml` | INTERNET only; photos are taken by the phone's camera app |
| Backup | `AndroidManifest.xml` | `allowBackup=false` (tokens are kept in app storage) |
| API address | `../Skovo/.env.web` | `VITE_API_HOST=api.skovoai.com` |
| Navigation | `capacitor.config.json` | `*.cashfree.com` may load in the app; every other site opens in the phone's browser |

## Releasing a new version
1. `android/app/build.gradle`: raise `versionCode` by 1 (and `versionName` if you like).
2. `npm run build:aab`.
3. Upload `android/app/build/outputs/bundle/release/app-release.aab` in Play Console.

## Security notes
- Release builds are signed with the upload key; Google re-signs with its own key (Play App Signing).
- No secrets are in the app. The signing key and its password are git-ignored.
- Only HTTPS is allowed (`allowMixedContent=false`, no cleartext).

## Known limits
- Payments use Cashfree inside the web view. Google Play's billing rules may apply (see `store/play-console/declarations.md`).
- Push notifications are not set up; the web app's in-app notification list works.
- Printing, invoices and credit notes open Android's print screen (Save as PDF); see `mobile/mobile-bridge.js`.
- Tapping a `skovoai.com` link outside the app opens the browser (App Links need a file on the website).
- iOS is not built.

## Troubleshooting
| Symptom | Fix |
|---|---|
| `npm run doctor` shows MISSING | install the named tool (JDK 21, Android SDK 36); see `README.md` |
| Gradle out of memory | close other programs; the machine used here has 8 GB |
| Blank screen in the app | rebuild with `npm run build:apk`; check `www/index.html` exists |
| Upload rejected: version code already used | raise `versionCode` |
