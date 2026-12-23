import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_schemas as gl  # noqa: E402


class WpItemToPageTest(unittest.TestCase):
    def test_artikel_dengan_featured_media(self):
        item = {
            "link": "https://silicagel.id/apa-itu-silica-gel/",
            "title": {"rendered": "Apa Itu Silica Gel?"},
            "excerpt": {"rendered": "<p>Ringkasan.</p>"},
            "date": "2026-12-16T07:19:13",
            "modified": "2026-12-16T08:00:00",
            "_embedded": {"wp:featuredmedia": [{"source_url": "https://silicagel.id/x.webp"}]},
        }
        page = gl.wp_item_to_page(item)
        self.assertEqual(page["url"], "https://silicagel.id/apa-itu-silica-gel/")
        self.assertEqual(page["title"], {"rendered": "Apa Itu Silica Gel?"})
        self.assertEqual(page["date_published"], "2026-12-16T07:19:13")
        self.assertEqual(page["date_modified"], "2026-12-16T08:00:00")
        self.assertEqual(
            page["_embedded"]["wp:featuredmedia"][0]["source_url"], "https://silicagel.id/x.webp"
        )
        self.assertNotIn("is_legal", page)

    def test_kategori_tanpa_embedded_dan_tanggal(self):
        item = {"link": "https://silicagel.id/category/application/", "name": "Application", "description": "Kategori"}
        page = gl.wp_item_to_page(item)
        self.assertEqual(page["title"], "Application")
        self.assertEqual(page["summary"], "Kategori")
        self.assertIsNone(page["date_published"])
        self.assertIsNone(page["date_modified"])
        self.assertNotIn("_embedded", page)

    def test_artikel_membawa_id_kategori(self):
        item = {"link": "https://silicagel.id/a/", "title": {"rendered": "A"}, "categories": [10, 11]}
        page = gl.wp_item_to_page(item)
        self.assertEqual(page["categories"], [10, 11])

    def test_kategori_membawa_term_id_dan_parent(self):
        item = {"id": 11, "link": "https://silicagel.id/category/silica-gel-products/blue/", "name": "Blue", "parent": 10}
        page = gl.wp_item_to_page(item)
        self.assertEqual(page["term_id"], 11)
        self.assertEqual(page["parent"], 10)

    def test_field_rest_menyertakan_kategori(self):
        self.assertIn("categories", gl.POST_FIELDS.split(","))
        self.assertIn("id", gl.CAT_FIELDS.split(","))
        self.assertIn("parent", gl.CAT_FIELDS.split(","))


class CollectPagesTest(unittest.TestCase):
    def test_urutan_dan_jumlah(self):
        fake = {
            "pages": [{"link": "https://silicagel.id/about/", "title": {"rendered": "About"}}],
            "posts": [
                {"link": "https://silicagel.id/a/", "title": {"rendered": "A"}},
                {"link": "https://silicagel.id/b/", "title": {"rendered": "B"}},
            ],
            "categories": [{"link": "https://silicagel.id/category/application/", "name": "Application"}],
        }
        pages = gl.collect_pages(collection=lambda kind, fields: fake[kind])
        self.assertEqual(
            [p["url"] for p in pages],
            [
                "https://silicagel.id/about/",
                "https://silicagel.id/a/",
                "https://silicagel.id/b/",
                "https://silicagel.id/category/application/",
            ],
        )

    def test_item_tanpa_link_dilewati(self):
        pages = gl.collect_pages(collection=lambda kind, fields: [{"title": {"rendered": "X"}}])
        self.assertEqual(pages, [])


if __name__ == "__main__":
    unittest.main()
