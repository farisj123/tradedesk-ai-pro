# TradeDesk AI Pro — Android

Native Kotlin Android app for the real TradeDesk backend
(`https://tradedesk-ai-pro.onrender.com`). Package: `com.farisjaved.tradedesk`.
© 2026 Faris Ali Javed.

## What is built (v1.0.1)
- Signed start page and launcher logo with the FJ developer signature
  ("Developed by Faris Ali Javed"), shown on launch, in the header,
  on sign-in and in Settings
- Sign up with email verification, sign in, forgot/reset password
- Dashboard: lead totals, hot leads, booked/won, notifications
- Booking queue: hottest-first leads, lead detail, status New → Replied → Booked → Won/Lost
  (Won/Lost are terminal), send reply by SMS / WhatsApp / email through the backend
- Add missed-call lead: trade, channel, job, urgency, preferred time, customer
  contact with consent, score + reply preview before saving
- Tools: revenue-at-risk calculator (stores nothing), trades assistant
- Settings: business name/phone, auto-reply toggle, messaging configuration
  status, missed-call webhook API key create/rotate (shown once), privacy, sign out
- Security: HTTPS only (cleartext blocked), session cookie encrypted with an
  Android Keystore AES-GCM key, no backup of the session, R8 minify on release

Honest limits: real SMS/WhatsApp sending needs Twilio/Meta keys and a UK
number on the server, and durable accounts need `DATABASE_URL` Postgres.
Without them the backend returns `not_configured` and the app says so — no
fake sending.

## Build
Requires JDK 17 and Android SDK 35.
```
cd android
./gradlew testDebugUnitTest assembleDebug
```
Debug APK: `app/build/outputs/apk/debug/app-debug.apk`

Release (Play Store) needs a signed AAB:
```
./gradlew bundleRelease
```
Signing key, Play Console account and store listing are owner steps — see
`PLAY-STORE.md`. Never commit a keystore or its passwords.

## Architecture
- `MainActivity.kt` — native UI, signed start page, custom Material-style cards/buttons (auth, dashboard, leads, add, tools, settings)
- `Branding.kt` — developer signature constants (Faris Ali Javed, FJ monogram), unit-tested
- `ApiClient.kt` — HTTPS client (HttpURLConnection) for the TradeDesk REST API, session cookie handling
- `SessionStore.kt` — Keystore-encrypted session storage
- `Models.kt` — Lead model + lead rules (unit-tested in `LeadRulesTest.kt`)
- ITSM mapping: IT Planning (revenue calculator), Solution Delivery (add lead /
  auto-reply), IT Operations (booking queue), Security & Resilience (auth,
  consent, encrypted session), Continual Improvement (dashboard, assistant)

Verified 29 Dec 2026: unit tests 5/5 pass and a debug APK (725 KB, package
`com.farisjaved.tradedesk`, min SDK 26, target SDK 35) was compiled, dexed,
zipaligned and debug-signed. In this build environment Gradle plugin
downloads were blocked by the proxy, so the APK was packaged with the same
Android SDK tools Gradle uses (aapt2, kotlinc, d8, apksigner); the Gradle
project itself is standard and builds in Android Studio. Not yet installed
on a physical phone or uploaded to Google Play.
