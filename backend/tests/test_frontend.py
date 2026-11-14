import re
import unittest
from pathlib import Path


class CaseFileStaticTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "app" / "static"
        self.html = (root / "case.html").read_text()
        self.js = (root / "case.js").read_text()
        self.css = (root / "case.css").read_text()

    def test_javascript_dom_ids_exist(self):
        html_ids = set(re.findall(r'\bid="([^"]+)"', self.html))
        js_ids = set(re.findall(r'\$\("([A-Za-z0-9_-]+)"\)', self.js))
        self.assertEqual(js_ids - html_ids, set())

    def test_untrusted_content_uses_text_nodes_not_html_execution(self):
        self.assertNotIn("innerHTML", self.js)
        self.assertNotIn("outerHTML", self.js)
        self.assertNotIn("document.write", self.js)
        self.assertNotIn("eval(", self.js)
        self.assertIn("node.textContent", self.js)

    def test_private_page_has_no_analytics_or_third_party_assets(self):
        self.assertNotIn("googletagmanager", self.html)
        self.assertNotIn("umami", self.html)
        self.assertNotIn("https://fonts", self.html)
        self.assertIn('name="robots" content="noindex,nofollow,noarchive"', self.html)

    def test_responsive_and_print_rules_exist(self):
        self.assertIn("@media(max-width:540px)", self.css)
        self.assertIn("@media print", self.css)


if __name__ == "__main__":
    unittest.main()
