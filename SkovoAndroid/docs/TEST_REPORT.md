# Test report: SKOVO Android app 1.0.0 (versionCode 1)

Date: 2 Dec 2026. Built from the web app commit `0727a10`. Final release AAB rebuilt after the emulator test (2 Dec 2026, 12:02).

## Builds

| Build | Result |
|---|---|
| Web bundle (same as skovoai.com) | built; main file `index-DX9XWqxs.js` is identical to the website build |
| Debug APK (`release/skovo-1.0.0-debug-test.apk`, 7.9 MB) | built |
| **Release AAB** (`release/skovo-1.0.0-versioncode1.aab`, 5.8 MB, SHA-256 in `release/SHA256.txt`) | built and signed with the upload key; fingerprint matches |

## Checks on the packaged app

| Check | Result |
|---|---|
| Application ID, name, version | `com.skovoai.app`, SKOVO, 1.0.0 (1) |
| Target / compile SDK | 36 (Android 16), min 24 (Android 7). Meets Google's 2026 target-level rule |
| Permissions | INTERNET and CAMERA only (camera optional) |
| Native libraries | none, so Google's 16 KB page-size rule does not apply |
| Backup | disabled, so sign-in tokens are not copied to cloud backup |
| Signature | `CN=SKOVO`, SHA-256 `D8:6C:43:B0:...:85:8B:B8` |
| Web bundle inside the APK | present, with `mobile-bridge.js` added |
| Existing web app and old `SkovoMobile` folder | unchanged (git shows no changes there) |

## Screens (phone-sized browser, app bundle served as `https://skovoai.com`)

All 11 routes tried rendered with no script errors and no sideways scrolling:
home, student login and sign-up, achiever login and sign-up, Terms, Privacy, Refund, Pricing, Contact, and an admin route.
With a demo backend (fake data, discarded afterwards), the student welcome questions, the achiever dashboard, My Cohorts, Availability and Earnings also loaded without errors.

## Android emulator (Android 16, API 36, x86_64, 1.5 GB RAM)

The debug APK was installed and run with the app's WebView controlled remotely. Only public
pages and read-only requests were used; no account was created.

| Check | Result |
|---|---|
| App installs and launches | pass |
| Runs as a native Android app, served from `https://skovoai.com` | pass |
| Home page renders with live data from `api.skovoai.com` | pass (confirmed on screen; the automated text check ran too early on the slow emulator) |
| Reaches `api.skovoai.com` from the app (CORS allowed) | pass |
| Student sign-in screen, achiever sign-in screen, Privacy Policy | pass |
| Android back button returns to the previous screen | pass |
| Unknown address shows the "not found" page | pass |
| On-screen keyboard opens when a field is tapped | pass |
| Script errors during the session | none |

**Bug found and fixed:** a white band appeared behind the status bar and bottom bar on phones
whose WebView is older than version 140 (the emulator has 133), hiding the clock. The window
background is now the app's dark colour. The final release AAB includes the fix.

The emulator itself showed "System UI isn't responding" and a few app-not-responding notices
while starting. This computer has 8 GB of memory and was nearly full, and the emulator uses
software graphics, so this is judged to be the test setup rather than the app, but it was not
proven. A test on a real phone is still worth doing.

## Not tested, and why

| Not tested | Reason |
|---|---|
| Real sign-in, payments (Cashfree), camera upload, push | needs real accounts and a phone; no real money or data was used |
| Opening meeting links and `mailto:` from inside the app | depends on the device |
| Light-theme appearance of the system bars | the bars stay dark on old WebViews |
| A real phone | none available here |
