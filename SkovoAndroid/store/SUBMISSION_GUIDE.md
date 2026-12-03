# Google Play submission: step by step

Nothing has been submitted. Do these in order. Menu names are from the current Play Console;
Google moves things around, so follow the names, not the positions.

## Before you open Play Console (blockers)
- [ ] Company details filled in (Admin → Support → Company) so `skovoai.com/privacy`, `/terms`, `/contact` show real details. (`INFORMATION_NEEDED.md` A)
- [ ] Privacy Policy page updated to `legal/privacy-policy.md` (after your lawyer reads it).
- [ ] Account deletion: in-app entry **and** public page live (C2).
- [ ] Payments decision made and, if needed, built (C1).
- [ ] Two reviewer accounts created and tested (D).
- [ ] Keystore backed up (F).

## 1. Create the developer account
1. Go to https://play.google.com/console and sign in with the Google account that will own SKOVO. Use one the business controls and turn on 2-step verification.
2. Pay the one-time US$25 fee.
3. Complete identity verification (and the D-U-N-S check for an organisation). This can take days.

## 2. Create the app
*All apps → Create app*
- App name: `SKOVO: Cohorts & Career Prep`
- Default language: English (India)
- App or game: **App**; Free or paid: **Free**
- Accept the declarations. The **package name** is already fixed in the build: `com.skovoai.app`.

## 3. Set up the store listing
*Grow users → Store presence → Main store listing*: paste text from `listing/listing.md`, upload
`assets/icon-512.png`, `assets/feature-graphic.png`, and the screenshots from `assets/screenshots/`.
*Store settings*: category Education, email, website.

## 4. App content (the long form)
*Policy and programs → App content*. Work through each card using `play-console/`:
privacy policy URL, ads (none), app access (`reviewer-instructions.md`), content rating
(`content-rating.md`), target audience, data safety (`data-safety.md`), government apps (no),
financial features (none), health (no), and the deletion URL.

## 5. Upload the app
1. *Test and release → Testing → Closed testing → Create track → Create new release*.
2. Choose **Play App Signing** when asked (recommended; keep it).
3. Upload `android/app/build/outputs/bundle/release/app-release.aab` (copy in `release/`).
4. Release name `1.0.0 (1)`; paste the release notes from the listing file; *Save → Review release → Start rollout*.
5. *Testers*: create an email list with your 12 testers, share the opt-in link they get, and ask each to install.

## 6. Closed test (personal accounts)
Keep **12 testers opted in for 14 days in a row**. If one leaves, the count restarts. Fix bugs
meanwhile; for each new upload raise `versionCode` in `android/app/build.gradle` and run `npm run build:aab`.

## 7. Apply for production
*Dashboard → Apply for production* (appears after the 14 days). Answer Google's short questions
about testing, then create a **Production** release with the same or a newer AAB, and send it
for review. Review commonly takes a few days, longer for a first app.

## 8. After launch
- Watch *Quality → Android vitals* and *Ratings and reviews*; reply to reviews.
- Every year Google raises the required Android target level (API 36 now, API 37 expected next). Rebuild before the deadline.
- Keep the Privacy Policy, Data safety form and the app consistent. Changing what you collect means changing both first.
