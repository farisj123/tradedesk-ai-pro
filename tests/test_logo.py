import pathlib, unittest, xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[1]
class LogoTests(unittest.TestCase):
    def test_logo_wired(self):
        logo = ROOT / "static/logo.svg"
        ET.parse(logo)
        self.assertNotIn("<script", logo.read_text().lower())
        for f in ("static/index.html", "static/privacy.html", "static/manifest.webmanifest", "README.md"):
            self.assertIn("logo.svg", (ROOT / f).read_text(), f)
if __name__ == "__main__": unittest.main()
