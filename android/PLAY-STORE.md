# TradeDesk AI Pro — Google Play release plan

Android apps go to **Google Play** (the App Store is Apple/iOS). Owner steps
that only Faris can do are marked 👤.

## Before upload
- [ ] Backend durable: `DATABASE_URL` Postgres set on Render, `SECURE_COOKIES=1`,
      `REQUIRE_EMAIL_VERIFICATION=1`, Brevo email working end to end
- [ ] Twilio UK number + SMS/WhatsApp keys configured, one real send proved
- [ ] 👤 Google Play Console developer account (one-time $25 fee, identity check)
- [ ] 👤 Create upload keystore, store it + passwords in a password manager,
      enrol in Play App Signing. Never commit the keystore to GitHub
- [ ] Build signed AAB: `./gradlew bundleRelease`
- [ ] Verify current Play target-API requirement at submission time and bump
      `targetSdk` if Play asks (this build targets API 35)

## Store listing
- App name: TradeDesk AI Pro
- Short description: Never lose a job to a missed call — scored leads and a booking queue for UK trades.
- Category: Business. Tags: trades, lead management, booking
- Screenshots: dashboard, booking queue, add lead, lead detail (phone, 1080×2400)
- Feature graphic 1024×500 from the TradeDesk logo; icon 512×512
- Privacy policy URL: https://tradedesk-ai-pro.onrender.com/privacy
- Data safety form: account email/name, customer contact entered by the
  business with consent, messages sent via Twilio/Meta/Brevo processors;
  data encrypted in transit; deletion on request
- Content rating questionnaire; target audience 18+ (business tool)
- Test account for reviewers: create a real account and put its login in the
  Play review notes (never a seeded/demo account in production)

## Rollout
1. Internal testing track → Faris + pilot trades firms
2. Closed testing with 5–10 UK trades pilots, fix feedback
3. Production staged rollout 20% → 50% → 100%, watch crashes (Play vitals)

## Roadmap after v1
- Push notifications for hot leads (FCM) + notification permission flow
- Offline queue with Room cache and retry
- Call-log missed-call detection with explicit permission (Play policy review)
- Calendar sync, quote/invoice follow-up, reviews, team/multi-branch
- iOS app next (SwiftUI) reusing the same backend API, then App Store
