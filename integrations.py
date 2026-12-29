"""TradeDesk AI Pro outbound integrations.

Copyright (c) 2026 Faris Ali Javed. All rights reserved.
Real sending happens only when the operator configures provider keys in
environment variables (never in code). Without keys every send returns
"not_configured" and nothing is faked.

Providers:
- Email: Brevo (BREVO_API_KEY + BREVO_SENDER_EMAIL) or SMTP
  (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM).
- SMS: Twilio (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER).
- WhatsApp: Twilio (TWILIO_WHATSAPP_FROM) or Meta WhatsApp Cloud API
  (WHATSAPP_TOKEN + WHATSAPP_PHONE_NUMBER_ID).
"""
import base64, hashlib, hmac, json, os, re, smtplib, urllib.parse, urllib.request
from email.message import EmailMessage

APP = "TradeDesk AI Pro"
RESERVED = {"example.com", "example.net", "example.org"}
PHONE_RE = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_phone(raw):
    """Normalise a UK/international number to E.164, or return ''."""
    p = re.sub(r"[\s\-()]", "", (raw or "").strip())
    if p.startswith("00"):
        p = "+" + p[2:]
    elif p.startswith("0"):
        p = "+44" + p[1:]
    elif p and not p.startswith("+"):
        p = "+" + p
    return p if PHONE_RE.match(p) else ""


def _env(*names):
    return all(os.environ.get(n) for n in names)


def integration_status():
    """Configured-or-not booleans only; never returns secret values."""
    return {
        "email": _env("BREVO_API_KEY", "BREVO_SENDER_EMAIL") or _env("SMTP_HOST", "SMTP_FROM"),
        "sms": _env("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER"),
        "whatsapp": (_env("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM")
                     or _env("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID")),
        "database": "postgres" if os.environ.get("DATABASE_URL") else "sqlite",
    }


def send_email(to, subject, body):
    """Returns 'sent', 'not_configured', 'skipped' or 'failed'."""
    addr = (to or "").strip().lower()
    domain = addr.rsplit("@", 1)[-1] if "@" in addr else ""
    if domain in RESERVED or domain.endswith((".example", ".invalid", ".test", ".local")):
        return "skipped"
    key, sender = os.environ.get("BREVO_API_KEY"), os.environ.get("BREVO_SENDER_EMAIL")
    if key and sender:
        try:
            req = urllib.request.Request(
                "https://api.brevo.com/v3/smtp/email",
                data=json.dumps({"sender": {"email": sender, "name": APP},
                                 "to": [{"email": addr}], "subject": subject,
                                 "textContent": body}).encode(),
                headers={"api-key": key, "Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=15)
            return "sent"
        except Exception:
            return "failed"
    if _env("SMTP_HOST", "SMTP_FROM"):
        try:
            msg = EmailMessage()
            msg["From"] = os.environ["SMTP_FROM"]; msg["To"] = addr
            msg["Subject"] = subject; msg.set_content(body)
            port = int(os.environ.get("SMTP_PORT", "587"))
            with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=15) as s:
                s.starttls()
                if os.environ.get("SMTP_USER"):
                    s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
                s.send_message(msg)
            return "sent"
        except Exception:
            return "failed"
    return "not_configured"


def _twilio_send(to, body, whatsapp=False):
    if not _env("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN"):
        return "not_configured"
    sender = os.environ.get("TWILIO_WHATSAPP_FROM" if whatsapp else "TWILIO_FROM_NUMBER")
    if not sender:
        return "not_configured"
    sid, token = os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]
    dest = ("whatsapp:" + to) if whatsapp else to
    src = sender if (not whatsapp or sender.startswith("whatsapp:")) else "whatsapp:" + sender
    data = urllib.parse.urlencode({"To": dest, "From": src, "Body": body[:1500]}).encode()
    req = urllib.request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json", data=data,
        headers={"Authorization": "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode(),
                 "Content-Type": "application/x-www-form-urlencoded"})
    try:
        urllib.request.urlopen(req, timeout=15)
        return "sent"
    except Exception:
        return "failed"


def send_sms(to, body):
    number = normalize_phone(to)
    if not number:
        return "invalid_number"
    return _twilio_send(number, body, whatsapp=False)


def send_whatsapp(to, body):
    number = normalize_phone(to)
    if not number:
        return "invalid_number"
    if _env("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID"):
        try:
            req = urllib.request.Request(
                f"https://graph.facebook.com/v21.0/{os.environ['WHATSAPP_PHONE_NUMBER_ID']}/messages",
                data=json.dumps({"messaging_product": "whatsapp", "to": number.lstrip("+"),
                                 "type": "text", "text": {"body": body[:1500]}}).encode(),
                headers={"Authorization": "Bearer " + os.environ["WHATSAPP_TOKEN"],
                         "Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=15)
            return "sent"
        except Exception:
            return "failed"
    return _twilio_send(number, body, whatsapp=True)


def valid_twilio_signature(url, params, signature):
    """Validate X-Twilio-Signature when an auth token is configured."""
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    if not token:
        return False
    payload = url + "".join(k + params[k] for k in sorted(params))
    expected = base64.b64encode(
        hmac.new(token.encode(), payload.encode(), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(expected, signature or "")
