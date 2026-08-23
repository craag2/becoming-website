import json
import struct
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
POST = ROOT / "blog" / "affirmations-for-stress-relief.html"
IMAGE = ROOT / "assets" / "images" / "blog" / "affirmations-for-stress-relief.png"


class PostParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []
        self.json_ld = []
        self._in_json_ld = False
        self._json_parts = []
        self.affirmation_cards = 0
        self.reflection_prompts = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"a", "link"} and attributes.get("href"):
            self.references.append(attributes["href"])
        if tag in {"img", "script"} and attributes.get("src"):
            self.references.append(attributes["src"])
        if tag == "script" and attributes.get("type") == "application/ld+json":
            self._in_json_ld = True
            self._json_parts = []
        classes = set(attributes.get("class", "").split())
        if tag == "article" and "affirmation-card" in classes:
            self.affirmation_cards += 1
        if tag == "p" and "affirmation-card-prompt" in classes:
            self.reflection_prompts += 1

    def handle_data(self, data):
        if self._in_json_ld:
            self._json_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in_json_ld:
            self.json_ld.append(json.loads("".join(self._json_parts)))
            self._in_json_ld = False


class StressReliefPostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = POST.read_text(encoding="utf-8")
        cls.parser = PostParser()
        cls.parser.feed(cls.html)

    def test_post_is_listed_once(self):
        self.assertEqual(
            (ROOT / "blog.html").read_text(encoding="utf-8").count(
                'href="blog/affirmations-for-stress-relief.html"'
            ),
            1,
        )
        self.assertEqual(
            (ROOT / "sitemap.xml").read_text(encoding="utf-8").count(
                "https://becomingdailyapp.com/blog/affirmations-for-stress-relief.html"
            ),
            1,
        )

    def test_structured_data_is_valid_json(self):
        self.assertEqual(len(self.parser.json_ld), 3)
        self.assertEqual(
            {item["@type"] for item in self.parser.json_ld},
            {"BlogPosting", "FAQPage", "BreadcrumbList"},
        )

    def test_all_local_references_resolve(self):
        missing = []
        for reference in self.parser.references:
            parsed = urlsplit(reference)
            if parsed.scheme or reference.startswith(("#", "mailto:")):
                continue
            path = ROOT / parsed.path.lstrip("/") if parsed.path.startswith("/") else POST.parent / parsed.path
            if not path.resolve().exists():
                missing.append(reference)
        self.assertEqual(missing, [])

    def test_affirmations_have_reflection_prompts(self):
        self.assertEqual(self.parser.affirmation_cards, 30)
        self.assertEqual(self.parser.reflection_prompts, 30)

    def test_social_image_dimensions(self):
        with IMAGE.open("rb") as image_file:
            self.assertEqual(image_file.read(8), b"\x89PNG\r\n\x1a\n")
            image_file.read(8)
            width, height = struct.unpack(">II", image_file.read(8))
        self.assertEqual((width, height), (1200, 630))


if __name__ == "__main__":
    unittest.main()
