"""TradeDesk AI Pro — production missed-call auto-reply, booking queue and
ITSM analytics for UK trades.

Copyright (c) 2026 Faris Ali Javed. All rights reserved.

Production backend:
- Auth: PBKDF2 passwords (10+ chars), email verification codes, hashed
  session tokens (HttpOnly SameSite cookies), login/forgot rate limits,
  sign-out revokes the session, reset codes hashed and expire in 15 minutes.
- Database: PostgreSQL when DATABASE_URL is set (psycopg), otherwise
  SQLite at DATABASE_PATH. No seeded accounts.
- Email: Brevo or SMTP via environment keys (see integrations.py).
- Messaging: Twilio SMS/WhatsApp or Meta WhatsApp Cloud API via
  environment keys. Sends return "not_configured" until keys are set;
  nothing is faked.
- Webhooks: per-business API key missed-call webhook and Twilio voice /
  message webhooks create real leads and can auto-send the reply.
- Privacy: customer contact details are stored only with consent and are
  visible only to the owning business or an admin/agent. Bank details,
  passwords and codes are rejected. Text is scored locally.
"""
import hashlib, hmac, json, os, re, secrets, sqlite3, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse
from engine import (classify, chat_answer, contains_sensitive, analytics,
                    model_metrics, forecast, report_csv, DATASETS, CHANNELS,
                    lead_assess, revenue_calc, trade_chat, TRADES, LEAD_CHANNELS, LEAD_STATUSES)
from integrations import (integration_status, send_email, send_sms, send_whatsapp,
                          normalize_phone, valid_twilio_signature)

ROOT = Path(__file__).resolve().parent
DB_PATH = os.environ.get("DATABASE_PATH", str(ROOT / "tradedeskai.db"))
DATABASE_URL = os.environ.get("DATABASE_URL", "")
ADMIN = {e.strip().lower() for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()}
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+$")
STATUSES = ("New", "Triaged", "In Progress", "Resolved", "Closed")
TERMINAL = ("Resolved", "Closed")
APP = "TradeDesk AI Pro"
_ID_TABLES = ("users", "tickets", "leads", "audit", "notes", "messages")
_RATE = {}


class Cursor:
    def __init__(self, cur, lastrowid=None):
        self._cur, self.lastrowid = cur, lastrowid
    def fetchone(self):
        return self._cur.fetchone()
    def fetchall(self):
        return self._cur.fetchall()
    def __iter__(self):
        return iter(self._cur.fetchall())


class DB:
    """Thin wrapper so the same SQL runs on SQLite and PostgreSQL."""
    def __init__(self):
        self.pg = bool(DATABASE_URL)
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            self.conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        else:
            self.conn = sqlite3.connect(DB_PATH)
            self.conn.row_factory = sqlite3.Row

    def execute(self, sql, params=()):
        cur = self.conn.cursor()
        if self.pg:
            sql = sql.replace("?", "%s")
            head = sql.strip().upper()
            if head.startswith("INSERT INTO") and "RETURNING" not in head:
                table = sql.strip().split()[2].split("(")[0].lower()
                if table in _ID_TABLES:
                    cur.execute(sql + " RETURNING id", params)
                    return Cursor(cur, cur.fetchone()["id"])
            cur.execute(sql, params)
            return Cursor(cur)
        cur.execute(sql, params)
        return Cursor(cur, cur.lastrowid)

    def executescript(self, script):
        for stmt in script.split(";"):
            if stmt.strip():
                self.execute(stmt)

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()


def db():
    return DB()


def hashpw(p):
    s = secrets.token_hex(16)
    return s + "$" + hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(s), 240000).hex()


def checkpw(p, h):
    try:
        s, x = h.split("$")
        return hmac.compare_digest(
            hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(s), 240000).hex(), x)
    except Exception:
        return False


