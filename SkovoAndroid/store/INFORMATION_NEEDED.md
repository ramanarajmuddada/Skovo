# What I need from you

Everything else is prepared. These items can only come from you. Send them in chat (but
**never passwords for your Google account or the signing key**; those stay with you).

## A. Company details (for the Privacy Policy, Terms and Play listing)
The website already shows these on its legal pages, read live from **Admin → Support → Company**.
At the moment they still hold placeholders ("to be confirmed"). Google and Cashfree both read these pages.

| # | Item | Example |
|---|---|---|
| A1 | Registered legal name of the business | Skovo Technologies Private Limited |
| A2 | Registered office address | street, city, state, PIN |
| A3 | Public support phone number | +91 ... |
| A4 | Grievance Officer: name, email, phone, address | required for an Indian consumer app |
| A5 | City whose courts apply to disputes | Hyderabad |
| A6 | Support hours | Mon-Sat 10:00-18:00 IST |
| A7 | How long you keep payment and tax records | e.g. 8 years |
| A8 | How fast you will delete an account | e.g. within 30 days |

## B. Google Play developer account
| # | Item |
|---|---|
| B1 | Do you already have a Play Console account? Personal or Organisation? |
| B2 | If new: organisation accounts need a **D-U-N-S number** (free from Dun & Bradstreet, can take weeks). Personal accounts need government ID verification. |
| B3 | Developer name to show on the store (usually the business name) |
| B4 | Public developer email, and phone if you want one shown |
| B5 | A Google payments profile (needed if you will take payments through Google) |
| B6 | For a **personal** account: **12 testers** with Gmail addresses who stay opted in for 14 days |

## C. Decisions only you can make
| # | Decision | My recommendation |
|---|---|---|
| C1 | **Payments in the app** (see `play-console/declarations.md`): Pro and group cohorts may need Google Play billing | Hide Pro purchase in the app for now and sell it on the website, or add Play billing. Ask Google's policy team or your lawyer if unsure |
| C2 | **Account deletion**: in v1 the "Delete my account" button is hidden, so Google's requirement is not met yet | Add a visible "Delete my account" entry that opens a support request, plus the public deletion page |
| C3 | Target audience ages | 13-15, 16-17, 18+ |
| C4 | App name and descriptions in `listing/listing.md` | approve or edit |
| C5 | Feature graphic and screenshots | approve or send replacements |

## D. Test accounts for Google's reviewers
One **student** and one **verified achiever** that work on the live site (details in
`play-console/reviewer-instructions.md`). Give me the plan: I can create them, with your say-so.

## E. Permission for changes to the website
These touch the live web app, which I have left alone so far. Say yes to each one you want:
1. Update the Privacy Policy and Terms pages to the versions in `legal/`.
2. Add the `/delete-account` page.
3. Show "Delete my account" in the Profile and Help & support screens.
4. Hide or change purchases inside the Android app (after C1).

## F. Keys
Confirm you have **backed up** `keystore/skovo-upload.jks` and `keystore.properties` somewhere
safe (not only on this computer). Google can reset a lost *upload* key, but only if you enrol
in Play App Signing when you create the app (you will be asked; accept).
