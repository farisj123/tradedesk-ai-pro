# TradeDesk AI Pro — Never Lose a Job to a Missed Call

<p><img src="static/logo.svg" alt="TradeDesk AI Pro logo" width="96" height="96"></p>

© 2026 Faris Ali Javed. All rights reserved.

UK trades problem: on site, phone ringing, customer rings the next number
instead of leaving voicemail. TradeDesk AI Pro is the solution — missed
calls and messages become scored leads, the reply is sent by SMS, WhatsApp
or email, and jobs are booked hottest-first (New/Replied/Booked/Won/Lost),
with a revenue calculator, trades assistant, and ITSM analytics structured
around the five IT management activities.

## Production backend
- **Auth** — sign-up with email verification code, sign-in, forgot/reset,
  already-registered guard, PBKDF2 passwords (10+ characters), hashed
  revocable sessions, login/reset rate limits. No seeded accounts.
- **Database** — PostgreSQL when `DATABASE_URL` is set (psycopg), SQLite
  at `DATABASE_PATH` for local development. Schema migrates automatically;
  accounts from earlier versions keep working.
- **Email** — Brevo (`BREVO_API_KEY`, `BREVO_SENDER_EMAIL`) or SMTP
  (`SMTP_HOST`, `SMTP_FROM`, …) for verification, reset codes and lead alerts.
- **SMS / WhatsApp** — Twilio (`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`,
  `TWILIO_FROM_NUMBER`, `TWILIO_WHATSAPP_FROM`) or Meta WhatsApp Cloud API
  (`WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`). Sends return
  `not_configured` until keys are set — nothing is faked.
- **Webhooks** — `POST /api/webhooks/missed-call` with a per-business
  `X-TradeDesk-Key` (create it in Integrations), plus Twilio voice/message
  webhooks at `/api/webhooks/twilio/voice` and `/api/webhooks/twilio/message`
  (signature-validated, routed by your business number). With auto-reply on,
  the customer gets the reply immediately.
- **Privacy/security** — customer contact stored only with consent,
  owner/admin-only leads and tickets, admin-only audit, aggregate-only
  public stats, bank/password/code rejection, CSP/security headers,
  text scored locally, `/privacy` page.

See `.env.example` for every key and `DEPLOY.md` for go-live steps.

## Kaggle datasets (licensed)
Classifier design follows licensed Kaggle schemas — see `data/README.md`:
- Customer IT Support - Ticket Dataset (Tobias Bueck) — CC BY 4.0, attribution kept
- ITSM Dataset — CC0: Public Domain
- Incident Response Log (ServiceNow) — CC0: Public Domain

## Run
`pip install -r requirements.txt && python app.py`
Tests: `python -m unittest discover -s tests`