def _sha(v):
    return hashlib.sha256(v.encode()).hexdigest()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY{auto},name TEXT,email TEXT UNIQUE,pass TEXT,
  role TEXT,created REAL,email_verified INTEGER DEFAULT 0,business_name TEXT,
  business_phone TEXT,api_key_hash TEXT,auto_reply INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER,expires REAL);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY{auto},owner INTEGER,title TEXT,channel TEXT,
  impact TEXT,status TEXT,category TEXT,queue TEXT,priority TEXT,confidence INTEGER,
  sla_risk INTEGER,detail TEXT,fingerprint TEXT UNIQUE,created REAL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY{auto},actor TEXT,action TEXT,detail TEXT,created REAL);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY{auto},user_id INTEGER,title TEXT,body TEXT,created REAL);
CREATE TABLE IF NOT EXISTS resets(email TEXT,code TEXT,expires REAL);
CREATE TABLE IF NOT EXISTS verifications(email TEXT,code TEXT,expires REAL);
CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY{auto},owner INTEGER,trade TEXT,channel TEXT,
  job TEXT,urgency TEXT,preferred_time TEXT,status TEXT,score INTEGER,band TEXT,
  reply_draft TEXT,fingerprint TEXT UNIQUE,created REAL,customer_name TEXT,
  customer_phone TEXT,customer_email TEXT,source TEXT,message_status TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY{auto},lead_id INTEGER,owner INTEGER,
  channel TEXT,destination TEXT,status TEXT,body TEXT,created REAL);
