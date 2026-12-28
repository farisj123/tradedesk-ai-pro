import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "static/index.html").read_text()
CSS = (ROOT / "static/styles.css").read_text()
JS = (ROOT / "static/app.js").read_text()

class UiTests(unittest.TestCase):
    def test_itsm_five_activities(self):
        for name in ("IT Planning", "Solution Delivery", "IT Operations",
                     "Security &amp; Resilience", "Continual Improvement",
                     "Outcome · alignment", "Outcome · delivery",
                     "Outcome · support", "Outcome · readiness", "Outcome · value",
                     "IT roadmap", "Live service", "Closed incident",
                     "Readiness report", "Measured results"):
            self.assertIn(name, HTML)

    def test_mobile_and_accessibility(self):
        self.assertIn('name="viewport"', HTML)
        self.assertIn('class="skip"', HTML)
        self.assertIn('aria-live="polite"', HTML)
        for token in ("@media(max-width:680px)", "@media(max-width:380px)",
                      "min-height:44px", "overflow-x:auto",
                      "prefers-reduced-motion", ":focus-visible"):
            self.assertIn(token, CSS)

    def test_no_raw_json_ui(self):
        # Results are rendered as cards/summaries, not dumped JSON.
        self.assertNotIn("textContent = JSON", JS)
        self.assertNotIn(", null, 2)", JS)
        for token in ("classifyHtml", "reportHtml", "forecastHtml", "topRisks"):
            self.assertIn(token, JS)
        self.assertIn('id="topRisks"', HTML)

    def test_all_interactive_ids_present(self):
        for element_id in ("kpis", "charts", "trend", "forecast", "classifyForm",
                           "saveBtn", "classifyOut", "leadForm", "leadOut", "leadList", "revenueForm", "revenueOut", "reportBtn",
                           "reportOut", "ticketList", "datasetList", "signupForm",
                           "signinForm", "forgotForm", "resetForm", "authOut",
                           "chatForm", "chatOut", "me", "signinBtn", "signupBtn",
                           "signoutBtn"):
            self.assertIn(f'id="{element_id}"', HTML, element_id)
            self.assertIn(element_id, JS, element_id)

if __name__ == "__main__":
    unittest.main()
