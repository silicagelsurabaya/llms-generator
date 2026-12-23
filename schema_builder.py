"""Pembuat schema JSON-LD silicagel.id.

Dipakai oleh generate_llms.py:
    from schema_builder import save_schemas_json
    save_schemas_json(pages_data)

`pages_data` adalah list dict dengan kunci minimal: url, title, summary.
Kunci opsional: content/html/body/text, image/featured_image/og_image/thumbnail,
yoast_head_json, _embedded, date_published, date_modified, is_legal.

Uji manual:
    python schema_builder.py pages.json [schemas.json]
    (pages.json = list halaman; keluaran default schemas.json)
"""

import html
import json
import re
import sys
import urllib.request
from collections import defaultdict
from urllib.parse import urlparse

DOMAIN = "https://silicagel.id"
SCHEMA_BASE = "https://schema.org"
DEFAULT_IMAGE = f"{DOMAIN}/wp-content/uploads/2026/10/silica-gel-desiccant-surabaya-silicagel-id.webp"
# Logo resmi ringan (140x140 WebP, ~1,7 KB) untuk Organization.logo — menggantikan
# logo PNG 500x500 yang terlalu berat dan menaikkan TTFB.
LOGO_URL = f"{DOMAIN}/wp-content/uploads/2026/12/140x140-silicagel-id.webp"

# NAP (nama, alamat, telepon) — satu sumber untuk semua node.
# Samakan dengan Google Business Profile & halaman Kontak sebelum mengubah.
ORG = {
    "name": "CV. Desiccanto",
    "alternate_name": "SILICAGEL.ID",
    "telephone": "+6281331949115",
    "street_address": "Gunungsari Indah blok U No. 5, Kedurus, Karangpilang",
    "locality": "Surabaya",
    "region": "Jawa Timur",
    "postal_code": "60223",
    "country": "ID",
}

# Profil resmi di footer situs — dipakai Organization.sameAs.
SOCIAL_PROFILES = [
    "https://www.facebook.com/desiccantosurabaya",
    "https://www.instagram.com/desiccantosurabaya/",
    "https://www.pinterest.com/desiccantosurabaya",
    "https://www.tiktok.com/@desiccanto",
    "https://x.com/desiccanto_sby",
]

# Tanya-jawab yang tampil di bagian FAQ beranda (accordion). Harus sama dengan
# teks yang terlihat di halaman; perbarui daftar ini bila konten FAQ berubah.
HOME_FAQ = [
    (
        "Apa perbedaan utama silicagel biasa dengan MasterDry Container Desiccant untuk kebutuhan industri & ekspor?",
        "Silica gel konvensional (seperti white, blue, dan food grade) dirancang untuk perlindungan kelembapan "
        "di ruang tertutup berskala kecil hingga menengah, seperti kemasan makanan, obat-obatan, produk kulit, "
        "dan perangkat elektronik, dengan daya serap sekitar 30 hingga 40 persen dari beratnya. Sebaliknya, "
        "MasterDry Container Desiccant diformulasikan khusus menggunakan kalsium klorida tingkat tinggi untuk "
        "melindungi muatan selama pengiriman laut jarak jauh. Produk ini mampu menyerap uap air hingga lebih dari "
        "300 persen dari beratnya dan langsung mengubah cairan menjadi gel kental sehingga tidak bocor, efektif "
        "mencegah fenomena hujan kontainer (container rain) serta jamur selama berminggu-minggu.",
    ),
    (
        "Bagaimana cara memilih jenis silicagel yang paling aman juga tepat sesuai spesifikasi produk saya?",
        "Pemilihan jenis pengering harus disesuaikan langsung dengan karakteristik barang dan tingkat "
        "sensitivitasnya terhadap kelembapan. Untuk produk konsumsi seperti makanan kering, suplemen, dan farmasi, "
        "wajib menggunakan Silica Gel Food Grade atau Natural yang bebas bahan kimia beracun serta memenuhi standar "
        "keamanan pangan. Untuk perangkat elektronik, mesin presisi, dan peralatan optik, Silica Gel Blue atau "
        "Orange sangat ideal karena memiliki indikator perubahan warna yang memudahkan pemantauan saat media sudah "
        "jenuh. Sementara itu, untuk pengiriman barang ekspor dalam kontainer ukuran 20 hingga 40 feet, penggunaan "
        "MasterDry Container Desiccant menjadi solusi paling krusial dan ekonomis.",
    ),
    (
        "Mengapa pengendalian kelembapan menggunakan produk DESICCANTO sangat menentukan kualitas pengiriman barang?",
        "Fluktuasi suhu ekstrem antara siang dan malam selama proses penyimpanan di gudang maupun pelayaran laut "
        "memicu kondensasi uap air yang merusak kualitas barang. Kelembapan berlebih menyebabkan korosi pada logam, "
        "pertumbuhan jamur pada tekstil, kerusakan kemasan karton, hingga penurunan mutu bahan baku industri. "
        "Produk silicagel dan MasterDry dari DESICCANTO bekerja aktif menurunkan dan menjaga kestabilan Relative "
        "Humidity (RH) di bawah titik embun secara konsisten. Dengan kapasitas serap teruji, kemasan anti-sobek "
        "berlapis ganda, serta ketersediaan stok siap kirim dari Surabaya ke seluruh Indonesia, risiko klaim retur "
        "dan kerugian finansial perusahaan Anda dapat ditekan secara maksimal.",
    ),
]

