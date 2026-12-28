import json, os, sys, tempfile, threading, unittest, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["DATABASE_PATH"] = tempfile.mktemp(suffix=".db")
import engine, app
from http.server import ThreadingHTTPServer

class EngineTests(unittest.TestCase):
    def test_classify_vpn(self):
        r = engine.classify("VPN drops for whole team", "Portal", "organisation")
        self.assertEqual(r["category"]["label"], "Network & VPN")
        self.assertGreaterEqual(r["sla_risk"], 70)
    def test_models_and_analytics(self):
        m = engine.model_metrics(); a = engine.analytics()
        self.assertEqual(a["total"], 240)
        for k in ("category", "queue", "priority"):
            self.assertGreater(m[k]["accuracy_pct"], 50)
        self.assertIn("id,title", engine.report_csv())
    def test_sensitive_and_chat(self):
        self.assertTrue(engine.contains_sensitive("call 07123456789 password: x"))
        self.assertIn("CC BY 4.0", engine.chat_answer("kaggle licence?"))
        self.assertIn("Never share", engine.chat_answer("password?"))
    def test_datasets_licensed(self):
        licences = {d["licence"] for d in engine.DATASETS}
        self.assertIn("CC BY 4.0", licences); self.assertTrue(any("CC0" in x for x in licences))

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.init(); cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def req(self, path, data=None, cookie=None):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type": "application/json", **({"Cookie": cookie} if cookie else {})},
            method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, resp.headers, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode()
    def test_flow_privacy(self):
        code, _, body = self.req("/api/dashboard"); self.assertEqual(code, 200)
        self.assertIn("analytics", body)
        code, _, _ = self.req("/api/tickets"); self.assertEqual(code, 401)
        code, h, _ = self.req("/api/signin", {"email": "demo@tradedeskai.app", "password": "DemoUser2026!"})
        self.assertEqual(code, 200); cookie = h["Set-Cookie"].split(";")[0]
        code, _, body = self.req("/api/tickets", {"title": "Outlook not sending email",
            "channel": "Email", "impact": "team"}, cookie)
        self.assertEqual(code, 201); tid = json.loads(body)["id"]
        code, _, _ = self.req("/api/tickets", {"title": "Outlook not sending email",
            "channel": "Email", "impact": "team"}, cookie); self.assertEqual(code, 409)
        code, _, _ = self.req("/api/tickets", {"title": "call 07123456789"}, cookie)
        self.assertEqual(code, 400)
        code, _, _ = self.req("/api/audit", cookie=cookie); self.assertEqual(code, 403)
        code, _, body = self.req("/api/report.csv", cookie=cookie)
        self.assertEqual(code, 200); self.assertIn("category", body)
        code, _, _ = self.req("/api/tickets/status", {"ticket_id": tid, "status": "Resolved"}, cookie)
        self.assertEqual(code, 200)
        code, _, _ = self.req("/api/tickets/status", {"ticket_id": tid, "status": "Triaged"}, cookie)
        self.assertEqual(code, 409)
    def test_logo_privacy_pages(self):
        for path in ("/", "/privacy", "/logo.svg", "/manifest.webmanifest"):
            code, _, body = self.req(path); self.assertEqual(code, 200, path)
            self.assertIn("TradeDesk", body)
if __name__ == "__main__": unittest.main()
