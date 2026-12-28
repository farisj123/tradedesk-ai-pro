"""TradeDesk AI engine: Kaggle-schema ticket analytics + pure-Python models.

Copyright (c) 2026 Faris Ali Javed. All rights reserved.
Dataset design follows licensed Kaggle schemas (see data/README.md):
Customer IT Support - Ticket Dataset (CC BY 4.0, Tobias Bueck),
ITSM Dataset (CC0), Incident Response Log / ServiceNow (CC0).
Bundled rows are original synthetic sample data in those schemas, labelled
as sample; no Kaggle rows, real customers or personal data are included.
Text is scored locally; nothing is sent to external AI services.
"""
import csv, hashlib, io, math, re
from collections import Counter, defaultdict

CATEGORIES = ("Account & Access", "Network & VPN", "Hardware", "Software & Apps",
              "Email & Collaboration", "Security", "Service Outage", "How-To & Training")
QUEUES = ("IT Support", "Technical Support", "Product Support", "Security",
          "Service Outages and Maintenance", "Customer Service")
CHANNELS = ("Portal", "Email", "Chat", "Phone", "Walk-up")
PRIORITIES = ("Low", "Medium", "High", "Critical")

DATASETS = [
    {"name": "Customer IT Support - Ticket Dataset", "author": "Tobias Bueck",
     "licence": "CC BY 4.0", "url": "https://www.kaggle.com/datasets/tobiasbueck/multilingual-customer-support-tickets",
     "use": "Schema for queue / priority / type / tags classification; attribution required."},
    {"name": "ITSM Dataset", "author": "swapniljadhav96", "licence": "CC0: Public Domain",
     "url": "https://www.kaggle.com/datasets/swapniljadhav96/itsm-dataset",
     "use": "Synthetic ITSM schema for volume, channel and resolution analytics."},
    {"name": "Incident Response Log (ServiceNow)", "author": "Vipul Shinde",
     "licence": "CC0: Public Domain", "url": "https://www.kaggle.com/datasets/vipulshinde/incident-response-log",
     "use": "Anonymised incident event-log schema for SLA / reopen analysis."},
]

# Original synthetic sample tickets in the Kaggle schemas above (labelled sample).
_T = [
 ("Cannot sign in after password reset", "Account & Access", "IT Support", "High", 4),
 ("MFA prompt loops on new phone", "Account & Access", "IT Support", "Medium", 6),
 ("Locked out of finance system", "Account & Access", "Technical Support", "High", 3),
 ("New starter account not created", "Account & Access", "IT Support", "Medium", 8),
 ("VPN drops every ten minutes", "Network & VPN", "Technical Support", "High", 5),
 ("Office wifi dead zone on floor two", "Network & VPN", "IT Support", "Medium", 12),
 ("Remote desktop cannot reach server", "Network & VPN", "Technical Support", "High", 6),
 ("Slow network for whole team", "Network & VPN", "Service Outages and Maintenance", "Critical", 2),
 ("Laptop battery swelling", "Hardware", "IT Support", "High", 24),
 ("Broken monitor flickering", "Hardware", "IT Support", "Low", 48),
 ("Printer jam and toner error", "Hardware", "Customer Service", "Low", 24),
 ("Docking station not charging laptop", "Hardware", "IT Support", "Medium", 24),
 ("Excel crashes opening large file", "Software & Apps", "Product Support", "Medium", 12),
 ("CRM update failed to install", "Software & Apps", "Product Support", "High", 8),
 ("Browser extension blocks portal", "Software & Apps", "Technical Support", "Low", 24),
 ("Payroll app error on submit", "Software & Apps", "Product Support", "Critical", 4),
 ("Outlook not sending email", "Email & Collaboration", "IT Support", "High", 4),
 ("Teams meeting audio echo", "Email & Collaboration", "Customer Service", "Low", 24),
 ("Shared mailbox permissions missing", "Email & Collaboration", "IT Support", "Medium", 8),
 ("Calendar invites going to spam", "Email & Collaboration", "Technical Support", "Medium", 12),
 ("Suspicious phishing email reported", "Security", "Security", "Critical", 1),
 ("Malware alert on workstation", "Security", "Security", "Critical", 2),
 ("USB device blocked by policy", "Security", "Security", "Low", 24),
 ("Possible account compromise sign in abroad", "Security", "Security", "Critical", 1),
 ("Whole site system outage", "Service Outage", "Service Outages and Maintenance", "Critical", 1),
 ("Payment service down for customers", "Service Outage", "Service Outages and Maintenance", "Critical", 2),
 ("Intermittent portal outage", "Service Outage", "Technical Support", "High", 4),
 ("How to request software licence", "How-To & Training", "Customer Service", "Low", 48),
 ("Training for new dashboard", "How-To & Training", "Customer Service", "Low", 72),
 ("Guide to set up email signature", "How-To & Training", "Customer Service", "Low", 48),
]
def sample_tickets(n=240):
    rows = []
    for i in range(n):
        title, cat, queue, pri, sla = _T[i % len(_T)]
        suffix = ("", " for finance team", " in head office", " after update",
                  " for new starter", " on laptop", " again today", " for remote worker")[i % 8]
        rows.append({"id": i + 1, "title": title + suffix, "category": cat, "queue": queue,
                     "priority": pri, "channel": CHANNELS[i % len(CHANNELS)],
                     "sla_hours": sla, "resolution_hours": round(sla * (0.4 + (i % 7) * 0.18), 1),
                     "reopened": i % 11 == 0, "satisfaction": 3 + (i % 3),
                     "day": f"2026-12-{(i % 28) + 1:02d}", "source": "synthetic sample"})
    return rows