# Daftar produk untuk halaman Price List: (nama, SKU, estimasi harga IDR).
CATALOG_PRODUCTS = [
    ("Silica Gel White Food Grade", "SG-WHITE", "15000"),
    ("Silica Gel Natural Zeolite", "SG-NATURAL", "12000"),
    ("Silica Gel Oxyfree Food Grade", "SG-OXYFREE", "18000"),
    ("Silica Gel Blue Indikator", "SG-BLUE", "16000"),
    ("Silica Gel Orange Indikator", "SG-ORANGE", "22000"),
    ("Silica Gel Flowers Pengering Bunga", "SG-FLOWERS", "20000"),
    ("MasterDry Container Desiccant", "MD-CONTAINER", "45000"),
]
PRICE_VALID_UNTIL = "2027-12-31"

# Node Product hanya dibuat untuk halaman Price List (/price-list-products/).
# Halaman produk lain (silica-gel-white, container-desiccant, dst.) tetap artikel.
PRICE_LIST_SLUG = "price-list-products"

# Halaman yang bukan artikel ilmiah: /articles/ adalah daftar artikel.
ARCHIVE_SLUGS = {"articles"}
# Halaman statis (tentang, kontak, legal). `page["is_legal"]` tetap dihormati.
STATIC_SLUGS = {
    "hubungi-kami",
    "tentang-desiccanto",
    "kebijakan-privasi",
    "kebijakan-cookie",
    "terms-conditions",
    "disclaimer",
}
SPECIAL_PAGE_TYPES = {"hubungi-kami": "ContactPage", "tentang-desiccanto": "AboutPage"}

IMG_RE = re.compile(
    r'<img[^>]+(?:data-src|src)=["\']((?:https?:)?//[^"\']+\.(?:webp|jpe?g|png|avif))["\']',
    re.IGNORECASE,
)


def norm_url(url: str) -> str:
    parsed = urlparse(str(url).strip())
    path = parsed.path or "/"
    if not path.endswith("/"):
        path += "/"
    return f"{parsed.scheme or 'https'}://{parsed.netloc.lower()}{path}"


def _text(value) -> str:
    if isinstance(value, dict):
        value = value.get("rendered", "")
    text = re.sub(r"<[^>]+>", " ", html.unescape(str(value or "")))
    return re.sub(r"\s+", " ", text).strip()


def _abs(url: str) -> str:
    url = url.strip()
    return "https:" + url if url.startswith("//") else url


