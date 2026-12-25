"""Uji cepat schema_builder.py tanpa jaringan.

Jalankan: python3 -m unittest discover -s tests -v
"""

import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import schema_builder as sb  # noqa: E402
from schema_builder import (  # noqa: E402
    DEFAULT_IMAGE,
    FALLBACK_DATE,
    LOGO_URL,
    build_schema_for_page,
    classify_page,
    enrich_category_images,
    norm_url,
)

D = "https://silicagel.id"


def page(url, title="Judul", summary="Ringkasan", **extra):
    data = {"url": url, "title": title, "summary": summary}
    data.update(extra)
    return data


def nodes(schema, node_type):
    return [n for n in schema["@graph"] if n["@type"] == node_type]


class ClassifyTest(unittest.TestCase):
    def test_jenis_halaman(self):
        kasus = {
            f"{D}/": "home",
            f"{D}/kalkulator-silica-gel-dan-desiccant/": "webapp",
            f"{D}/price-list-products/": "price_list",
            f"{D}/category/silica-gel-products/silica-gel-white/": "category",
            f"{D}/silica-gel-white/": "article",
            f"{D}/bio-based-desiccant/": "article",
            f"{D}/container-desiccant/": "article",
            f"{D}/apa-itu-silica-gel/": "article",
            f"{D}/articles/": "archive",
            f"{D}/hubungi-kami/": "static",
            f"{D}/kebijakan-privasi/": "static",
            f"{D}/disclaimer/": "static",
        }
        for url, harapan in kasus.items():
            self.assertEqual(classify_page(norm_url(url), {}), harapan, url)

    def test_kategori_bernama_kalkulator_tetap_kategori(self):
        url = f"{D}/category/guide-tips/kalkulator-kelembapan/"
        self.assertEqual(classify_page(norm_url(url), {}), "category")

    def test_flag_is_legal(self):
        self.assertEqual(classify_page(f"{D}/halaman-lain/", {"is_legal": True}), "static")