SAMPLE = sample_tickets()
_WORD = re.compile(r"[a-z][a-z\-]{2,}")
def _tokens(text):
    return _WORD.findall((text or "").lower())

class TextClassifier:
    """Centroid text classifier (pure Python, explainable, no external AI)."""
    def __init__(self):
        self.docs = Counter(); self.words = defaultdict(Counter)
    def fit(self, rows, label):
        for r in rows:
            self.docs[r[label]] += 1
            for w in set(_tokens(r["title"])):
                self.words[r[label]][w] += 1
        return self
    def predict(self, text):
        toks = set(_tokens(text)); scores = {}
        for label, count in self.docs.items():
            # share of this label's tickets containing each word, averaged
            scores[label] = (sum(self.words[label][w] / count for w in toks) / max(len(toks), 1)
                             if toks else 0)
        best = max(scores, key=scores.get)
        exps = {k: math.exp(v * 8) for k, v in scores.items()}
        conf = round(100 * exps[best] / sum(exps.values()))
        ranked = sorted(scores, key=scores.get, reverse=True)
        return {"label": best, "confidence": conf,
                "alternatives": [{"label": k, "confidence": round(100 * exps[k] / sum(exps.values()))}
                                  for k in ranked[1:4]]}

_CAT = TextClassifier().fit(SAMPLE, "category")
_QUEUE = TextClassifier().fit(SAMPLE, "queue")
_PRI = TextClassifier().fit(SAMPLE, "priority")

def model_metrics():
    """Deterministic 80/20 hold-out metrics on the labelled sample set."""
    test = [r for r in SAMPLE if int(hashlib.md5(str(r["id"]).encode()).hexdigest(), 16) % 5 == 0]
    train = [r for r in SAMPLE if r not in test]
    out = {}
    for label in ("category", "queue", "priority"):
        m = TextClassifier().fit(train, label)
        correct = sum(m.predict(r["title"])["label"] == r[label] for r in test)
        out[label] = {"accuracy_pct": round(100 * correct / len(test), 1),
                      "test_rows": len(test), "train_rows": len(train)}
    return out

_URGENT = ("outage", "down", "phishing", "malware", "compromise", "cannot sign in",
           "locked out", "payroll", "whole", "customers", "urgent", "security breach")