def extract_page_image(page: dict) -> str:
    """Ambil gambar utama halaman; fallback ke DEFAULT_IMAGE."""
    # 1. Key gambar umum dari scraper / WordPress API
    for key in ("image", "featured_image", "og_image", "thumbnail"):
        val = page.get(key)
        url = val if isinstance(val, str) else (val or {}).get("url", "") if isinstance(val, dict) else ""
        if url.startswith(("http://", "https://", "//")):
            return _abs(url)

    # 2. Yoast / featured media dari WordPress REST API
    yoast = page.get("yoast_head_json")
    if isinstance(yoast, dict):
        for og in yoast.get("og_image") or []:
            if isinstance(og, dict) and og.get("url"):
                return _abs(og["url"])
    media = (page.get("_embedded") or {}).get("wp:featuredmedia") or []
    if media and isinstance(media[0], dict) and media[0].get("source_url"):
        return _abs(media[0]["source_url"])

    # 3. Gambar pertama di konten HTML
    for content_key in ("content", "html", "body", "text"):
        raw = page.get(content_key)
        if isinstance(raw, dict):
            raw = raw.get("rendered", "")
        if isinstance(raw, str) and raw:
            match = IMG_RE.search(raw)
            if match:
                return _abs(match.group(1))

    # 4. Fallback ke gambar default
    return DEFAULT_IMAGE


