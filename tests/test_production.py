import json, os, pathlib, sys, tempfile, threading, unittest, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DATABASE_PATH", tempfile.mktemp(suffix=".db"))
for k in ("DATABASE_URL", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER",
          "WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "BREVO_API_KEY"):
    os.environ.pop(k, None)
import app, integrations
from http.server import ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.init()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def req(self, path, data=None, cookie=None, headers=None):
        r = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type": "application/json",
                     **({"Cookie": cookie} if cookie else {}), **(headers or {})},
            method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, resp.headers, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode()

    def test_no_demo_product(self):
        for f in ("static/index.html", "static/privacy.html", "static/app.js", "README.md"):
            text = (ROOT / f).read_text().lower()
            self.assertNotIn("demo", text, f)
            self.assertNotIn("simulated", text, f)
        code, _, _ = self.req("/api/signin", {"email": "demo@tradedeskai.app",
                                              "password": "DemoUser2026!"})
        self.assertEqual(code, 401)  # seeded account is gone

    def test_phone_normalisation_and_status(self):
        self.assertEqual(integrations.normalize_phone("07123 456789"), "+447123456789")
        self.assertEqual(integrations.normalize_phone("0044 20 7946 0000"), "+442079460000")
        self.assertEqual(integrations.normalize_phone("not a number"), "")
        status = integrations.integration_status()
        self.assertFalse(status["sms"]); self.assertFalse(status["whatsapp"])
        self.assertEqual(integrations.send_sms("07123456789", "hi"), "not_configured")

    def test_real_lead_flow_and_webhook(self):
        code, h, _ = self.req("/api/signup", {"name": "Real Trader",
            "email": "real@tradedesk.test", "password": "StrongPass2026!"})
        self.assertEqual(code, 201)
        cookie = h["Set-Cookie"].split(";")[0]
        code, _, body = self.req("/api/integrations", cookie=cookie)
        self.assertEqual(code, 200)
        self.assertFalse(json.loads(body)["integrations"]["sms"])
        # lead with customer contact, consent required
        lead = {"trade": "Plumbing & heating", "channel": "Missed call",
                "job": "Boiler install, no heating", "urgency": "Emergency",
                "customer_name": "Mrs Patel", "customer_phone": "07123 456789"}
        code, _, _ = self.req("/api/leads", lead, cookie)
        self.assertEqual(code, 400)  # no consent
        code, _, body = self.req("/api/leads", {**lead, "consent": True}, cookie)
        self.assertEqual(code, 201); lid = json.loads(body)["id"]
        # sending without provider keys is honest, not faked
        code, _, body = self.req("/api/leads/send",
                                 {"lead_id": lid, "channel": "sms"}, cookie)
        self.assertEqual(code, 503)
        self.assertEqual(json.loads(body)["status"], "not_configured")
        # settings + API key + missed-call webhook creates a real lead
        code, _, _ = self.req("/api/settings", {"business_name": "Patel Heating",
            "business_phone": "+442079460000", "auto_reply": True}, cookie)
        self.assertEqual(code, 200)
        code, _, body = self.req("/api/settings/api-key", {}, cookie)
        key = json.loads(body)["api_key"]
        code, _, body = self.req("/api/webhooks/missed-call",
            {"customer_phone": "07987654321", "job": "Burst pipe in kitchen",
             "urgency": "Emergency"}, headers={"X-TradeDesk-Key": key})
        self.assertEqual(code, 201)
        self.assertEqual(json.loads(body)["reply_status"], "not_configured")
        code, _, _ = self.req("/api/webhooks/missed-call", {"job": "x"},
                              headers={"X-TradeDesk-Key": "wrong"})
        self.assertEqual(code, 401)
        code, _, body = self.req("/api/leads", cookie=cookie)
        leads = json.loads(body)["leads"]
        self.assertGreaterEqual(len(leads), 2)
        self.assertTrue(any(l["source"] == "webhook" for l in leads))
        # sign-out revokes the session
        self.req("/api/signout", {}, cookie)
        code, _, _ = self.req("/api/leads", cookie=cookie)
        self.assertEqual(code, 401)

    def test_weak_password_rejected(self):
        code, _, _ = self.req("/api/signup", {"name": "Weak",
            "email": "weak@tradedesk.test", "password": "short"})
        self.assertEqual(code, 400)


if __name__ == "__main__":
    unittest.main()
