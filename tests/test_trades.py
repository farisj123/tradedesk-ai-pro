import pathlib, unittest
import engine
ROOT = pathlib.Path(__file__).resolve().parent.parent
class Trades(unittest.TestCase):
    def test_hot_lead_reply(self):
        r = engine.lead_assess("Plumbing & heating","Missed call","Boiler install no heating","Emergency","today 4pm")
        self.assertEqual(r["band"],"Hot"); self.assertIn("sorry we missed your call", r["reply_draft"])
    def test_revenue(self):
        r = engine.revenue_calc(10,450,30)
        self.assertTrue(5800 < r["monthly_at_risk"] < 5900)
        self.assertIn("not a guarantee", r["note"])
    def test_gas_chat(self):
        self.assertIn("0800 111 999", engine.trade_chat("I smell gas"))
    def test_ui_trades_first(self):
        html = (ROOT/"static/index.html").read_text()
        for t in ("Never lose a job to a missed call","Auto-reply","Booking queue","revenue at risk","Five IT management activities"):
            self.assertIn(t, html)
        self.assertLess(html.index("Never lose"), html.index("Analytics dashboard"))
        self.assertNotIn("Models &amp; reports", html)
if __name__ == "__main__": unittest.main()