def _wp_get(path: str, timeout: float = 15):
    """GET ke WP REST API situs; None bila gagal (offline / API diblokir)."""
    req = urllib.request.Request(f"{DOMAIN}{path}", headers={"User-Agent": "Mozilla/5.0 (silicagel.id schema_builder)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return None


def _featured_image(posts) -> str:
    for p in posts or []:
        if not isinstance(p, dict):
            continue
        media = (p.get("_embedded") or {}).get("wp:featuredmedia") or []
        if media and isinstance(media[0], dict) and media[0].get("source_url"):
            return _abs(media[0]["source_url"])
    return ""


def _unused_image(posts, used: set) -> str:
    """Gambar unggulan pertama dari daftar artikel yang belum dipakai kategori lain."""
    for p in posts or []:
        img = _featured_image([p])
        if img and img not in used:
            return img
    return ""


def _category_posts(cat_id: int, per_page: int = 10):
    data = _wp_get(
        f"/wp-json/wp/v2/posts?categories={cat_id}&per_page={per_page}"
        "&_embed=wp:featuredmedia&_fields=link,_links,_embedded"
    )
    return data if isinstance(data, list) else []


def enrich_category_images(pages_data: list, timeout: float = 15) -> int:
    """Beri gambar untuk halaman kategori yang belum punya gambar unggulan.

    Halaman /category/... di WordPress tidak punya featured image sendiri, jadi
    gambar diambil dari artikel pertama di kategori itu. Kategori yang kosong
    memakai artikel pertama dari sub-kategorinya yang gambarnya belum dipakai
    kategori lain. Halaman dengan gambar sendiri tidak diubah.
    Return: jumlah halaman yang gambarnya berhasil diisi.
    """
    targets = []
    used = set()
    for p in pages_data:
        url = p.get("url") or ""
        if "/category/" not in url and not url.rstrip("/").endswith("/category"):
            continue
        if extract_page_image(p) != DEFAULT_IMAGE:
            used.add(extract_page_image(p))
            continue
        targets.append(p)
    if not targets:
        return 0

    cats = _wp_get("/wp-json/wp/v2/categories?per_page=100&_fields=id,slug,count,parent")
    if not isinstance(cats, list) or not cats:
        print("PERINGATAN: WP REST API kategori tidak bisa diakses; gambar kategori memakai default.")
        return 0
    by_slug = {c.get("slug"): c for c in cats if c.get("slug")}
    children = defaultdict(list)
    for c in cats:
        children[c.get("parent") or 0].append(c.get("id"))

    def descendants(cat_id):
        out = [cat_id]
        for kid in children.get(cat_id, []):
            out.extend(descendants(kid))
        return out

    filled = 0
    pending = []
    # Tahap 1: kategori yang berisi artikel dan gambarnya belum dipakai.
    for p in targets:
        slug = urlparse(norm_url(p["url"])).path.strip("/").split("/")[-1]
        cat = by_slug.get(slug)
        if not cat:
            pending.append(p)
            continue
        img = ""
        if (cat.get("count") or 0) > 0:
            img = _unused_image(_category_posts(cat["id"]), used)
        if img:
            p["image"] = img
            used.add(img)
            filled += 1
        else:
            pending.append(p)

    # Tahap 2: kategori kosong -> ambil dari sub-kategori gambar yang belum terpakai.
    for p in pending:
        slug = urlparse(norm_url(p["url"])).path.strip("/").split("/")[-1]
        cat = by_slug.get(slug)
        img = ""
        if cat:
            for cid in descendants(cat["id"])[1:]:
                img = _unused_image(_category_posts(cid), used)
                if img:
                    break
        if img:
            p["image"] = img
            used.add(img)
            filled += 1
    return filled


def _iso_date(value, fallback=None):
    """Normalkan tanggal WordPress (tanpa zona waktu) ke ISO 8601 +07:00."""
    v = str(value or "").strip()
    if not v:
        return fallback
    if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$", v):
        return v + "+07:00"
    if re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return v + "T00:00:00+07:00"
    return v


def classify_page(clean_url: str, page: dict) -> tuple:
    """Tentukan jenis halaman dari URL. Urutan penting: kategori dicek sebelum aturan lain."""
    path = urlparse(clean_url).path.strip("/")
    slug = path.split("/")[-1] if path else ""

    if not path:
        return "home"
    if "/category/" in clean_url:
        return "category"
    if "kalkulator" in slug:
        return "webapp"
    if slug == PRICE_LIST_SLUG:
        return "price_list"
    if slug in ARCHIVE_SLUGS:
        return "archive"
    if page.get("is_legal") or slug in STATIC_SLUGS:
        return "static"
    return "article"


def build_crumbs(clean_url: str, title: str, title_by_url: dict):
    """Breadcrumb mengikuti struktur URL. Beranda tidak diberi BreadcrumbList (minimal 2 item)."""
    path = urlparse(clean_url).path.strip("/")
    if not path:
        return None

    crumbs = [{"@type": "ListItem", "position": 1, "name": "Beranda", "item": f"{DOMAIN}/"}]
    parts = path.split("/")
    # "/category/" bukan halaman yang bisa dibuka, jadi tidak dijadikan breadcrumb.
    start = 1 if parts[0] == "category" else 0
    for i in range(start, len(parts)):
        url = f"{DOMAIN}/{'/'.join(parts[: i + 1])}/"
        if url == clean_url:
            name = title
        else:
            name = title_by_url.get(url) or parts[i].replace("-", " ").title()
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": name, "item": url})
    return crumbs


def _offer(clean_url, sku, price):
    """Offer untuk satu produk di halaman Price List.

    Sengaja tanpa hasMerchantReturnPolicy dan shippingDetails: retur & ongkir
    bukan gratis / belum ada kebijakan tertulis, jadi tidak diklaim di schema.
    """
    sku_url = f"{clean_url}#{sku.lower()}"
    return {
        "@type": "Offer",
        "url": sku_url,
        "priceCurrency": "IDR",
        "price": price,
        "priceValidUntil": PRICE_VALID_UNTIL,
        "availability": f"{SCHEMA_BASE}/InStock",
        "itemCondition": f"{SCHEMA_BASE}/NewCondition",
        "seller": {"@id": f"{DOMAIN}/#organization"},
    }


def attach_category_items(pages_data: list, per_category: int = 10) -> int:
    """Siapkan daftar artikel untuk ItemList di halaman kategori (tanpa jaringan).

    Untuk setiap halaman /category/... (punya term_id), kumpulkan artikel terbaru
    dari kategori itu beserta sub-kategorinya (maks. per_category, urutan WP).
    Hasilnya: page["_items"] = [{url, name, date_modified}], dan
    page["_latest_modified"] = tanggal modified terbaru di antara artikel itu.
    Return: jumlah halaman kategori yang mendapat minimal 1 item.
    """
    children = defaultdict(list)
    cat_ids = set()
    for p in pages_data:
        if "/category/" not in (p.get("url") or "") or p.get("term_id") is None:
            continue
        cat_ids.add(p["term_id"])
        children[p.get("parent") or 0].append(p["term_id"])

    def descendants(cat_id, seen=None):
        seen = seen if seen is not None else set()
        if cat_id in seen:
            return []
        seen.add(cat_id)
        out = [cat_id]
        for kid in children.get(cat_id, []):
            out.extend(descendants(kid, seen))
        return out

    posts = [p for p in pages_data if p.get("categories") and "/category/" not in (p.get("url") or "")]
    filled = 0
    for p in pages_data:
        if "/category/" not in (p.get("url") or "") or p.get("term_id") is None:
            continue
        wanted = set(descendants(p["term_id"]))
        items = []
        for post in posts:
            if wanted & set(post.get("categories") or []):
                items.append({
                    "url": norm_url(post["url"]),
                    "name": _text(post.get("title")) or post["url"],
                    "date_modified": _iso_date(post.get("date_modified"), _iso_date(post.get("date_published"))),
                })
                if len(items) >= per_category:
                    break
        p["_items"] = items
        mods = [it["date_modified"] for it in items if it.get("date_modified")]
        if mods:
            p["_latest_modified"] = max(mods)
        if items:
            filled += 1
    return filled


def build_schema_for_page(page: dict, title_by_url: dict = None) -> dict:
    title_by_url = title_by_url or {}
    clean_url = norm_url(page["url"])
    title = _text(page.get("title")) or clean_url
    desc = _text(page.get("summary")) or "Produsen dan distributor silica gel & desiccant di Surabaya."
    date_pub = _iso_date(page.get("date_published"))
    date_mod = _iso_date(page.get("date_modified"), date_pub) or _iso_date(page.get("_latest_modified"))

    path = urlparse(clean_url).path.strip("/")
    slug = path.split("/")[-1] if path else ""
    kind = classify_page(clean_url, page)
    image_url = extract_page_image(page)

    org_id = f"{DOMAIN}/#organization"
    web_id = f"{DOMAIN}/#website"
    page_id = f"{clean_url}#webpage"
    crumb_id = f"{clean_url}#breadcrumb"

    page_type = "WebPage"
    if kind in ("category", "archive"):
        page_type = ["WebPage", "CollectionPage"]
    elif kind == "static":
        page_type = SPECIAL_PAGE_TYPES.get(slug, "WebPage")

    webpage_node = {
        "@type": page_type,
        "@id": page_id,
        "url": clean_url,
        "name": title,
        "description": desc,
        "isPartOf": {"@id": web_id},
        "about": {"@id": org_id},
        "inLanguage": "id-ID",
        "primaryImageOfPage": {"@type": "ImageObject", "url": image_url},
        "image": image_url,
    }
    if date_pub:
        webpage_node["datePublished"] = date_pub
    if date_mod or date_pub:
        webpage_node["dateModified"] = date_mod or date_pub
    if path:
        webpage_node["breadcrumb"] = {"@id": crumb_id}

    graph = [
        {
            "@type": ["Organization", "LocalBusiness"],
            "@id": org_id,
            "name": ORG["name"],
            "alternateName": ORG["alternate_name"],
            "url": f"{DOMAIN}/",
            "image": DEFAULT_IMAGE,
            "logo": {"@type": "ImageObject", "url": LOGO_URL},
            "sameAs": SOCIAL_PROFILES,
            "telephone": ORG["telephone"],
            "priceRange": "$$",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": ORG["street_address"],
                "addressLocality": ORG["locality"],
                "addressRegion": ORG["region"],
                "postalCode": ORG["postal_code"],
                "addressCountry": ORG["country"],
            },
        },
        {
            "@type": "WebSite",
            "@id": web_id,
            "url": f"{DOMAIN}/",
            "name": "SILICAGEL.ID",
            "publisher": {"@id": org_id},
            "inLanguage": "id-ID",
        },
        webpage_node,
    ]

    crumbs = build_crumbs(clean_url, title, title_by_url)
    if crumbs:
        graph.append({"@type": "BreadcrumbList", "@id": crumb_id, "itemListElement": crumbs})

    # ItemList untuk halaman kategori: daftar artikel yang tampil di halaman itu
    # (termasuk sub-kategori). Diisi oleh attach_category_items() / build_schemas.py.
    cat_items = (page.get("_items") or []) if kind == "category" else []
    if cat_items:
        list_id = f"{clean_url}#itemlist"
        webpage_node["mainEntity"] = {"@id": list_id}
        graph.append({
            "@type": "ItemList",
            "@id": list_id,
            "url": clean_url,
            "name": title,
            "numberOfItems": len(cat_items),
            "itemListOrder": f"{SCHEMA_BASE}/ItemListOrderDescending",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "url": it["url"],
                    "name": it.get("name") or it["url"],
                }
                for idx, it in enumerate(cat_items, 1)
            ],
            "isPartOf": {"@id": page_id},
        })

    # FAQPage hanya di beranda: 3 tanya-jawab accordion yang tampil di halaman.
    if kind == "home" and HOME_FAQ:
        graph.append({
            "@type": "FAQPage",
            "@id": f"{clean_url}#faq",
            "url": clean_url,
            "name": f"FAQ — {title}",
            "image": image_url,
            "isPartOf": {"@id": web_id},
            "about": {"@id": org_id},
            "inLanguage": "id-ID",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": question,
                    "acceptedAnswer": {"@type": "Answer", "text": answer},
                }
                for question, answer in HOME_FAQ
            ],
        })

    if kind == "webapp":
        webapp = {
            "@type": "WebApplication",
            "@id": f"{clean_url}#webapp",
            "name": title,
            "url": clean_url,
            "description": desc,
            "image": image_url,
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "All",
            "isPartOf": {"@id": page_id},
            "offers": {
                "@type": "Offer",
                "price": "0",
                "priceCurrency": "IDR",
                "availability": f"{SCHEMA_BASE}/InStock",
            },
            "provider": {"@id": org_id},
        }
        graph.append(webapp)

    elif kind == "price_list":
        for idx, (prod_name, sku, price) in enumerate(CATALOG_PRODUCTS, start=1):
            graph.append({
                "@type": "Product",
                "@id": f"{clean_url}#product-{idx}",
                "name": prod_name,
                "description": f"{prod_name} berkualitas tinggi dari CV. Desiccanto Surabaya.",
                "image": [DEFAULT_IMAGE],
                "sku": sku,
                "url": f"{clean_url}#{sku.lower()}",
                "brand": {"@type": "Brand", "name": "DESICCANTO"},
                "manufacturer": {"@id": org_id},
                "offers": _offer(clean_url, sku, price),
            })

    elif kind == "article":
        article = {
            "@type": "TechArticle",
            "@id": f"{clean_url}#article",
            "headline": title,
            "description": desc,
            "image": [image_url],
            "url": clean_url,
            "author": {"@id": org_id},
            "publisher": {"@id": org_id},
            "mainEntityOfPage": {"@id": page_id},
            "inLanguage": "id-ID",
        }
        if date_pub:
            article["datePublished"] = date_pub
            article["dateModified"] = date_mod or date_pub
        graph.append(article)

    return {"@context": SCHEMA_BASE, "@graph": graph}


