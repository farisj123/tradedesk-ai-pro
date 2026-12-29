# Deploy TradeDesk AI Pro (production)

1. **Database (do this first):** create a PostgreSQL database (Render
   Postgres, Neon or Supabase) and set `DATABASE_URL` on the web service.
   Without it the app falls back to SQLite, which free hosts wipe on
   redeploy — accounts and leads would be lost.
2. **Web service:** Render → New → Blueprint → connect
   `farisj123/tradedesk-ai-pro`. `render.yaml` installs `requirements.txt`,
   starts `python app.py`, health-checks `/api/health`.
3. **Environment keys** (Render dashboard, never commit values — see
   `.env.example`): `ADMIN_EMAILS`, `PUBLIC_BASE_URL`,
   `REQUIRE_EMAIL_VERIFICATION=1`, email keys (`BREVO_API_KEY` +
   `BREVO_SENDER_EMAIL`, or SMTP), and messaging keys when ready
   (`TWILIO_*` and/or `WHATSAPP_*`).
4. **Phone number:** buy a UK Twilio number. Set its voice webhook to
   `https://tradedesk-ai-pro.onrender.com/api/webhooks/twilio/voice` and
   messaging webhook to `.../api/webhooks/twilio/message`. In the app's
   Integrations section, save that number as your business number and turn
   on auto-reply. Forward your mobile's missed calls to the Twilio number,
   or publish the Twilio number as your business line.
5. **WhatsApp:** either enable WhatsApp on the Twilio number, or create a
   Meta WhatsApp Cloud app and set `WHATSAPP_TOKEN` +
   `WHATSAPP_PHONE_NUMBER_ID` (template approval may be needed for
   business-initiated messages outside the 24-hour window).
6. **Live-test as a user:** sign up, verify email code, sign in,
   already-registered message, forgot-password code, save a lead with your
   own phone, Send SMS/WhatsApp, call the business number and let it ring
   out, check the lead + auto-reply arrive, privacy page, mobile width.
   Fix and retest before any LinkedIn showcase.

Until the messaging keys and a phone number are configured, replies are
written and queued but cannot be sent — the app says so honestly
(`not_configured`) instead of pretending. © 2026 Faris Ali Javed.