def classify(title, channel="Portal", impact="team"):
    title = (title or "").strip()
    cat, queue, pri = _CAT.predict(title), _QUEUE.predict(title), _PRI.predict(title)
    text = title.lower()
    risk = {"Low": 20, "Medium": 45, "High": 70, "Critical": 92}[pri["label"]]
    reasons = [f"Category model: {cat['label']} ({cat['confidence']}% confidence)",
               f"Queue model: {queue['label']} ({queue['confidence']}%)",
               f"Priority model: {pri['label']} ({pri['confidence']}%)"]
    for w in _URGENT:
        if w in text:
            risk = min(100, risk + 6); reasons.append(f"Urgency signal: '{w}'")
    if impact == "organisation":
        risk = min(100, risk + 10); reasons.append("Organisation-wide impact")
    elif impact == "team":
        risk = min(100, risk + 4); reasons.append("Team impact")
    sla = {"Low": 48, "Medium": 12, "High": 4, "Critical": 1}[pri["label"]]
    return {"category": cat, "queue": queue, "priority": pri, "sla_risk": risk,
            "sla_target_hours": sla, "channel": channel, "reasons": reasons,
            "next_steps": [f"Route to {queue['label']}", f"Respond within {sla}h SLA target",
                           "Confirm impact and workaround with the reporter",
                           "Never ask for passwords or MFA codes"]}

def analytics(rows=None):
    rows = rows or SAMPLE
    def counts(key):
        c = Counter(r[key] for r in rows)
        return [{"label": k, "count": v, "pct": round(100 * v / len(rows), 1)}
                for k, v in c.most_common()]
    breaches = [r for r in rows if r["resolution_hours"] > r["sla_hours"]]
    by_day = Counter(r["day"] for r in rows)
    return {
        "total": len(rows), "by_category": counts("category"), "by_queue": counts("queue"),
        "by_priority": counts("priority"), "by_channel": counts("channel"),
        "sla_breach_pct": round(100 * len(breaches) / len(rows), 1),
        "avg_resolution_hours": round(sum(r["resolution_hours"] for r in rows) / len(rows), 1),
        "reopen_pct": round(100 * sum(r["reopened"] for r in rows) / len(rows), 1),
        "avg_satisfaction": round(sum(r["satisfaction"] for r in rows) / len(rows), 2),
        "trend": [{"day": d, "count": by_day[d]} for d in sorted(by_day)],
        "top_risks": sorted(
            [{"category": c, "breaches": sum(1 for r in breaches if r["category"] == c)}
             for c in CATEGORIES], key=lambda x: -x["breaches"])[:4],
    }

def forecast(rows=None, days=7):
    a = analytics(rows); daily = a["total"] / max(len(a["trend"]), 1)
    critical_pct = next((r["pct"] for r in a["by_priority"]
                         if r["label"] == "Critical"), 0)
    return {"expected_tickets_next_%d_days" % days: round(daily * days),
            "expected_critical": round(daily * days * critical_pct / 100),
            "note": "Estimate from sample trend only — not a promise."}

def report_csv(rows=None):
    rows = rows or SAMPLE
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["id", "title", "category", "queue", "priority", "channel",
                "sla_hours", "resolution_hours", "reopened", "satisfaction", "day", "source"])
    for r in rows:
        w.writerow([r[k] for k in ("id", "title", "category", "queue", "priority", "channel",
                    "sla_hours", "resolution_hours", "reopened", "satisfaction", "day", "source")])
    return buf.getvalue()

_SENSITIVE = re.compile(r"(\b\d{10,}\b|password\s*[:=]|otp\s*[:=]|\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b|sort code|account number)", re.I)
def contains_sensitive(text):
    return bool(_SENSITIVE.search(text or ""))

def chat_answer(msg):
    m = (msg or "").lower()
    if "password" in m or "mfa" in m:
        return "Never share passwords or MFA codes. Use the official reset page or contact IT Support."
    if "kaggle" in m or "dataset" in m or "licence" in m or "license" in m:
        return ("TradeDesk uses licensed Kaggle dataset schemas: Customer IT Support (CC BY 4.0, "
                "Tobias Bueck), ITSM Dataset (CC0) and Incident Response Log (CC0). "
                "Bundled rows are labelled synthetic sample data; see the Datasets section for attribution.")
    if "model" in m or "accuracy" in m:
        mm = model_metrics()
        return (f"Hold-out accuracy on the labelled sample: category {mm['category']['accuracy_pct']}%, "
                f"queue {mm['queue']['accuracy_pct']}%, priority {mm['priority']['accuracy_pct']}%. "
                "Sample metrics only — retrain on your own licensed export before real use.")
    if "sla" in m:
        return "SLA risk combines predicted priority, urgency words and impact. Critical tickets target a 1-hour response."
    return "Ask me about datasets, models, SLA risk, or paste a ticket title in the classifier. I never ask for passwords."

