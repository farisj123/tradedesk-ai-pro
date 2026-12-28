# TradeDesk AI Pro — Never Lose a Job to a Missed Call

<p><img src="static/logo.svg" alt="TradeDesk AI Pro logo" width="96" height="96"></p>

© 2026 Faris Ali Javed. All rights reserved.

UK trades problem: on site, phone ringing, customer rings the next number
instead of leaving voicemail. TradeDesk AI Pro is the solution — instant
auto-reply draft, AI lead scoring (0-100, hottest-first), booking queue
(New/Replied/Booked/Won/Lost), missed-call revenue calculator, trades
chatbot (gas emergency guidance), plus ITSM analytics structured around
the five IT management activities on licensed Kaggle schemas.
Simulated demo: no real calls, SMS or WhatsApp messages are sent.

## Kaggle datasets (licensed)
Designed around licensed Kaggle schemas — see `data/README.md`:
- Customer IT Support - Ticket Dataset (Tobias Bueck) — CC BY 4.0, attribution kept
- ITSM Dataset — CC0: Public Domain
- Incident Response Log (ServiceNow) — CC0: Public Domain

Bundled rows are original synthetic sample data in those schemas, labelled
sample. No Kaggle rows, real customers or personal data are included.
Download the full licensed datasets from Kaggle with your own account to retrain.

## Features
- Professional mobile-first UI structured around the five IT management
  activities: IT Planning, Solution Delivery, IT Operations,
  Security & Resilience and Continual Improvement — each lane shows its
  flow steps, outcome (alignment / delivery / support / readiness / value)
  and where that activity lives in TradeDesk
- Dashboard: KPIs, category/queue/priority/channel bars, trend, forecast, top SLA risks
- Human-readable classify results (confidence tiles, SLA risk meter, reasons,
  next steps) and report summaries — no raw JSON in the interface
- Classify & save tickets; status flow New → Triaged → In Progress → Resolved/Closed
- Reports: signed-in JSON report and CSV download; chatbot (never asks for passwords)
- Auth: sign-up/sign-in/forgot/reset, already-registered guard, demo accounts labelled
- Privacy/security: PBKDF2 passwords, hashed reset codes, HttpOnly SameSite cookies,
  CSP/security headers, sensitive data rejected and not stored, creator/admin-only
  tickets, admin-only audit, aggregate-only public stats, text scored locally,
  Brevo email to the registered user only (demo addresses skipped), `/privacy` page
- Professional logo in header, footer, favicon, Apple touch icon, PWA manifest and README

## Demo accounts (labelled demo data)
- Demo analyst: demo@tradedeskai.app / DemoUser2026!
- Demo admin: admin@tradedeskai.app / DemoAdmin2026!

## Run
`python app.py` (stdlib only). Env: `ADMIN_EMAILS`, `BREVO_API_KEY`,
`BREVO_SENDER_EMAIL`, `SECURE_COOKIES=1`, `PORT`.
Tests: `python -m unittest discover -s tests`

## Honest limits
Demo on labelled synthetic sample data; model metrics are sample hold-out
figures, not production accuracy. No live ITSM/ServiceNow integration.
Free Render SQLite data can reset on redeploy/restart.
