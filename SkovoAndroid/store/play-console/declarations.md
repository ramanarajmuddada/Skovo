# App content declarations and other Play Console answers

Play Console → *Policy and programs → App content*. Suggested answers, with the reason.
Anything marked **Your call** is a decision for you.

| Declaration | Suggested answer | Why |
|---|---|---|
| Privacy policy | `https://skovoai.com/privacy` (after the company details are filled in) | Required for every app |
| Ads | **No ads** | The app has none |
| App access | **All or some functionality is restricted** → provide the test accounts in `reviewer-instructions.md` | Most of the app needs sign-in |
| Content rating | Fill the questionnaire; expected result is a low rating (see `content-rating.md`) | Required |
| Target audience | **13-15, 16-17 and 18 and over** (**Your call**; see note) | Students are 14+, under-14 accounts are blocked |
| News app | No | |
| COVID-19 contact tracing / status | No | |
| Data safety | See `data-safety.md` | |
| Government apps | No | |
| Financial features | **None / not a financial services app**. The app takes payments for classes; it does not offer loans, banking, trading or insurance. | Confirm with your lawyer |
| Health apps | No | |
| Advertising ID | **No** (the app does not use it) | |
| Account deletion | In-app request path **and** web URL (see `../README.md`) | Required when users can create accounts |
| App category | Education | |
| Contains user-generated content | Yes: community chat, reviews, achiever profiles. Say that you have reporting and moderation (the platform has a Moderation area and reported messages are reviewed). | Play's UGC policy |
| Countries | India (add more only if you have thought about local law) | |
| Price | Free (in-app purchases are decided separately; see payments below) | |

## Target audience note
Choosing any age under 13 triggers Google's Families rules. The platform blocks under-14
accounts, so the youngest honest choice is **13-15**. Under-18 audiences mean Google
expects age-appropriate content and strong consent handling, which you already have
(parent consent for 14-17).

## Payments decision (the biggest approval risk)
Google requires **Google Play's billing system** for payments for digital goods and
services used in the app, with narrow exemptions. In SKOVO:
- **SKOVO Pro** (membership): digital, very likely needs Play billing.
- **1-on-1 sessions:** live person-to-person service. Google lists one-to-one paid online
  classes as exempt.
- **Cohorts and courses:** live group classes and recorded material. The exemption is not clear for these.
- **Achiever payouts:** money paid to people, not a purchase.
- **India:** Google also allows an alternative billing system alongside Play billing; enrolment and reporting rules apply.

Options, from least to most work:
1. **Hide purchase of Pro (and any ambiguous item) in the Android app**; buy on the website. Needs web changes (hide behind app detection) and a careful look at Google's "steering" rules.
2. **Offer Google Play billing for Pro** (needs a billing plugin, Play subscription products and backend verification).
3. **Join India alternative billing.**
This must be settled **before** you submit, because a rejection for payments can mean a
removed app or a suspended account. I have not changed any payment behaviour.

## Closed testing requirement
If the Play account is a **personal** account created after 13 Nov 2023, run a closed test
with **at least 12 testers opted in for 14 days** before you can apply for production.