class BuildSchemaTest(unittest.TestCase):
    def test_organization_punya_logo_dan_image(self):
        for url in (f"{D}/", f"{D}/silica-gel-white/", f"{D}/category/application/"):
            org = build_schema_for_page(page(url))["@graph"][0]
            self.assertEqual(org["logo"], {"@type": "ImageObject", "url": LOGO_URL}, url)
            self.assertEqual(org["image"], DEFAULT_IMAGE, url)
            self.assertNotEqual(org["logo"]["url"], org["image"])

    def test_setiap_node_konten_punya_image(self):
        for url in (
            f"{D}/",
            f"{D}/price-list-products/",
            f"{D}/category/application/",
            f"{D}/silica-gel-white/",
            f"{D}/kalkulator-silica-gel-dan-desiccant/",
        ):
            for n in build_schema_for_page(page(url))["@graph"]:
                t = n["@type"] if isinstance(n["@type"], str) else "+".join(n["@type"])
                if t in ("WebSite", "BreadcrumbList"):
                    continue
                self.assertTrue(n.get("image"), f"{t} di {url} tanpa image")

    def test_beranda_tanpa_breadcrumb(self):
        s = build_schema_for_page(page(f"{D}/"))
        self.assertEqual(nodes(s, "BreadcrumbList"), [])
        self.assertEqual(len(s["@graph"]), 4)  # + FAQPage beranda
        self.assertEqual(len(nodes(s, "FAQPage")), 1)

    def test_organization_punya_sameas(self):
        for url in (f"{D}/", f"{D}/silica-gel-white/", f"{D}/articles/"):
            org = build_schema_for_page(page(url))["@graph"][0]
            self.assertGreaterEqual(len(org.get("sameAs") or []), 2, url)
            self.assertTrue(all(x.startswith("https://") for x in org["sameAs"]))

    def test_homepage_faqpage_sesuai_konten(self):
        s = build_schema_for_page(page(f"{D}/"))
        faq = nodes(s, "FAQPage")[0]
        self.assertEqual(faq["@id"], f"{D}/#faq")
        items = faq["mainEntity"]
        self.assertEqual(len(items), 3)
        for q in items:
            self.assertEqual(q["@type"], "Question")
            self.assertTrue(q["name"].endswith("?"))
            self.assertEqual(q["acceptedAnswer"]["@type"], "Answer")
            self.assertGreater(len(q["acceptedAnswer"]["text"]), 100)
        # FAQ hanya di beranda, bukan di artikel lain.
        other = build_schema_for_page(page(f"{D}/silica-gel-white/"))
        self.assertEqual(nodes(other, "FAQPage"), [])

    def test_webpage_punya_tanggal(self):
        s = build_schema_for_page(page(
            f"{D}/silica-gel-white/",
            date_published="2026-08-13T14:00:34",
            date_modified="2026-10-19T12:35:08",
        ))
        web = s["@graph"][2]
        self.assertEqual(web["@type"], "WebPage")
        self.assertEqual(web["datePublished"], "2026-08-13T14:00:34+07:00")
        self.assertEqual(web["dateModified"], "2026-10-19T12:35:08+07:00")
        # Tanpa tanggal di data sumber, memakai FALLBACK_DATE.
        plain = build_schema_for_page(page(f"{D}/silica-gel-white/"))["@graph"][2]
        self.assertEqual(plain["datePublished"], FALLBACK_DATE)
        self.assertEqual(plain["dateModified"], FALLBACK_DATE)

    def test_breadcrumb_kategori_mengikuti_url(self):
        puppeteer = {
            f"{D}/category/silica-gel-products/": page(f"{D}/category/silica-gel-products/", "Silica Gel Products"),
        }
        url = f"{D}/category/silica-gel-products/silica-gel-foodgrade/silica-gel-white/"
        tbu = {norm_url(k): v["title"] for k, v in puppeteer.items()}
        s = build_schema_for_page(page(url, "Silica Gel White"), tbu)
        crumb = nodes(s, "BreadcrumbList")[0]["itemListElement"]
        self.assertEqual([c["position"] for c in crumb], [1, 2, 3, 4])
        self.assertEqual(
            [c["name"] for c in crumb],
            ["Beranda", "Silica Gel Products", "Silica Gel Foodgrade", "Silica Gel White"],
        )
        self.assertNotIn('/category/"', s["@graph"][3]["@id"])
        self.assertEqual(crumb[-1]["item"], url)

    def test_artikel_teknis(self):
        s = build_schema_for_page(page(
            f"{D}/apa-itu-silica-gel/",
            "Apa Itu Silica Gel?",
            date_published="2026-08-13T14:00:34",
            date_modified="2026-10-19T12:35:08",
        ))
        art = nodes(s, "TechArticle")
        self.assertEqual(len(art), 1)
        self.assertEqual(art[0]["datePublished"], "2026-08-13T14:00:34+07:00")
        self.assertEqual(art[0]["dateModified"], "2026-10-19T12:35:08+07:00")
        self.assertTrue(art[0]["image"][0].startswith("https://"))
        self.assertEqual(nodes(s, "Product"), [])

    def test_deskripsi_dari_excerpt_wp_dibersihkan(self):
        # WP REST mengirim excerpt sebagai {"rendered": "<p>...</p>"}
        s = build_schema_for_page(
            page(f"{D}/contoh/", title="Contoh", summary={"rendered": "<p>Isi &amp; ringkasan.</p>\n"})
        )
        wp = nodes(s, "WebPage")[0]
        self.assertEqual(wp["description"], "Isi & ringkasan.")
        self.assertNotIn("<", wp["description"])

    def test_artikel_tanpa_tanggal_memakai_fallback(self):
        s = build_schema_for_page(page(f"{D}/tanpa-tanggal/"))
        art = nodes(s, "TechArticle")[0]
        self.assertEqual(art["datePublished"], FALLBACK_DATE)
        self.assertEqual(art["dateModified"], FALLBACK_DATE)

    def test_halaman_produk_selain_price_list_adalah_artikel(self):
        for slug in ("silica-gel-white", "container-desiccant", "bio-based-desiccant", "scented-desiccant"):
            s = build_schema_for_page(page(f"{D}/{slug}/", "Judul"))
            self.assertEqual(nodes(s, "Product"), [], slug)
            self.assertEqual(len(nodes(s, "TechArticle")), 1, slug)

    def test_price_list_semua_produk_punya_offers(self):
        s = build_schema_for_page(page(f"{D}/price-list-products/", "Price List Products"))
        prod = nodes(s, "Product")
        self.assertEqual(len(prod), 7)
        for p in prod:
            offer = p["offers"]
            self.assertEqual(offer["priceCurrency"], "IDR")
            self.assertTrue(offer["price"].isdigit())
            self.assertEqual(offer["availability"], "https://schema.org/InStock")
            self.assertEqual(offer["seller"], {"@id": f"{D}/#organization"})
            # Retur & ongkir gratis sudah dihapus: jangan diklaim lagi.
            self.assertNotIn("hasMerchantReturnPolicy", offer)
            self.assertNotIn("shippingDetails", offer)
        self.assertEqual(nodes(s, "TechArticle"), [])

    def test_halaman_statis_tidak_jadi_artikel(self):
        s = build_schema_for_page(page(f"{D}/kebijakan-privasi/", "Kebijakan Privasi"))
        self.assertEqual(nodes(s, "TechArticle"), [])
        self.assertEqual(s["@graph"][2]["@type"], "WebPage")

    def test_kontak_dan_tentang(self):
        self.assertEqual(build_schema_for_page(page(f"{D}/hubungi-kami/", "Kontak"))["@graph"][2]["@type"], "ContactPage")
        self.assertEqual(build_schema_for_page(page(f"{D}/tentang-desiccanto/", "Tentang"))["@graph"][2]["@type"], "AboutPage")

    def test_webapp(self):
        s = build_schema_for_page(page(f"{D}/kalkulator-silica-gel-dan-desiccant/", "Kalkulator"))
        app = nodes(s, "WebApplication")[0]
        self.assertEqual(app["offers"]["price"], "0")
        self.assertEqual(app["offers"]["priceCurrency"], "IDR")

    def test_koleksi(self):
        s = build_schema_for_page(page(f"{D}/category/application/", "Application"))
        self.assertEqual(s["@graph"][2]["@type"], ["WebPage", "CollectionPage"])
        self.assertEqual(len([n for n in s["@graph"] if n.get("@id", "").endswith("#collection")]), 0)

    def test_gambar_dari_embedded_dan_konten(self):
        embedded = {"_embedded": {"wp:featuredmedia": [{"source_url": "https://silicagel.id/wp-content/uploads/a.webp"}]}}
        s = build_schema_for_page(page(f"{D}/artikel-a/", **embedded))
        self.assertEqual(nodes(s, "TechArticle")[0]["image"], ["https://silicagel.id/wp-content/uploads/a.webp"])

        html = {"content": {"rendered": '<p><img data-src="//silicagel.id/wp-content/uploads/b.webp" alt="x"></p>'}}
        s = build_schema_for_page(page(f"{D}/artikel-b/", **html))
        self.assertEqual(nodes(s, "TechArticle")[0]["image"], ["https://silicagel.id/wp-content/uploads/b.webp"])

    def test_id_tidak_ganda_dalam_satu_graph(self):
        for url in (
            f"{D}/",
            f"{D}/price-list-products/",
            f"{D}/category/application/",
            f"{D}/silica-gel-white/",
            f"{D}/kalkulator-silica-gel-dan-desiccant/",
        ):
            s = build_schema_for_page(page(url))
            ids = [n["@id"] for n in s["@graph"]]
            self.assertEqual(len(ids), len(set(ids)), url)


