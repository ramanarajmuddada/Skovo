# Data safety form: answers to enter

Play Console → *App content → Data safety*. Google compares your answers with what the app
really does, and with your privacy policy, so they must match. Prepared from the code on
2 Dec 2026. **You are responsible for the final answers: check each against your current practice.**

## Section 1: Overview questions
| Question | Answer |
|---|---|
| Does your app collect or share any required user data types? | **Yes** |
| Is all of the user data collected by your app encrypted in transit? | **Yes** (HTTPS only) |
| Do you provide a way for users to request that their data be deleted? | **Yes**. Needs the in-app request path and the web page (see `../README.md`, blockers). |
| Independent security review (optional badge) | No |

## Section 2: Data types
"Shared" below means sent to a third party that uses it for its own purposes. Service
providers that only process data for us (hosting, email, payment processing on our behalf)
are generally not counted as sharing under Google's definition; confirm with your lawyer.

| Google category → type | Collected | Shared | Optional? | Purposes |
|---|---|---|---|---|
| Personal info → **Name** | Yes | No | Required | App functionality, Account management |
| Personal info → **Email address** | Yes | No | Required | App functionality, Account management, Communications |
| Personal info → **Phone number** | Yes | No | Optional (needed to pay) | App functionality, Communications |
| Personal info → **User IDs** | Yes | No | Required | App functionality, Account management |
| Personal info → **Other info** (date of birth, gender, education details, state/city) | Yes | No | Required for achievers; DOB for students | App functionality, Personalisation, Fraud prevention |
| Financial info → **Purchase history** (orders, wallet) | Yes | No | Required to pay | App functionality, Account management |
| Financial info → **Other financial info** (achiever bank account or UPI ID) | Yes (achievers) | No | Required to be paid | App functionality |
| Photos and videos → **Photos** (profile photo, selfie) | Yes | No | Optional for students; required selfie for achievers | App functionality, Fraud prevention |
| Files and docs → **Files and docs** (government ID, certificates, vault uploads) | Yes | No | Required for achievers; optional for students | App functionality, Fraud prevention |
| Messages → **Other in-app messages** (community chat, support) | Yes | No | Optional | App functionality |
| App activity → **App interactions** (cohorts, tasks, scores) | Yes | No | Required | App functionality, Personalisation, Analytics (own use) |
| App info and performance → **Crash logs / Diagnostics** | Yes | No | Required | App functionality, Fraud prevention |
| Device or other IDs | No | | | (IP address is logged server-side; list it under Diagnostics if your lawyer prefers) |
| Location (approximate or precise) | **No** | | | State and city are typed or picked by the user |
| Contacts, Calendar, Health, Audio, Web browsing | **No** | | | |

Answers to the per-type follow-ups: data is **not** processed ephemerally; users cannot
turn off collection of required types except by not using the feature.

## Section 3: Facts to keep consistent
- No advertising, no ad SDKs, no data sold.
- Payment details are entered with Cashfree (card, UPI, bank), and we store only the order result.
- Third-party services: Cashfree Payments (payments, payouts), ZeptoMail by Zoho (email), Amazon Web Services Mumbai (hosting, storage).
- The app has no analytics or crash-reporting SDK. If you add one later (Firebase, Sentry), update this form first.
- Camera: no permission requested; the phone's camera app takes a photo the user chooses to upload.