# --- UK trades missed-call problem -> solution (original, simulated demo) ---
TRADES = ("Plumbing & heating", "Electrical", "Roofing", "Drainage",
          "Building", "Locksmith", "Landscaping")
LEAD_CHANNELS = ("Missed call", "SMS", "WhatsApp", "Web chat", "Email")
URGENCIES = ("Emergency", "Today", "This week", "Quote only")
LEAD_STATUSES = ("New", "Replied", "Booked", "Won", "Lost")
_HIGH_VALUE = ("boiler", "rewire", "extension", "roof replacement", "no heating",
               "burst", "flood", "consumer unit", "bathroom", "kitchen")
def lead_assess(trade, channel, job, urgency, preferred_time=""):
    trade = trade if trade in TRADES else TRADES[0]
    channel = channel if channel in LEAD_CHANNELS else "Missed call"
    urgency = urgency if urgency in URGENCIES else "Today"
    job = (job or "").strip()[:300]
    score = {"Emergency": 45, "Today": 32, "This week": 20, "Quote only": 10}[urgency]
    reasons = [f"{urgency} urgency"]
    if channel == "Missed call":
        score += 18; reasons.append("Missed call — reply fast before they ring the next number")
    low = job.lower()
    for w in _HIGH_VALUE:
        if w in low:
            score += 14; reasons.append(f"High-value signal: {w}"); break
    if preferred_time:
        score += 8; reasons.append("Customer gave a preferred time")
    score = min(100, score)
    band = "Hot" if score >= 70 else "Warm" if score >= 45 else "Cool"
    reply = (f"Hi, sorry we missed your call — this is your local {trade.lower()} team. "
             f"We can help with: {job or 'your job'}. "
             + (f"Is {preferred_time} still good for a visit or call-back? " if preferred_time
                else "What time suits you today for a quick call-back? ")
             + "Reply here and we will book you in. (Demo draft — no message sent.)")
    return {"trade": trade, "channel": channel, "job": job, "urgency": urgency,
            "preferred_time": (preferred_time or "")[:60], "score": score, "band": band,
            "reasons": reasons, "reply_draft": reply,
            "next_steps": ["Send the auto-reply draft within 60 seconds",
                           "Call back hot leads first", "Confirm booking time in writing",
                           "Never ask for bank details or passwords"]}
def revenue_calc(missed_per_week, avg_job_value, conversion_pct, recovered_pct=50):
    def num(v, lo, hi, default):
        try: return max(lo, min(hi, float(v)))
        except Exception: return default
    missed = num(missed_per_week, 0, 500, 10); value = num(avg_job_value, 0, 50000, 450)
    conv = num(conversion_pct, 0, 100, 30); rec = num(recovered_pct, 0, 100, 50)
    at_risk = missed * 4.33 * value * conv / 100
    return {"missed_per_week": missed, "avg_job_value": value, "conversion_pct": conv,
            "recovered_pct": rec, "monthly_at_risk": round(at_risk),
            "monthly_recoverable": round(at_risk * rec / 100),
            "yearly_recoverable": round(at_risk * rec / 100 * 12),
            "note": "Estimate only, not a guarantee. Example market context from the idea: "
                    "a boiler install averages about £2,820."}
def trade_chat(msg):
    m = (msg or "").lower()
    if "gas" in m and ("smell" in m or "leak" in m):
        return "Leave the property now, do not touch switches, call National Gas Emergency 0800 111 999. Only Gas Safe engineers work on gas."
    if "boiler" in m or "heating" in m:
        return "No heating is a hot lead: auto-reply in 60 seconds, offer today/tomorrow slots, Gas Safe only for gas work."
    if "missed" in m or "call" in m:
        return "TradeDesk drafts an instant reply for every missed call, scores the lead, and queues booking hottest-first."
    if "price" in m or "cost" in m or "revenue" in m:
        return "Use the revenue calculator: missed calls × average job value × conversion = money at risk each month (estimate only)."
    return None
