"""TradeDesk AI Pro — Kaggle-schema IT helpdesk analytics, models and reports.

Copyright (c) 2026 Faris Ali Javed. All rights reserved.
Privacy/security: PBKDF2 passwords, hashed reset codes, HttpOnly SameSite
cookies, CSP/security headers, sensitive data rejected and not stored,
tickets visible only to creator or admin/agent, audit admin-only,
public stats aggregate-only, text scored locally (no external AI),
secrets only from environment. Bundled data is labelled synthetic sample
in licensed Kaggle schemas (see data/README.md for attribution).
"""
import hashlib, hmac, json, os, re, secrets, sqlite3, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse
from engine import (classify, chat_answer, contains_sensitive, analytics,
                    model_metrics, forecast, report_csv, DATASETS, SAMPLE, CHANNELS,
                    lead_assess, revenue_calc, trade_chat, TRADES, LEAD_CHANNELS, LEAD_STATUSES)

ROOT = Path(__file__).resolve().parent
DB = os.environ.get("DATABASE_PATH", str(ROOT / "tradedeskai.db"))
ADMIN = {e.strip().lower() for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()}
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+$")
STATUSES = ("New", "Triaged", "In Progress", "Resolved", "Closed")
TERMINAL = ("Resolved", "Closed")
APP = "TradeDesk AI Pro"

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def hashpw(p):
    s = secrets.token_hex(16)
    return s + "$" + hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(s), 200000).hex()

def checkpw(p, h):
    try:
        s, x = h.split("$")
        return hmac.compare_digest(
            hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(s), 200000).hex(), x)
    except Exception:
        return False

