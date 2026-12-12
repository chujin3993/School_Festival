from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urlsplit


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


class PageParser(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.in_nav = False
        self.nav_links = []
        self.shortcuts = []
        self.links = []
        self.ids = set()
        self.times = []
        self.booths = 0
        self.preparing_buttons = 0
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "nav":
            self.in_nav = True
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
            if self.in_nav and "brand" not in classes:
                self.nav_links.append(attrs["href"])
            if "shortcut-card" in classes:
                self.shortcuts.append(attrs["href"])
        if tag in ("link", "script"):
            self.links.append(attrs.get("href", attrs.get("src", "")))
        if tag == "time":
            self.times.append(attrs.get("datetime", ""))
        if tag == "article" and "booth-card" in classes:
            self.booths += 1
        if tag == "button" and "data-preparing" in attrs:
            self.preparing_buttons += 1

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_nav = False


class IntegratedNavigationTests(unittest.TestCase):
    def setUp(self):
        self.pages = {
            name: PageParser((ROOT / name).read_text(encoding="utf-8"))
            for name in (
                "index.html", "timetable.html", "booths.html",
                "rounds.html", "directions.html",
            )
        }

    def test_every_page_menu_and_home_shortcuts_link_to_real_pages(self):
        expected = list(self.pages)
        for name, parser in self.pages.items():
            with self.subTest(page=name):
                destinations = [
                    urlsplit(link).path or name for link in parser.nav_links
                ]
                self.assertEqual(expected, destinations)
        self.assertEqual(expected[1:], self.pages["index.html"].shortcuts)
        self.assertEqual(1, self.pages["index.html"].preparing_buttons)

    def test_links_assets_and_fragment_targets_exist(self):
        for name, parser in self.pages.items():
            for link in parser.links:
                with self.subTest(page=name, link=link):
                    target = urlsplit(link)
                    self.assertFalse(target.scheme or target.netloc)
                    path = target.path or name
                    self.assertTrue((ROOT / path).is_file())
                    if target.fragment:
                        self.assertIn(target.fragment, self.pages[path].ids)

    def test_separated_pages_preserve_booths_and_all_session_times(self):
        self.assertEqual(4, self.pages["booths.html"].booths)
        self.assertEqual(
            [
                "10:20", "10:45", "10:50", "11:15", "11:20", "11:45",
                "11:50", "12:15", "13:10", "13:35", "13:40", "14:05",
                "14:10", "14:35",
            ],
            self.pages["rounds.html"].times,
        )
        for name in ("timetable.html", "booths.html", "rounds.html", "directions.html"):
            with self.subTest(page=name):
                self.assertEqual(0, self.pages[name].preparing_buttons)


if __name__ == "__main__":
    unittest.main()
