import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.links = []
        self.text = []
        self.feed((ROOT / filename).read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"a", "link", "img"}:
            self.links.append(attributes)

    def handle_data(self, data):
        self.text.append(data)


class MyQuotesTests(unittest.TestCase):
    def test_contact_navigation_and_assets(self):
        for filename in ("support.html", "privacy.html"):
            with self.subTest(filename=filename):
                page = Page(filename)
                self.assertIn("My Quotes: Daily Motivation", page.text)
                self.assertIn("mailto:eigenpathco@gmail.com", [a.get("href") for a in page.links])
                self.assertEqual(
                    [a["href"] for a in page.links if a.get("rel") == "canonical"],
                    [f"https://www.becomingdailyapp.com/my-quotes/{filename}"],
                )
                self.assertEqual(
                    [a["href"] for a in page.links if a.get("aria-current") == "page"],
                    [filename],
                )
                local = set()
                for item in page.links:
                    url = urlsplit(item.get("href") or item["src"])
                    if not url.scheme:
                        local.add(url.path)
                        self.assertTrue((ROOT / url.path).is_file())
                self.assertEqual(local, {"support.html", "privacy.html", "styles.css", "icon.png"})

    def test_analytics_consent_and_feedback(self):
        text = " ".join(Page("privacy.html").text)
        for phrase in ("Privacy & Analytics → Share analytics", "off by default",
                       "turn it off at any time", "separate random ID", "Earlier test builds"):
            self.assertIn(phrase, text)

    def test_policy_discloses_data_flows(self):
        text = " ".join(Page("privacy.html").text)
        for term in ("Privacy Policy", "PostHog", "installation identifier", "feedback",
                     "mood check-ins", "one-time tips", "retention", "deletion"):
            self.assertIn(term, text)


if __name__ == "__main__":
    unittest.main()
