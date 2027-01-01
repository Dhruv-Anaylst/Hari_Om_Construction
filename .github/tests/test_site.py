"""Offline integrity checks for root-level static pages. No browser, HTTP or worker."""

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
        self.in_menu = False
        self.menu = []
        self.menu_text = None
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
        if tag == "nav":
            self.in_menu = data.get("id") == "nav"
        if self.in_menu and tag == "a":
            self.menu_text = []
            self.menu.append((data, self.menu_text))
        for key in ("src", "href", "poster"):
            if key in data:
                self.refs.append(data[key])
        if tag == "label":
            self.label = []
        if tag in ("input", "select", "textarea") and data.get("type") != "hidden":
            self.fields.append((data, self.label))
        if tag in ("title", "h1"):
            self.collect = tag

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_menu = False
        if tag == "a":
            self.menu_text = None
        if tag == "label":
            self.label = None
        if tag == self.collect:
            self.collect = None

    def handle_data(self, data):
        if self.collect:
            self.text[self.collect] += data
        if self.label is not None:
            self.label.append(data)
        if self.menu_text is not None:
            self.menu_text.append(data)


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p.name: Page(p) for p in ROOT.glob("*.html")}
        cls.public = set(cls.pages) - {"404.html"}
        cls.files = (
            set(cls.pages)
            | {p.name for p in ROOT.glob("favicon.*") if p.is_file()}
            | {"site.js", "styles.css", "theme.js", "output/pdf/Hari-Om-Construction-Profile.pdf"}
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

    def test_search_icon(self):
        icon = (ROOT / "favicon.png").read_bytes()
        self.assertEqual(icon[:8], b"\x89PNG\r\n\x1a\n")
        width = int.from_bytes(icon[16:20], "big")
        height = int.from_bytes(icon[20:24], "big")
        self.assertEqual(width, height)
        self.assertGreaterEqual(width, 112)  # Also serves as the organization logo.
        self.assertEqual((ROOT / "favicon.ico").read_bytes()[:4], b"\x00\x00\x01\x00")
        for name, page in self.pages.items():
            with self.subTest(page=name):
                icons = [tag for tag in page.tags["link"] if tag.get("rel") == "icon"]
                self.assertEqual(len(icons), 1)
                self.assertEqual(icons[0]["href"].lstrip("/"), "favicon.png")
                self.assertEqual(icons[0]["type"], "image/png")
                self.assertEqual(icons[0]["sizes"], f"{width}x{height}")

    def test_shared_navigation(self):
        for name in self.public:
            page = self.pages[name]
            self.assertCountEqual([a["href"] for a, _ in page.menu], self.public, name)
            current = []
            for anchor, label in page.menu:
                self.assertTrue("".join(label).strip(), (name, anchor))
                if anchor.get("aria-current") == "page":
                    current.append(anchor["href"])
            self.assertEqual(current, [name])
            key = "home" if name == "index.html" else Path(name).stem
            self.assertEqual(page.tags["body"][0]["data-page"], key)
            for tag in ("header", "footer"):
                self.assertTrue(
                    any(
                        tag in item.get("class", "").split()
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

    def test_shared_links_point_to_the_public_page(self):
        for name in self.public:
            with self.subTest(page=name):
                tags = self.pages[name].tags
                expected = ORIGIN + ("/" if name == "index.html" else "/" + Path(name).stem)
                canonical = [
                    link.get("href") for link in tags["link"] if link.get("rel") == "canonical"
                ]
                self.assertEqual(canonical, [expected])
                fields = defaultdict(list)
                for meta in tags["meta"]:
                    fields[meta.get("property") or meta.get("name")].append(
                        meta.get("content", "").strip()
                    )
                self.assertEqual(fields["og:url"], [expected])
                self.assertEqual(fields["twitter:card"], ["summary_large_image"])
                for field in ("og:title", "og:description", "og:image", "og:image:alt"):
                    self.assertEqual(len(fields[field]), 1, field)
                    self.assertTrue(fields[field][0], field)
                image = fields["og:image"][0]
                self.assertTrue(image.startswith(ORIGIN + "/images/"), image)
                self.check_ref(name, image)

    def test_contact_shortcuts_preserve_enquiry(self):
        page = self.pages["contact.html"]
        for name in ("head-quote", "enquiry-jump"):
            links = [a for a in page.tags["a"] if name in a.get("class", "").split()]
            self.assertEqual([a["href"] for a in links], ["#enquiry"])
        form, = page.tags["form"]
        self.assertEqual(form["id"], "enquiry")
        self.assertEqual(form["tabindex"], "-1")
        self.assertIn(form["aria-labelledby"], page.ids)

    def test_enquiry_controls_have_labels(self):
        for name in ("index.html", "careers.html", "contact.html"):
            page = self.pages[name]
            self.assertEqual(len(page.tags["form"]), 1, name)
            self.assertTrue(page.fields, name)
            names = {}
            for field, label in page.fields:
                caption = "".join(label or []).strip() or field.get("aria-label", "").strip()
                self.assertTrue(caption, (name, field.get("name")))
                if "readonly" in field and "hidden" in field:
                    # The fallback for copying the brief is output only.
                    continue
                self.assertTrue(field.get("name"))
                values = names.setdefault(field["name"], set())
                if field.get("type") == "radio":
                    self.assertTrue(field.get("value"))
                    self.assertNotIn(None, values)
                    self.assertNotIn(field["value"], values)
                    values.add(field["value"])
                else:
                    self.assertFalse(values, (name, field["name"]))
                    values.add(None)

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