class EnrichCategoryImageTest(unittest.TestCase):
    CATS = [
        {"id": 1, "slug": "silica-gel-products", "count": 2, "parent": 0},
        {"id": 2, "slug": "silica-gel-foodgrade", "count": 1, "parent": 1},
        {"id": 3, "slug": "silica-gel-natural", "count": 1, "parent": 2},
        {"id": 4, "slug": "silica-gel-non-foodgrade", "count": 0, "parent": 1},
        {"id": 5, "slug": "silica-gel-blue", "count": 1, "parent": 4},
    ]

    @staticmethod
    def post(img):
        return {"_embedded": {"wp:featuredmedia": [{"source_url": img}]}}

    POSTS = {
        1: ["p1.webp"],
        2: ["foodgrade.webp"],
        3: ["natural.webp"],
        5: ["blue.webp", "blue-2.webp"],
    }

    def fake_wp_get(self, path, timeout=15):
        if path.startswith("/wp-json/wp/v2/categories"):
            return self.CATS
        m = re.search(r"categories=(\d+)&", path)
        if m:
            base = "https://silicagel.id/wp-content/uploads/"
            return [self.post(base + name) for name in self.POSTS.get(int(m.group(1)), [])]
        return []

    def test_kategori_dapat_gambar_dari_artikel(self):
        pages = [
            page(f"{D}/category/silica-gel-products/", "Silica Gel Products"),
            page(f"{D}/category/silica-gel-products/silica-gel-foodgrade/silica-gel-natural/", "Silica Gel Natural"),
            page(f"{D}/category/silica-gel-products/silica-gel-non-foodgrade/", "Silica Gel Non Foodgrade"),
            page(f"{D}/category/silica-gel-products/silica-gel-non-foodgrade/silica-gel-blue/", "Silica Gel Blue"),
        ]
        with mock.patch.object(sb, "_wp_get", self.fake_wp_get):
            n = enrich_category_images(pages)
        self.assertEqual(n, 4)
        self.assertEqual(pages[0]["image"], "https://silicagel.id/wp-content/uploads/p1.webp")
        self.assertEqual(pages[1]["image"], "https://silicagel.id/wp-content/uploads/natural.webp")
        self.assertEqual(pages[3]["image"], "https://silicagel.id/wp-content/uploads/blue.webp")
        # kategori kosong mengambil gambar sub-kategori yang belum terpakai
        self.assertEqual(pages[2]["image"], "https://silicagel.id/wp-content/uploads/blue-2.webp")
        # artikel dengan gambar sendiri tidak ditimpa
        art = page(f"{D}/artikel/", image="https://silicagel.id/wp-content/uploads/art.webp")
        with mock.patch.object(sb, "_wp_get", self.fake_wp_get):
            enrich_category_images([art])
        self.assertEqual(art["image"], "https://silicagel.id/wp-content/uploads/art.webp")

    def test_api_gagal_tidak_menghapus_apa_pun(self):
        pages = [page(f"{D}/category/application/", "Application")]
        with mock.patch.object(sb, "_wp_get", lambda *a, **k: None):
            self.assertEqual(enrich_category_images(pages), 0)
        self.assertNotIn("image", pages[0])


