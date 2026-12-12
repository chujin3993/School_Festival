from html.parser import HTMLParser
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))


class DirectionsPageTests(unittest.TestCase):
    def setUp(self):
        self.directions = (ROOT / "directions.html").read_text(encoding="utf-8")
        self.index = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_all_required_locations_are_present(self):
        locations = [
            "체육관 2층 대강당(마소홀)",
            "실습동 1층 조리실습실",
            "실습동 2층 미디어 제작실",
            "스마트팜 온실",
            "본관 3층 AI랩",
            "급식실",
        ]
        for location in locations:
            with self.subTest(location=location):
                self.assertIn(location, self.directions)

    def test_map_placeholder_is_text_only(self):
        self.assertIn("교내 약도 이미지는 추후 추가됩니다.", self.directions)
        parser = ImageParser()
        parser.feed(self.directions)
        self.assertEqual([], parser.images)

    def test_visit_guidance_is_present(self):
        self.assertIn("외부인은 본관 1층 안내 데스크에서 방문증을 수령해 주세요.", self.directions)
        self.assertIn("학부모 참관이 가능합니다.", self.directions)

    def test_navigation_links_to_directions_page(self):
        timetable = (ROOT / "timetable.html").read_text(encoding="utf-8")
        for page in (self.index, self.directions, timetable):
            with self.subTest(page=page[:40]):
                self.assertIn('href="directions.html"', page)
        self.assertIn('href="timetable.html"', self.directions)

    def test_application_does_not_offer_experience_application(self):
        forbidden = ("신청하기", "체험 신청", "신청 링크")
        for text in forbidden:
            with self.subTest(text=text):
                self.assertNotIn(text, self.directions)


if __name__ == "__main__":
    unittest.main()
