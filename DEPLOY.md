# Deploy TradeDesk AI Pro (Render, free)

1. Render dashboard → New → Blueprint → connect GitHub repo
   `farisj123/tradedesk-ai-pro`. Render reads `render.yaml`
   (free web service, Python, start `python app.py`, health `/api/health`).
2. Set environment variables in Render (never commit values):
   - `ADMIN_EMAILS` — Faris's two admin emails, comma-separated
   - `BREVO_API_KEY` — copy from an existing project service
   - `BREVO_SENDER_EMAIL` — verified Brevo sender
   - `SECURE_COOKIES=1` and `PYTHON_VERSION=3.12.7` are already in `render.yaml`
3. Deploy, wait for the service to go live, then live-test as a user:
   homepage, logo header/footer/favicon, sign-up, sign-in,
   already-registered message, forgot-password code to the registered
   email, dashboard, classify & save a ticket, CSV report, privacy page,
   mobile width. Fix and retest before any LinkedIn showcase.
4. Presentation: `tradedesk-ai-pro-presentation.pptx` (8 slides, with logo
   branding) is kept with the project files; `PRESENTATION.md` is the
   outline in this repo.

Honest limits: demo on labelled synthetic sample data in licensed Kaggle
schemas; no live ITSM/ServiceNow integration; free Render SQLite can
reset on redeploy/restart. © 2026 Faris Ali Javed.