class CategoryItemListTest(unittest.TestCase):
    def _pages(self):
        return [
            page(f"{D}/silica-gel-blue/", "Silica Gel Blue", categories=[11], date_modified="2026-12-10T08:00:00"),
            page(f"{D}/silica-gel-white/", "Silica Gel White", categories=[12], date_modified="2026-12-18T09:30:00"),
            page(f"{D}/category/silica-gel-products/", "Silica Gel Products", term_id=10, parent=0),
            page(f"{D}/category/silica-gel-blue/", "Silica Gel Blue", term_id=11, parent=10),
            page(f"{D}/category/silica-gel-white/", "Silica Gel White", term_id=12, parent=10),
            page(f"{D}/category/kosong/", "Kosong", term_id=13, parent=0),
        ]

    def test_attach_category_items_termasuk_subkategori(self):
        pages = self._pages()
        n = sb.attach_category_items(pages)
        self.assertEqual(n, 3)  # kategori induk + 2 sub-kategori
        induk = pages[2]
        self.assertEqual([it["name"] for it in induk["_items"]], ["Silica Gel Blue", "Silica Gel White"])
        self.assertEqual(induk["_latest_modified"], "2026-12-18T09:30:00+07:00")
        self.assertEqual(len(pages[3]["_items"]), 1)
        self.assertEqual(pages[5]["_items"], [])
        self.assertNotIn("_latest_modified", pages[5])

    def test_itemlist_di_schema_kategori(self):
        pages = self._pages()
        sb.attach_category_items(pages)
        s = build_schema_for_page(pages[2], {})
        web = s["@graph"][2]
        self.assertEqual(web["@type"], ["WebPage", "CollectionPage"])
        self.assertEqual(web["mainEntity"], {"@id": f"{D}/category/silica-gel-products/#itemlist"})
        self.assertEqual(web["dateModified"], "2026-12-18T09:30:00+07:00")
        lists = nodes(s, "ItemList")
        self.assertEqual(len(lists), 1)
        lst = lists[0]
        self.assertEqual(lst["numberOfItems"], 2)
        self.assertEqual([x["position"] for x in lst["itemListElement"]], [1, 2])
        self.assertEqual(lst["itemListElement"][0]["url"], f"{D}/silica-gel-blue/")
        # tanpa item (kategori kosong) tidak ada ItemList & tanggal memakai FALLBACK_DATE
        kosong = build_schema_for_page(pages[5], {})
        self.assertEqual(nodes(kosong, "ItemList"), [])
        self.assertEqual(kosong["@graph"][2]["datePublished"], FALLBACK_DATE)
        self.assertEqual(kosong["@graph"][2]["dateModified"], FALLBACK_DATE)

    def test_kategori_tanpa_term_id_tidak_berubah(self):
        s = build_schema_for_page(page(f"{D}/category/application/", "Application"))
        self.assertEqual(nodes(s, "ItemList"), [])
        self.assertNotIn("mainEntity", s["@graph"][2])


if __name__ == "__main__":
    unittest.main()