def save_schemas_json(pages_data: list, output_file: str = "schemas.json", enrich: bool = True):
    if enrich:
        try:
            n = enrich_category_images(pages_data)
            if n:
                print(f"Gambar kategori diisi dari artikel: {n} URL.")
        except Exception as exc:  # jangan gagalkan generate hanya karena jaringan
            print(f"PERINGATAN: gagal mengisi gambar kategori: {exc}")

    attach_category_items(pages_data)

    title_by_url = {}
    for p in pages_data:
        if p.get("url"):
            t = _text(p.get("title"))
            if t:
                title_by_url.setdefault(norm_url(p["url"]), t)

    schemas_map = {}
    kinds = {}
    for p in pages_data:
        u = norm_url(p["url"])
        schemas_map[u] = build_schema_for_page(p, title_by_url)
        kinds[u] = classify_page(u, p)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(schemas_map, f, ensure_ascii=False, indent=2)
    print(f"File '{output_file}' ({len(schemas_map)} URL) berhasil diperbarui.")
    return kinds


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Pemakaian: python schema_builder.py pages.json [schemas.json]")
    with open(sys.argv[1], encoding="utf-8") as fh:
        pages = json.load(fh)
    save_schemas_json(pages, sys.argv[2] if len(sys.argv) > 2 else "schemas.json")