def init():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,pass TEXT,role TEXT,created REAL);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER,expires REAL);
    CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY,owner INTEGER,title TEXT,channel TEXT,
      impact TEXT,status TEXT,category TEXT,queue TEXT,priority TEXT,confidence INTEGER,
      sla_risk INTEGER,detail TEXT,fingerprint TEXT UNIQUE,created REAL);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor TEXT,action TEXT,detail TEXT,created REAL);
    CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,user_id INTEGER,title TEXT,body TEXT,created REAL);
    CREATE TABLE IF NOT EXISTS resets(email TEXT,code TEXT,expires REAL);
    CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,owner INTEGER,trade TEXT,channel TEXT,
      job TEXT,urgency TEXT,preferred_time TEXT,status TEXT,score INTEGER,band TEXT,
      reply_draft TEXT,fingerprint TEXT UNIQUE,created REAL);
    """)
    for name, email, pw, role in [
        ("Demo Analyst", "demo@tradedeskai.app", "DemoUser2026!", "user"),
        ("Demo Admin", "admin@tradedeskai.app", "DemoAdmin2026!", "agent")]:
        if not c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            c.execute("INSERT INTO users(name,email,pass,role,created) VALUES(?,?,?,?,?)",
                      (name, email, hashpw(pw), role, time.time()))
    c.commit(); c.close()

def audit(c, actor, action, detail):
    c.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",
              (actor, action, detail, time.time()))

def notify(c, uid, title, body):
    c.execute("INSERT INTO notes(user_id,title,body,created) VALUES(?,?,?,?)",
              (uid, title, body, time.time()))

DEMO = {"demo@tradedeskai.app", "admin@tradedeskai.app"}
RESERVED = {"example.com", "example.net", "example.org", "tradedeskai.app"}
def is_demo(to):
    a = (to or "").strip().lower(); d = a.rsplit("@", 1)[-1] if "@" in a else ""
    return a in DEMO or d in RESERVED or d.endswith(
        (".example", ".invalid", ".localhost", ".local", ".test"))

def send_email(to, subject, body):
    if is_demo(to):
        return "skipped (demo account)"
    key, sender = os.environ.get("BREVO_API_KEY"), os.environ.get("BREVO_SENDER_EMAIL")
    if not key or not sender:
        return "logged"
    try:
        req = urllib.request.Request(
            "https://api.brevo.com/v3/smtp/email",
            data=json.dumps({"sender": {"email": sender, "name": APP},
                             "to": [{"email": to}], "subject": subject,
                             "textContent": body}).encode(),
            headers={"api-key": key, "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10); return "sent"
    except Exception:
        return "failed"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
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
        if cookie: self.send_header("Set-Cookie", cookie)
        self.end_headers(); self.wfile.write(b)
    def body(self):
        try:
            n = min(int(self.headers.get("Content-Length", 0)), 65536)
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}
    def user(self):
        t = SimpleCookie(self.headers.get("Cookie", "")).get("session")
        if not t: return None
        c = db()
        r = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                      "WHERE s.token=? AND s.expires>?", (t.value, time.time())).fetchone()
        c.close(); return dict(r) if r else None
    def cookie(self, uid):
        t = secrets.token_urlsafe(32); c = db()
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (t, uid, time.time() + 30 * 86400))
        c.commit(); c.close()
        return (f"session={t}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"
                + ("; Secure" if os.environ.get("SECURE_COOKIES") else ""))

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/api/health", "/health"):
            try:
                c = db(); c.execute("SELECT 1").fetchone(); c.close(); ok = True
            except Exception: ok = False
            return self.sendj({"ok": ok, "app": APP,
                "email_configured": bool(os.environ.get("BREVO_API_KEY")
                                         and os.environ.get("BREVO_SENDER_EMAIL"))},
                200 if ok else 503)
        if p == "/api/me":
            u = self.user()
            return self.sendj({"user": {k: u[k] for k in ("id", "name", "email", "role")} if u else None})
        if p == "/api/stats":  # aggregate only
            c = db(); q = lambda s: c.execute(s).fetchone()[0]
            a = analytics()
            return self.sendj({"sample_tickets": a["total"], "sla_breach_pct": a["sla_breach_pct"],
                "avg_resolution_hours": a["avg_resolution_hours"],
                "saved_tickets": q("SELECT COUNT(*) FROM tickets"),
                "users": q("SELECT COUNT(*) FROM users")})
        if p == "/api/dashboard":  # big analytics dashboard (sample + models)
            return self.sendj({"analytics": analytics(), "models": model_metrics(),
                               "forecast": forecast(), "datasets": DATASETS,
                               "note": "Labelled synthetic sample in licensed Kaggle schemas."})
        if p == "/api/models":
            return self.sendj({"models": model_metrics(), "datasets": DATASETS})
        if p == "/api/report.csv":
            u = self.user()
            if not u: return self.sendj({"error": "Please sign in to export reports."}, 401)
            b = report_csv().encode()
            self.send_response(200); self.send_header("Content-Type", "text/csv")
            self.send_header("Content-Disposition", "attachment; filename=tradedesk-report.csv")
            self.send_header("Content-Length", str(len(b))); self.secure()
            self.end_headers(); self.wfile.write(b); return
        if p == "/api/report":
            u = self.user()
            if not u: return self.sendj({"error": "Please sign in to view reports."}, 401)
            return self.sendj({"report": {"analytics": analytics(), "models": model_metrics(),
                                          "forecast": forecast(), "datasets": DATASETS}})
        if p == "/api/tickets":
            u = self.user()
            if not u: return self.sendj({"error": "Please sign in."}, 401)
            c = db()
            rows = (c.execute("SELECT * FROM tickets ORDER BY sla_risk DESC,id DESC").fetchall()
                    if u["role"] in ("agent", "admin") else
                    c.execute("SELECT * FROM tickets WHERE owner=? ORDER BY sla_risk DESC,id DESC",
                              (u["id"],)).fetchall())
            out = []
            for r in rows:
                d = dict(r); d.pop("fingerprint", None); d["detail"] = json.loads(d["detail"])
                out.append(d)
            return self.sendj({"tickets": out})
        if p == "/api/leads":
            u = self.user()
            if not u: return self.sendj({"error": "Please sign in."}, 401)
            c = db()
            rows = (c.execute("SELECT * FROM leads ORDER BY score DESC,id DESC").fetchall()
                    if u["role"] in ("agent", "admin") else
                    c.execute("SELECT * FROM leads WHERE owner=? ORDER BY score DESC,id DESC",
                              (u["id"],)).fetchall())
            out=[]
            for r in rows:
                d=dict(r); d.pop("fingerprint",None); out.append(d)
            return self.sendj({"leads": out})
        if p == "/api/audit":
            u = self.user()
            if not u: return self.sendj({"error": "Please sign in to view the audit trail."}, 401)
            if u["role"] not in ("agent", "admin"):
                return self.sendj({"error": "Audit trail is available to admin/agent users only."}, 403)
            c = db()
            return self.sendj({"audit": [dict(r) for r in
                c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 30")]})
        if p == "/api/notes":
            u = self.user()
            if not u: return self.sendj({"error": "Sign in for notifications."}, 401)
            c = db()
            return self.sendj({"notes": [dict(r) for r in c.execute(
                "SELECT * FROM notes WHERE user_id=? ORDER BY id DESC LIMIT 20", (u["id"],))]})
        if p in ("/", "/signup", "/signin", "/forgot"): p = "/index.html"
        if p in ("/privacy", "/privacy-policy"): p = "/privacy.html"
        f = ROOT / "static" / p.lstrip("/")
        if f.is_file() and ROOT in f.resolve().parents:
            b = f.read_bytes()
            ct = {".html": "text/html", ".css": "text/css", ".js": "application/javascript",
                  ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}.get(f.suffix, "text/plain")
            self.send_response(200); self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(b))); self.secure()
            self.end_headers(); self.wfile.write(b); return
        self.sendj({"error": "Not found"}, 404)

    def do_POST(self):
        p = urlparse(self.path).path; d = self.body(); c = db()
        if p == "/api/chat":
            msg = (d.get("message") or "").strip()[:500]
            if not msg: return self.sendj({"error": "Please type a question."}, 400)
            return self.sendj({"answer": trade_chat(msg) or chat_answer(msg)})
        if p == "/api/classify":  # instant model demo, stores nothing
            title = (d.get("title") or "").strip()[:300]
            if not title: return self.sendj({"error": "Enter a ticket title."}, 400)
            if contains_sensitive(title):
                return self.sendj({"error": "Remove phone numbers, bank details, passwords or codes."}, 400)
            channel = d.get("channel") if d.get("channel") in CHANNELS else "Portal"
            impact = d.get("impact") if d.get("impact") in ("person", "team", "organisation") else "team"
            return self.sendj({"result": classify(title, channel, impact)})
        if p == "/api/lead-assess":
            job = (d.get("job") or "").strip()[:300]
            if not job: return self.sendj({"error": "Describe the job."}, 400)
            if contains_sensitive(job):
                return self.sendj({"error": "Remove phone numbers, bank details, passwords or codes."}, 400)
            return self.sendj({"result": lead_assess(d.get("trade"), d.get("channel"), job,
                                d.get("urgency"), (d.get("preferred_time") or "").strip()[:60])})
        if p == "/api/revenue":
            return self.sendj({"result": revenue_calc(d.get("missed_per_week"), d.get("avg_job_value"),
                                d.get("conversion_pct"), d.get("recovered_pct", 50))})
        if p == "/api/signup":
            name = (d.get("name") or "").strip()[:80]
            emailv = (d.get("email") or "").strip().lower(); pw = d.get("password") or ""
            if not name or not EMAIL_RE.match(emailv) or len(pw) < 8:
                return self.sendj({"error": "Enter name, valid email and password (8+ characters)."}, 400)
            if c.execute("SELECT 1 FROM users WHERE email=?", (emailv,)).fetchone():
                return self.sendj({"error": "Already registered. Please sign in."}, 409)
            role = "admin" if emailv in ADMIN else "user"
            cur = c.execute("INSERT INTO users(name,email,pass,role,created) VALUES(?,?,?,?,?)",
                            (name, emailv, hashpw(pw), role, time.time())); c.commit()
            return self.sendj({"message": f"Welcome to {APP}."}, 201, self.cookie(cur.lastrowid))
        if p == "/api/signin":
            emailv = (d.get("email") or "").strip().lower(); pw = d.get("password") or ""
            if not emailv or not pw:
                return self.sendj({"error": "Email and password are required."}, 400)
            r = c.execute("SELECT * FROM users WHERE email=?", (emailv,)).fetchone()
            if not r or not checkpw(pw, r["pass"]):
                return self.sendj({"error": "Invalid email or password."}, 401)
            return self.sendj({"message": f"Welcome back, {r['name']}"}, 200, self.cookie(r["id"]))
        if p == "/api/signout":
            return self.sendj({"message": "Signed out."}, 200,
                              "session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")
        if p == "/api/forgot":
            emailv = (d.get("email") or "").strip().lower()
            if not EMAIL_RE.match(emailv):
                return self.sendj({"error": "Please enter your registered email."}, 400)
            if c.execute("SELECT 1 FROM users WHERE email=?", (emailv,)).fetchone():
                code = f"{secrets.randbelow(900000) + 100000}"
                c.execute("INSERT INTO resets VALUES(?,?,?)",
                          (emailv, hashlib.sha256(code.encode()).hexdigest(), time.time() + 900))
                c.commit()
                send_email(emailv, f"{APP} reset code",
                           f"Your reset code is {code}. It expires in 15 minutes. Never share it.")
            return self.sendj({"message": "If that email is registered, a reset code has been sent. "
                                          "Enter the code and a new password below."})
        if p == "/api/reset":
            emailv = (d.get("email") or "").strip().lower()
            code = (d.get("code") or "").strip(); pw = d.get("password") or ""
            if not emailv or not code or len(pw) < 8:
                return self.sendj({"error": "Enter email, reset code and a new password (8+ characters)."}, 400)
            r = c.execute("SELECT * FROM resets WHERE email=? AND code=? AND expires>?",
                          (emailv, hashlib.sha256(code.encode()).hexdigest(), time.time())).fetchone()
            if not r: return self.sendj({"error": "Reset code is invalid or expired."}, 400)
            c.execute("UPDATE users SET pass=? WHERE email=?", (hashpw(pw), emailv))
            c.execute("DELETE FROM resets WHERE email=?", (emailv,)); c.commit()
            return self.sendj({"message": "Password reset. Please sign in."})
        u = self.user()
        if not u: return self.sendj({"error": "Please sign in."}, 401)
        if p == "/api/leads":
            job = (d.get("job") or "").strip()[:300]
            if not job: return self.sendj({"error": "Describe the job."}, 400)
            if contains_sensitive(job):
                return self.sendj({"error": "Do not enter phone numbers, bank details, passwords or codes."}, 400)
            if not d.get("consent"):
                return self.sendj({"error": "Confirm the customer consented to be contacted."}, 400)
            a = lead_assess(d.get("trade"), d.get("channel"), job, d.get("urgency"),
                            (d.get("preferred_time") or "").strip()[:60])
            fp = hashlib.sha256(f"{u['id']}|{job.lower()}|{a['channel']}".encode()).hexdigest()
            if c.execute("SELECT 1 FROM leads WHERE fingerprint=?", (fp,)).fetchone():
                return self.sendj({"error": "You have already saved this lead."}, 409)
            cur = c.execute("INSERT INTO leads(owner,trade,channel,job,urgency,preferred_time,status,score,band,reply_draft,fingerprint,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (u["id"],a["trade"],a["channel"],job,a["urgency"],a["preferred_time"],"New",a["score"],a["band"],a["reply_draft"],fp,time.time()))
            audit(c,u["email"],"lead_created",f"Lead #{cur.lastrowid} {a['band']} {a['score']}")
            notify(c,u["id"],f"Lead #{cur.lastrowid} {a['band']}",f"Score {a['score']}/100. Auto-reply draft ready (demo, not sent).")
            c.commit()
            result = send_email(u["email"], f"{APP} lead saved", f"Lead #{cur.lastrowid}: {a['band']} {a['score']}/100.")
            return self.sendj({"message": f"Lead saved to booking queue. Email update: {result}.", "id": cur.lastrowid, "assessment": a}, 201)
        if p == "/api/leads/status":
            lid=d.get("lead_id"); status=(d.get("status") or "").strip()
            if status not in LEAD_STATUSES: return self.sendj({"error":"Choose a valid status."},400)
            r=c.execute("SELECT * FROM leads WHERE id=?",(lid,)).fetchone()
            if not r: return self.sendj({"error":"Lead not found."},404)
            if r["owner"]!=u["id"] and u["role"] not in ("agent","admin"):
                return self.sendj({"error":"You can only update your own leads."},403)
            if r["status"] in ("Won","Lost"): return self.sendj({"error":f"{r['status']} leads cannot change status."},409)
            c.execute("UPDATE leads SET status=? WHERE id=?",(status,lid))
            audit(c,u["email"],"lead_status",f"Lead #{lid} {status}")
            notify(c,r["owner"],f"Lead #{lid} {status}",f"Booking queue updated in {APP}.")
            c.commit(); return self.sendj({"message":f"Lead #{lid} is now {status}.","status":status})
        if p == "/api/tickets":
            title = (d.get("title") or "").strip()[:300]
            channel = d.get("channel") if d.get("channel") in CHANNELS else "Portal"
            impact = d.get("impact") if d.get("impact") in ("person", "team", "organisation") else "team"
            if not title: return self.sendj({"error": "Enter a ticket title."}, 400)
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
            result = send_email(u["email"], f"{APP} ticket classified",
                                f"Ticket #{cur.lastrowid}: {a['category']['label']}, "
                                f"priority {a['priority']['label']}, SLA risk {a['sla_risk']}/100.")
            return self.sendj({"message": f"Ticket saved. Email update: {result}.",
                               "id": cur.lastrowid, "assessment": a}, 201)
        if p == "/api/tickets/status":
            tid = d.get("ticket_id"); status = (d.get("status") or "").strip()
            if status not in STATUSES:
                return self.sendj({"error": "Choose a valid status."}, 400)
            r = c.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
            if not r: return self.sendj({"error": "Ticket not found."}, 404)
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

if __name__ == "__main__":
    init()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), H).serve_forever()