"""
_MIGRATIONS = [
    ("users", "email_verified", "INTEGER DEFAULT 0"), ("users", "business_name", "TEXT"),
    ("users", "business_phone", "TEXT"), ("users", "api_key_hash", "TEXT"),
    ("users", "auto_reply", "INTEGER DEFAULT 0"),
    ("leads", "customer_name", "TEXT"), ("leads", "customer_phone", "TEXT"),
    ("leads", "customer_email", "TEXT"), ("leads", "source", "TEXT"),
    ("leads", "message_status", "TEXT"),
]


def init():
    c = db()
    c.executescript(SCHEMA.format(auto=" GENERATED BY DEFAULT AS IDENTITY" if c.pg else " AUTOINCREMENT"))
    for table, col, typ in _MIGRATIONS:  # upgrade databases created by earlier versions
        try:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {'IF NOT EXISTS ' if c.pg else ''}{col} {typ}")
            c.commit()
        except Exception:
            c.conn.rollback() if c.pg else None
    # Remove seeded accounts from earlier versions: known passwords must not survive.
    for email in ("demo@tradedeskai.app", "admin@tradedeskai.app"):
        row = c.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if row:
            c.execute("DELETE FROM sessions WHERE user_id=?", (row["id"],))
            c.execute("DELETE FROM users WHERE id=?", (row["id"],))
    c.commit(); c.close()


def audit(c, actor, action, detail):
    c.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",
              (actor, action, detail, time.time()))


def notify(c, uid, title, body):
    c.execute("INSERT INTO notes(user_id,title,body,created) VALUES(?,?,?,?)",
              (uid, title, body, time.time()))


def rate_limited(key, limit, window):
    now = time.time()
    hits = [t for t in _RATE.get(key, []) if now - t < window]
    _RATE[key] = hits + [now]
    return len(hits) >= limit


def create_lead(c, owner, data, source="manual"):
    """Assess and store a lead. Returns (lead_id, assessment) or (None, error)."""
    job = (data.get("job") or "").strip()[:300]
    if not job:
        return None, "Describe the job."
    if contains_sensitive(job):
        return None, "Do not put phone numbers, bank details, passwords or codes in the job description."
    phone = normalize_phone(data.get("customer_phone") or "")
    if data.get("customer_phone") and not phone:
        return None, "Enter a valid customer phone number, e.g. 07123 456789."
    email = (data.get("customer_email") or "").strip().lower()[:120]
    if email and not EMAIL_RE.match(email):
        return None, "Enter a valid customer email."
    a = lead_assess(data.get("trade"), data.get("channel"), job, data.get("urgency"),
                    (data.get("preferred_time") or "").strip()[:60])
    fp = hashlib.sha256(
        f"{owner['id']}|{job.lower()}|{a['channel']}|{phone}|{int(time.time() // 600)}".encode()
    ).hexdigest()
    if c.execute("SELECT 1 FROM leads WHERE fingerprint=?", (fp,)).fetchone():
        return None, "This lead was already saved in the last few minutes."
    cur = c.execute(
        "INSERT INTO leads(owner,trade,channel,job,urgency,preferred_time,status,score,band,"
        "reply_draft,fingerprint,created,customer_name,customer_phone,customer_email,source,"
        "message_status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (owner["id"], a["trade"], a["channel"], job, a["urgency"], a["preferred_time"], "New",
         a["score"], a["band"], a["reply_draft"], fp, time.time(),
         (data.get("customer_name") or "").strip()[:80], phone, email, source, "not_sent"))
    audit(c, owner["email"], "lead_created", f"Lead #{cur.lastrowid} {a['band']} {a['score']} via {source}")
    notify(c, owner["id"], f"Lead #{cur.lastrowid} {a['band']}",
           f"Score {a['score']}/100. Reply ready in your booking queue.")
    c.commit()
    return cur.lastrowid, a


def send_lead_reply(c, owner, lead, channel):
    """Actually send the reply via the configured provider. Returns status."""
    body = lead["reply_draft"]
    if channel == "sms":
        dest, status = lead["customer_phone"] or "", send_sms(lead["customer_phone"] or "", body)
    elif channel == "whatsapp":
        dest, status = lead["customer_phone"] or "", send_whatsapp(lead["customer_phone"] or "", body)
    elif channel == "email":
        dest = lead["customer_email"] or ""
        status = send_email(dest, f"Re: your enquiry — {owner.get('business_name') or APP}", body) \
            if dest else "invalid_number"
    else:
        return "invalid_channel"
    if status in ("invalid_number",):
        return status
    c.execute("INSERT INTO messages(lead_id,owner,channel,destination,status,body,created)"
              " VALUES(?,?,?,?,?,?,?)",
              (lead["id"], owner["id"], channel, dest, status, body, time.time()))
    c.execute("UPDATE leads SET message_status=?,status=? WHERE id=?",
              (f"{channel}:{status}", "Replied" if status == "sent" and lead["status"] == "New"
               else lead["status"], lead["id"]))
    audit(c, owner["email"], "lead_reply", f"Lead #{lead['id']} {channel} {status}")
    c.commit()
    return status


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def secure(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")

    def sendj(self, obj, code=200, cookie=None):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.secure()
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers(); self.wfile.write(b)

    def send_text(self, text, code=200, ctype="text/plain"):
        b = text.encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.secure()
        self.end_headers(); self.wfile.write(b)

    def raw_body(self):
        n = min(int(self.headers.get("Content-Length", 0) or 0), 65536)
        return self.rfile.read(n) if n else b""

    def user(self):
        t = SimpleCookie(self.headers.get("Cookie", "")).get("session")
        if not t:
            return None
        c = db()
        r = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                      "WHERE s.token=? AND s.expires>?", (_sha(t.value), time.time())).fetchone()
        c.close()
        return dict(r) if r else None

    def cookie(self, uid):
        t = secrets.token_urlsafe(32); c = db()
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (_sha(t), uid, time.time() + 30 * 86400))
        c.commit(); c.close()
        return (f"session={t}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"
                + ("; Secure" if os.environ.get("SECURE_COOKIES") else ""))

    # ---- GET ----
    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/api/health", "/health"):
            try:
                c = db(); c.execute("SELECT 1").fetchone(); c.close(); ok = True
            except Exception:
                ok = False
            return self.sendj({"ok": ok, "app": APP, "integrations": integration_status()},
                              200 if ok else 503)
        if p == "/api/me":
            u = self.user()
            return self.sendj({"user": {k: u.get(k) for k in
                ("id", "name", "email", "role", "email_verified", "business_name")} if u else None})
        if p == "/api/stats":
            c = db(); q = lambda s: c.execute(s).fetchone()["n"]
            return self.sendj({
                "leads": q("SELECT COUNT(*) AS n FROM leads"),
                "booked": q("SELECT COUNT(*) AS n FROM leads WHERE status IN ('Booked','Won')"),
                "hot_leads": q("SELECT COUNT(*) AS n FROM leads WHERE band='Hot'"),
                "saved_tickets": q("SELECT COUNT(*) AS n FROM tickets"),
                "businesses": q("SELECT COUNT(*) AS n FROM users")})
        if p == "/api/dashboard":
            return self.sendj({"analytics": analytics(), "models": model_metrics(),
                               "forecast": forecast(), "datasets": DATASETS,
                               "note": "Classifier benchmark on licensed Kaggle schemas; "
                                       "your leads and tickets are in your account."})
        if p == "/api/models":
            return self.sendj({"models": model_metrics(), "datasets": DATASETS})
        if p == "/api/integrations":
            u = self.user()
            if not u:
                return self.sendj({"error": "Please sign in."}, 401)
            return self.sendj({"integrations": integration_status(),
                               "settings": {"business_name": u.get("business_name") or "",
                                            "business_phone": u.get("business_phone") or "",
                                            "auto_reply": bool(u.get("auto_reply")),
                                            "api_key_set": bool(u.get("api_key_hash"))}})
        if p == "/api/report.csv":
            u = self.user()
            if not u:
                return self.sendj({"error": "Please sign in to export reports."}, 401)
            b = report_csv().encode()
            self.send_response(200); self.send_header("Content-Type", "text/csv")
            self.send_header("Content-Disposition", "attachment; filename=tradedesk-report.csv")
            self.send_header("Content-Length", str(len(b))); self.secure()
            self.end_headers(); self.wfile.write(b); return
        if p == "/api/report":
            u = self.user()
            if not u:
                return self.sendj({"error": "Please sign in to view reports."}, 401)
            return self.sendj({"report": {"analytics": analytics(), "models": model_metrics(),
                                          "forecast": forecast(), "datasets": DATASETS}})
        if p in ("/api/tickets", "/api/leads", "/api/audit", "/api/notes"):
            u = self.user()
            if not u:
                return self.sendj({"error": "Please sign in."}, 401)
            c = db()
            if p == "/api/audit":
                if u["role"] not in ("agent", "admin"):
                    return self.sendj({"error": "Audit trail is available to admin/agent users only."}, 403)
                return self.sendj({"audit": [dict(r) for r in
                    c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 30")]})
            if p == "/api/notes":
                return self.sendj({"notes": [dict(r) for r in c.execute(
                    "SELECT * FROM notes WHERE user_id=? ORDER BY id DESC LIMIT 20", (u["id"],))]})
            table = "tickets" if p == "/api/tickets" else "leads"
            order = "sla_risk" if table == "tickets" else "score"
            rows = (c.execute(f"SELECT * FROM {table} ORDER BY {order} DESC,id DESC").fetchall()
                    if u["role"] in ("agent", "admin") else
                    c.execute(f"SELECT * FROM {table} WHERE owner=? ORDER BY {order} DESC,id DESC",
                              (u["id"],)).fetchall())
            out = []
            for r in rows:
                d = dict(r); d.pop("fingerprint", None)
                if table == "tickets":
                    d["detail"] = json.loads(d["detail"])
                out.append(d)
            return self.sendj({table: out})
        if p in ("/", "/signup", "/signin", "/forgot"):
            p = "/index.html"
        if p in ("/privacy", "/privacy-policy"):
            p = "/privacy.html"
        f = ROOT / "static" / p.lstrip("/")
        if f.is_file() and ROOT in f.resolve().parents:
            b = f.read_bytes()
            ct = {".html": "text/html", ".css": "text/css", ".js": "application/javascript",
                  ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}.get(f.suffix, "text/plain")
            self.send_response(200); self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(b))); self.secure()
            self.end_headers(); self.wfile.write(b); return
        self.sendj({"error": "Not found"}, 404)

    # ---- POST ----
    def do_POST(self):
        p = urlparse(self.path).path
        raw = self.raw_body()
        if p.startswith("/api/webhooks/"):
            return self.webhook(p, raw)
        try:
            d = json.loads(raw or b"{}")
        except Exception:
            d = {}
        c = db()
        if p == "/api/chat":
            msg = (d.get("message") or "").strip()[:500]
            if not msg:
                return self.sendj({"error": "Please type a question."}, 400)
            return self.sendj({"answer": trade_chat(msg) or chat_answer(msg)})
        if p == "/api/classify":
            title = (d.get("title") or "").strip()[:300]
            if not title:
                return self.sendj({"error": "Enter a ticket title."}, 400)
            if contains_sensitive(title):
                return self.sendj({"error": "Remove phone numbers, bank details, passwords or codes."}, 400)
            channel = d.get("channel") if d.get("channel") in CHANNELS else "Portal"
            impact = d.get("impact") if d.get("impact") in ("person", "team", "organisation") else "team"
            return self.sendj({"result": classify(title, channel, impact)})
        if p == "/api/lead-assess":
            job = (d.get("job") or "").strip()[:300]
            if not job:
                return self.sendj({"error": "Describe the job."}, 400)
            if contains_sensitive(job):
                return self.sendj({"error": "Remove phone numbers, bank details, passwords or codes from the job description."}, 400)
            return self.sendj({"result": lead_assess(d.get("trade"), d.get("channel"), job,
                                d.get("urgency"), (d.get("preferred_time") or "").strip()[:60])})
        if p == "/api/revenue":
            return self.sendj({"result": revenue_calc(d.get("missed_per_week"), d.get("avg_job_value"),
                                d.get("conversion_pct"), d.get("recovered_pct", 50))})
        if p == "/api/signup":
            name = (d.get("name") or "").strip()[:80]
            emailv = (d.get("email") or "").strip().lower(); pw = d.get("password") or ""
            if not name or not EMAIL_RE.match(emailv) or len(pw) < 10:
                return self.sendj({"error": "Enter name, valid email and password (10+ characters)."}, 400)
            if c.execute("SELECT 1 FROM users WHERE email=?", (emailv,)).fetchone():
                return self.sendj({"error": "Already registered. Please sign in."}, 409)
            role = "admin" if emailv in ADMIN else "user"
            cur = c.execute("INSERT INTO users(name,email,pass,role,created) VALUES(?,?,?,?,?)",
                            (name, emailv, hashpw(pw), role, time.time()))
            code = f"{secrets.randbelow(900000) + 100000}"
            c.execute("INSERT INTO verifications VALUES(?,?,?)",
                      (emailv, _sha(code), time.time() + 3600))
            audit(c, emailv, "signup", "Account created"); c.commit()
            sent = send_email(emailv, f"Verify your {APP} account",
                              f"Your verification code is {code}. It expires in 1 hour. Never share it.")
            return self.sendj({"message": f"Welcome to {APP}."
                              + (" Enter the verification code emailed to you below."
                                 if sent == "sent" else
                                 " Email is not configured on this server yet, so no verification "
                                 "code could be sent — ask the operator to set the email keys.")},
                              201, self.cookie(cur.lastrowid))
        if p == "/api/verify":
            emailv = (d.get("email") or "").strip().lower()
            code = (d.get("code") or "").strip()
            r = c.execute("SELECT * FROM verifications WHERE email=? AND code=? AND expires>?",
                          (emailv, _sha(code), time.time())).fetchone()
            if not r:
                return self.sendj({"error": "Verification code is invalid or expired."}, 400)
            c.execute("UPDATE users SET email_verified=1 WHERE email=?", (emailv,))
            c.execute("DELETE FROM verifications WHERE email=?", (emailv,)); c.commit()
            return self.sendj({"message": "Email verified. Thank you."})
        if p == "/api/signin":
            emailv = (d.get("email") or "").strip().lower(); pw = d.get("password") or ""
            if not emailv or not pw:
                return self.sendj({"error": "Email and password are required."}, 400)
            if rate_limited(f"signin:{self.client_address[0]}:{emailv}", 10, 900):
                return self.sendj({"error": "Too many sign-in attempts. Try again in 15 minutes."}, 429)
            r = c.execute("SELECT * FROM users WHERE email=?", (emailv,)).fetchone()
            if not r or not checkpw(pw, r["pass"]):
                return self.sendj({"error": "Invalid email or password."}, 401)
            if os.environ.get("REQUIRE_EMAIL_VERIFICATION") == "1" and not r["email_verified"]:
                return self.sendj({"error": "Please verify your email with the code we sent, then sign in."}, 403)
            return self.sendj({"message": f"Welcome back, {r['name']}"}, 200, self.cookie(r["id"]))
        if p == "/api/signout":
            t = SimpleCookie(self.headers.get("Cookie", "")).get("session")
            if t:
                c.execute("DELETE FROM sessions WHERE token=?", (_sha(t.value),)); c.commit()
            return self.sendj({"message": "Signed out."}, 200,
                              "session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")
        if p == "/api/forgot":
            emailv = (d.get("email") or "").strip().lower()
            if not EMAIL_RE.match(emailv):
                return self.sendj({"error": "Please enter your registered email."}, 400)
            if rate_limited(f"forgot:{emailv}", 5, 3600):
                return self.sendj({"error": "Too many reset requests. Try again later."}, 429)
            if c.execute("SELECT 1 FROM users WHERE email=?", (emailv,)).fetchone():
                code = f"{secrets.randbelow(900000) + 100000}"
                c.execute("INSERT INTO resets VALUES(?,?,?)",
                          (emailv, _sha(code), time.time() + 900)); c.commit()
                send_email(emailv, f"{APP} reset code",
                           f"Your reset code is {code}. It expires in 15 minutes. Never share it.")
            return self.sendj({"message": "If that email is registered, a reset code has been sent. "
                                          "Enter the code and a new password below."})
        if p == "/api/reset":
            emailv = (d.get("email") or "").strip().lower()
            code = (d.get("code") or "").strip(); pw = d.get("password") or ""
            if not emailv or not code or len(pw) < 10:
                return self.sendj({"error": "Enter email, reset code and a new password (10+ characters)."}, 400)
            r = c.execute("SELECT * FROM resets WHERE email=? AND code=? AND expires>?",
                          (emailv, _sha(code), time.time())).fetchone()
            if not r:
                return self.sendj({"error": "Reset code is invalid or expired."}, 400)
            row = c.execute("SELECT id FROM users WHERE email=?", (emailv,)).fetchone()
            c.execute("UPDATE users SET pass=? WHERE email=?", (hashpw(pw), emailv))
            c.execute("DELETE FROM resets WHERE email=?", (emailv,))
            if row:
                c.execute("DELETE FROM sessions WHERE user_id=?", (row["id"],))
            c.commit()
            return self.sendj({"message": "Password reset. Please sign in."})

        u = self.user()
        if not u:
            return self.sendj({"error": "Please sign in."}, 401)
        if p == "/api/settings":
            phone = normalize_phone(d.get("business_phone") or "")
            if d.get("business_phone") and not phone:
                return self.sendj({"error": "Enter your business number in UK/international format."}, 400)
            c.execute("UPDATE users SET business_name=?,business_phone=?,auto_reply=? WHERE id=?",
                      ((d.get("business_name") or "").strip()[:80], phone,
                       1 if d.get("auto_reply") else 0, u["id"])); c.commit()
            return self.sendj({"message": "Settings saved."})
        if p == "/api/settings/api-key":
            key = "tdk_" + secrets.token_urlsafe(32)
            c.execute("UPDATE users SET api_key_hash=? WHERE id=?", (_sha(key), u["id"])); c.commit()
            return self.sendj({"message": "API key created. Copy it now — it is shown only once.",
                               "api_key": key})
        if p == "/api/leads":
            if not d.get("consent"):
                return self.sendj({"error": "Confirm the customer consented to be contacted."}, 400)
            lead_id, result = create_lead(c, u, d)
            if lead_id is None:
                return self.sendj({"error": result}, 409 if "already" in result else 400)
            sent = send_email(u["email"], f"{APP} lead saved",
                              f"Lead #{lead_id}: {result['band']} {result['score']}/100.")
            return self.sendj({"message": f"Lead saved to booking queue. Email update: {sent}.",
                               "id": lead_id, "assessment": result}, 201)
        if p == "/api/leads/send":
            lead = c.execute("SELECT * FROM leads WHERE id=?", (d.get("lead_id"),)).fetchone()
            if not lead:
                return self.sendj({"error": "Lead not found."}, 404)
            lead = dict(lead)
            if lead["owner"] != u["id"] and u["role"] not in ("agent", "admin"):
                return self.sendj({"error": "You can only message your own leads."}, 403)
            channel = (d.get("channel") or "sms").lower()
            status = send_lead_reply(c, u, lead, channel)
            if status == "not_configured":
                return self.sendj({"error": f"{channel} is not configured yet. Add the provider "
                                            "keys in the server environment, then send again.",
                                   "status": status}, 503)
            if status == "invalid_number":
                return self.sendj({"error": "This lead has no valid contact for that channel.",
                                   "status": status}, 400)
            if status == "failed":
                return self.sendj({"error": "Provider rejected the message. Check the keys/number.",
                                   "status": status}, 502)
            return self.sendj({"message": f"Reply sent by {channel}.", "status": status})
        if p == "/api/leads/status":
            lid = d.get("lead_id"); status = (d.get("status") or "").strip()
            if status not in LEAD_STATUSES:
                return self.sendj({"error": "Choose a valid status."}, 400)
            r = c.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
            if not r:
                return self.sendj({"error": "Lead not found."}, 404)
            if r["owner"] != u["id"] and u["role"] not in ("agent", "admin"):
                return self.sendj({"error": "You can only update your own leads."}, 403)
            if r["status"] in ("Won", "Lost"):
                return self.sendj({"error": f"{r['status']} leads cannot change status."}, 409)
            c.execute("UPDATE leads SET status=? WHERE id=?", (status, lid))
            audit(c, u["email"], "lead_status", f"Lead #{lid} {status}")
            notify(c, r["owner"], f"Lead #{lid} {status}", f"Booking queue updated in {APP}.")
            c.commit()
            return self.sendj({"message": f"Lead #{lid} is now {status}.", "status": status})
        if p == "/api/tickets":
            title = (d.get("title") or "").strip()[:300]
            channel = d.get("channel") if d.get("channel") in CHANNELS else "Portal"
            impact = d.get("impact") if d.get("impact") in ("person", "team", "organisation") else "team"
            if not title:
                return self.sendj({"error": "Enter a ticket title."}, 400)
            if contains_sensitive(title):
                return self.sendj({"error": "Do not enter phone numbers, bank details, passwords "
                                            "or codes here. Remove them and describe only the issue."}, 400)
            fp = hashlib.sha256(f"{u['id']}|{title.lower()}|{channel}".encode()).hexdigest()
            if c.execute("SELECT 1 FROM tickets WHERE fingerprint=?", (fp,)).fetchone():
                return self.sendj({"error": "You have already saved this ticket."}, 409)
            a = classify(title, channel, impact)
            cur = c.execute(
                "INSERT INTO tickets(owner,title,channel,impact,status,category,queue,priority,"
                "confidence,sla_risk,detail,fingerprint,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (u["id"], title, channel, impact, "New", a["category"]["label"], a["queue"]["label"],
                 a["priority"]["label"], a["category"]["confidence"], a["sla_risk"],
                 json.dumps(a), fp, time.time()))
            audit(c, u["email"], "ticket_created",
                  f"Ticket #{cur.lastrowid} {a['category']['label']} risk {a['sla_risk']}")
            notify(c, u["id"], f"Ticket #{cur.lastrowid} classified",
                   f"{a['category']['label']} → {a['queue']['label']}, SLA risk {a['sla_risk']}/100.")
            c.commit()
            sent = send_email(u["email"], f"{APP} ticket classified",
                              f"Ticket #{cur.lastrowid}: {a['category']['label']}, "
                              f"priority {a['priority']['label']}, SLA risk {a['sla_risk']}/100.")
            return self.sendj({"message": f"Ticket saved. Email update: {sent}.",
                               "id": cur.lastrowid, "assessment": a}, 201)
        if p == "/api/tickets/status":
            tid = d.get("ticket_id"); status = (d.get("status") or "").strip()
            if status not in STATUSES:
                return self.sendj({"error": "Choose a valid status."}, 400)
            r = c.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
            if not r:
                return self.sendj({"error": "Ticket not found."}, 404)
            if r["owner"] != u["id"] and u["role"] not in ("agent", "admin"):
                return self.sendj({"error": "You can only update your own tickets."}, 403)
            if r["status"] in TERMINAL:
                return self.sendj({"error": f"{r['status']} tickets cannot change status."}, 409)
            c.execute("UPDATE tickets SET status=? WHERE id=?", (status, tid))
            audit(c, u["email"], "ticket_status", f"Ticket #{tid} {status}")
            notify(c, r["owner"], f"Ticket #{tid} {status}", f"Status updated in {APP}.")
            c.commit()
            return self.sendj({"message": f"Ticket #{tid} is now {status}.", "status": status})
        return self.sendj({"error": "Not found"}, 404)

    # ---- Webhooks: real missed calls / messages in, real replies out ----
    def webhook(self, p, raw):
        c = db()
        if p == "/api/webhooks/missed-call":
            key = self.headers.get("X-TradeDesk-Key", "")
            owner = c.execute("SELECT * FROM users WHERE api_key_hash=?",
                              (_sha(key),)).fetchone() if key else None
            if not owner:
                return self.sendj({"error": "Invalid API key."}, 401)
            owner = dict(owner)
            try:
                d = json.loads(raw or b"{}")
            except Exception:
                return self.sendj({"error": "Send JSON."}, 400)
            d.setdefault("job", "Missed call — customer needs a call-back")
            d.setdefault("channel", "Missed call")
            lead_id, result = create_lead(c, owner, d, source="webhook")
            if lead_id is None:
                return self.sendj({"error": result}, 400)
            status = "not_sent"
            if owner.get("auto_reply"):
                lead = dict(c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())
                status = send_lead_reply(c, owner, lead,
                                         (d.get("reply_channel") or "sms").lower())
            send_email(owner["email"], f"{APP}: missed-call lead #{lead_id}",
                       f"{result['band']} lead, score {result['score']}/100. "
                       f"Reply status: {status}. Open your booking queue.")
            return self.sendj({"lead_id": lead_id, "score": result["score"],
                               "band": result["band"], "reply_status": status}, 201)
        if p in ("/api/webhooks/twilio/voice", "/api/webhooks/twilio/message"):
            params = {k: v[0] for k, v in
                      urllib.parse.parse_qs(raw.decode("utf-8", "replace")).items()}
            base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
            if os.environ.get("TWILIO_AUTH_TOKEN"):
                if not base or not valid_twilio_signature(
                        base + p, params, self.headers.get("X-Twilio-Signature", "")):
                    return self.send_text("Invalid signature", 403)
            to = normalize_phone(params.get("To", "").replace("whatsapp:", ""))
            owner = c.execute("SELECT * FROM users WHERE business_phone=?", (to,)).fetchone()
            if not owner:
                return self.send_text("No business configured for this number", 404)
            owner = dict(owner)
            is_voice = p.endswith("/voice")
            data = {"customer_phone": params.get("From", "").replace("whatsapp:", ""),
                    "channel": "Missed call" if is_voice else
                               ("WhatsApp" if params.get("From", "").startswith("whatsapp:") else "SMS"),
                    "job": ("Missed call — customer needs a call-back" if is_voice
                            else (params.get("Body") or "Customer message")[:300]),
                    "urgency": "Today"}
            lead_id, result = create_lead(c, owner, data, source="twilio")
            status = "not_sent"
            if lead_id and owner.get("auto_reply"):
                lead = dict(c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())
                status = send_lead_reply(c, owner, lead,
                                         "whatsapp" if data["channel"] == "WhatsApp" else "sms")
            if is_voice:
                twiml = ('<?xml version="1.0" encoding="UTF-8"?><Response>'
                         '<Say voice="alice">Sorry we missed your call. We have sent you a '
                         'text and will call you back shortly.</Say></Response>')
                return self.send_text(twiml, 200, "text/xml")
            return self.send_text('<?xml version="1.0" encoding="UTF-8"?><Response/>',
                                  200, "text/xml")
        return self.sendj({"error": "Not found"}, 404)


if __name__ == "__main__":
    init()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), H).serve_forever()
