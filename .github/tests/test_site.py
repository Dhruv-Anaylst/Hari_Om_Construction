"""Offline integrity checks for root-level static pages. No browser, HTTP or worker."""

import json
import re
import unittest
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://hariomconstruction.in"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = defaultdict(list)
        self.ids = []
        self.refs = []
        self.label = None
        self.fields = []
        self.collect = None
        self.text = defaultdict(str)
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        self.tags[tag].append(data)
        if "id" in data:
            self.ids.append(data["id"])
        for key in ("src", "href", "poster"):
            if key in data:
                self.refs.append(data[key])
        if tag == "label":
            self.label = ""
        if tag in ("input", "select", "textarea") and data.get("type") != "hidden":
            self.fields.append((data, self.label))
        if tag in ("title", "h1"):
            self.collect = tag

    def handle_endtag(self, tag):
        if tag == "label":
            self.label = None
        if tag == self.collect:
            self.collect = None

    def handle_data(self, data):
        if self.collect:
            self.text[self.collect] += data
        if self.label is not None:
            self.label += data


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p.name: Page(p) for p in ROOT.glob("*.html")}
        cls.public = set(cls.pages) - {"404.html"}
        cls.js = (ROOT / "site.js").read_text(encoding="utf-8")
        cls.files = (
            set(cls.pages)
            | {"site.js", "styles.css", "theme.js"}
            | {
                p.relative_to(ROOT).as_posix()
                for p in (ROOT / "images").rglob("*")
                if p.is_file()
            }
        )

    def check_ref(self, source, ref):
        self.assertTrue(ref and ref.strip(), source)
        link = urlsplit(ref)
        if link.scheme or link.netloc:
            if link.hostname != "hariomconstruction.in":
                return
        path = unquote(link.path).lstrip("/")
        if not link.path:
            target = source
        elif not path:
            target = "index.html"
        elif "." not in path:
            target = path.rstrip("/") + ".html"
        else:
            target = path
        self.assertIn(target, self.files, (source, ref))
        self.assertGreater((ROOT / target).stat().st_size, 0, target)
        if link.fragment and target in self.pages:
            self.assertIn(unquote(link.fragment), self.pages[target].ids, (source, ref))

    def test_links_assets_and_fragments(self):
        for name, page in self.pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), name)
            for ref in page.refs:
                with self.subTest(source=name, reference=ref):
                    self.check_ref(name, ref)
        self.assertIn("index.html", self.pages["404.html"].refs)

    def test_shared_navigation(self):
        # Read the literal data and hrefs only. Never evaluate the script.
        match = re.search(r"\bvar\s+navigation\s*=\s*(\[.*?\])\s*;", self.js, re.S)
        self.assertIsNotNone(
            match, "Update parser if the navigation declaration changes"
        )
        menu = json.loads(match.group(1))
        self.assertCountEqual(
            [href for _, href, _ in menu], self.public - {"index.html"}
        )
        for label, href, key in menu:
            self.assertTrue(label.strip())
            self.assertEqual(self.pages[href].tags["body"][0]["data-page"], key)
        for href in re.findall(r'href="([^"]+)"', self.js):
            if not href.startswith("'"):
                self.check_ref("index.html", href)
        for name in self.public:
            for tag in ("header", "footer"):
                self.assertTrue(
                    any(
                        "site-" + tag in item.get("class", "").split()
                        for item in self.pages[name].tags[tag]
                    ),
                    name,
                )

    def test_shared_asset_versions(self):
        for filename in ("site.js", "theme.js", "styles.css"):
            versions = set()
            for name, page in self.pages.items():
                if name == "404.html" and filename == "site.js":
                    continue
                refs = [
                    urlsplit(r)
                    for r in page.refs
                    if urlsplit(r).path.lstrip("/") == filename
                ]
                self.assertEqual(len(refs), 1, (name, filename))
                values = parse_qs(refs[0].query).get("v", [])
                self.assertEqual(len(values), 1, (name, filename))
                self.assertTrue(values[0].strip())
                versions.update(values)
            self.assertEqual(len(versions), 1, (filename, versions))

    def test_document_metadata_and_landmarks(self):
        titles = set()
        for name, page in self.pages.items():
            with self.subTest(page=name):
                self.assertTrue(page.tags["html"][0].get("lang"))
                for tag in ("title", "h1", "main"):
                    self.assertEqual(len(page.tags[tag]), 1, tag)
                title = page.text["title"].strip()
                self.assertTrue(title and page.text["h1"].strip())
                self.assertNotIn(title, titles)
                titles.add(title)
                meta = {
                    item.get("name"): item.get("content", "")
                    for item in page.tags["meta"]
                }
                self.assertIn("width=device-width", meta["viewport"])
                if name in self.public:
                    self.assertTrue(meta["description"].strip())
                for image in page.tags["img"]:
                    self.assertIn("alt", image)
                    if name == "gallery.html":
                        self.assertTrue(image["alt"].strip())

    def test_enquiry_controls_have_labels(self):
        for name in ("index.html", "careers.html", "contact.html"):
            page = self.pages[name]
            self.assertEqual(len(page.tags["form"]), 1, name)
            self.assertTrue(page.fields, name)
            names = set()
            for field, label in page.fields:
                self.assertTrue(label and label.strip(), (name, field.get("name")))
                self.assertTrue(field.get("name"))
                self.assertNotIn(field["name"], names)
                names.add(field["name"])

    def test_sitemap(self):
        tree = ElementTree.parse(ROOT / "sitemap.xml")
        self.assertEqual(tree.getroot().tag, NS + "urlset")
        locations = []
        for item in tree.findall(NS + "url"):
            locations.append(item.findtext(NS + "loc"))
            date.fromisoformat(item.findtext(NS + "lastmod"))
        expected = {
            ORIGIN + ("/" if name == "index.html" else "/" + Path(name).stem)
            for name in self.public
        }
        self.assertCountEqual(locations, expected)

    def test_robots(self):
        directives = [
            line.strip()
            for line in (ROOT / "robots.txt").read_text(encoding="utf-8").splitlines()
        ]
        for line in (
            "User-agent: *",
            "Allow: /",
            "Disallow: /office/",
            "Sitemap: " + ORIGIN + "/sitemap.xml",
        ):
            self.assertIn(line, directives)
        self.assertNotIn("Disallow: /", directives)


if __name__ == "__main__":
    unittest.main()
