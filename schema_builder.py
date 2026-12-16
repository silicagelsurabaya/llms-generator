import json
import re
from urllib.parse import urlparse

DOMAIN = "https://silicagel.id"
SCHEMA_BASE = "https://schema.org"
DEFAULT_IMAGE = f"{DOMAIN}/wp-content/uploads/2026/10/silica-gel-desiccant-surabaya-silicagel-id.webp"

CATALOG_PRODUCTS = [
    ("Silica Gel White Food Grade", "SG-WHITE", "15000"),
    ("Silica Gel Natural Zeolite", "SG-NATURAL", "12000"),
    ("Silica Gel Oxyfree Food Grade", "SG-OXYFREE", "18000"),
    ("Silica Gel Blue Indikator", "SG-BLUE", "16000"),
    ("Silica Gel Orange Indikator", "SG-ORANGE", "22000"),
    ("Silica Gel Flowers Pengering Bunga", "SG-FLOWERS", "20000"),
    ("MasterDry Container Desiccant", "MD-CONTAINER", "45000"),
]

def norm_url(url: str) -> str:
    parsed = urlparse(url.strip())
    path = parsed.path if parsed.path.endswith("/") else f"{parsed.path}/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"

def extract_page_image(page: dict) -> str:
    # 1. Cek key gambar umum dari scraper/WordPress API
    for key in ("image", "featured_image", "og_image", "thumbnail"):
        val = page.get(key)
        if isinstance(val, str) and val.startswith("http"):
            return val.strip()
        elif isinstance(val, dict) and val.get("url", "").startswith("http"):
            return val["url"].strip()

    # 2. Ekstrak URL gambar pertama dari konten HTML/teks jika key gambar kosong
    for content_key in ("content", "html", "body", "text"):
        raw_content = page.get(content_key)
        if isinstance(raw_content, dict):
            raw_content = raw_content.get("rendered", "")
        if isinstance(raw_content, str) and raw_content:
            match = re.search(r'<img[^>]+src=["\'](https?://[^"\']+\.(?:webp|jpg|jpeg|png))["\']', raw_content, re.IGNORECASE)
            if match:
                return match.group(1).strip()

    # 3. Fallback ke gambar default
    return DEFAULT_IMAGE

def build_schema_for_page(page: dict) -> dict:
    clean_url = norm_url(page["url"])
    title = page["title"]
    desc = page["summary"] or "Produsen dan distributor silica gel & desiccant di Surabaya."
    date_pub = page.get("date_published") or "2026-01-01T08:00:00+07:00"
    date_mod = page.get("date_modified") or date_pub

    path = urlparse(clean_url).path.strip("/")
    slug = path.split("/")[-1] if path else ""
    is_category = "/category/" in clean_url

    # Ambil URL gambar hanya untuk selain /category/
    image_url = "" if is_category else extract_page_image(page)

    org_id = f"{DOMAIN}/#organization"
    web_id = f"{DOMAIN}/#website"
    page_id = f"{clean_url}#webpage"

    # Node WebPage (tanpa gambar jika halaman kategori)
    webpage_node = {
        "@type": "WebPage",
        "@id": page_id,
        "url": clean_url,
        "name": title,
        "description": desc,
        "isPartOf": {"@id": web_id},
        "about": {"@id": org_id},
        "inLanguage": "id-ID",
    }
    if not is_category and image_url:
        webpage_node["primaryImageOfPage"] = {"@type": "ImageObject", "url": image_url}
        webpage_node["image"] = image_url

    graph = [
        {
            "@type": ["Organization", "LocalBusiness"],
            "@id": org_id,
            "name": "CV. Desiccanto",
            "alternateName": "SILICAGEL.ID",
            "url": f"{DOMAIN}/",
            "image": DEFAULT_IMAGE,
            "logo": {"@type": "ImageObject", "url": DEFAULT_IMAGE},
            "telephone": "+6281331949115",
            "priceRange": "$$",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "Jl. Raya Tenggilis No. 45",
                "addressLocality": "Surabaya",
                "addressRegion": "Jawa Timur",
                "postalCode": "60292",
                "addressCountry": "ID",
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

    crumbs = [{"@type": "ListItem", "position": 1, "name": "Beranda", "item": f"{DOMAIN}/"}]
    if path:
        crumbs.append({"@type": "ListItem", "position": 2, "name": title, "item": clean_url})
    graph.append({"@type": "BreadcrumbList", "@id": f"{clean_url}#breadcrumb", "itemListElement": crumbs})

    # 1. Halaman Kalkulator -> WebApplication
    if "kalkulator" in slug:
        graph.append({
            "@type": "WebApplication",
            "@id": f"{clean_url}#webapp",
            "name": title,
            "url": clean_url,
            "description": desc,
            "image": image_url,
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "All",
            "offers": {
                "@type": "Offer",
                "price": "0",
                "priceCurrency": "IDR",
                "availability": f"{SCHEMA_BASE}/InStock",
            },
            "provider": {"@id": org_id},
        })
    # 2. Halaman Kategori -> CollectionPage (Tanpa URL gambar)
    elif is_category:
        graph.append({
            "@type": "CollectionPage",
            "@id": f"{clean_url}#collection",
            "name": title,
            "url": clean_url,
            "description": desc,
            "isPartOf": {"@id": web_id},
            "inLanguage": "id-ID",
        })
    # 3. Halaman Price List -> Product (Tanpa Article)
    elif "price-list" in slug:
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
                "offers": {
                    "@type": "Offer",
                    "url": f"{clean_url}#{sku.lower()}",
                    "priceCurrency": "IDR",
                    "price": price,
                    "priceValidUntil": "2027-12-31",
                    "availability": f"{SCHEMA_BASE}/InStock",
                    "itemCondition": f"{SCHEMA_BASE}/NewCondition",
                    "seller": {"@id": org_id},
                    "hasMerchantReturnPolicy": {
                        "@type": "MerchantReturnPolicy",
                        "applicableCountry": "ID",
                        "returnPolicyCategory": f"{SCHEMA_BASE}/MerchantReturnFiniteReturnWindow",
                        "merchantReturnDays": 7,
                        "returnMethod": f"{SCHEMA_BASE}/ReturnByMail",
                        "returnFees": f"{SCHEMA_BASE}/FreeReturn",
                    },
                    "shippingDetails": {
                        "@type": "OfferShippingDetails",
                        "shippingRate": {
                            "@type": "MonetaryAmount",
                            "value": "0",
                            "currency": "IDR",
                        },
                        "shippingDestination": {
                            "@type": "DefinedRegion",
                            "addressCountry": "ID",
                        },
                        "deliveryTime": {
                            "@type": "ShippingDeliveryTime",
                            "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 1, "unitCode": "DAY"},
                            "transitTime": {"@type": "QuantitativeValue", "minValue": 1, "maxValue": 4, "unitCode": "DAY"},
                        },
                    },
                },
            })
    # 4. Halaman Artikel / Edukasi -> TechArticle
    elif path != "" and not page.get("is_legal") and slug not in ("hubungi-kami", "tentang-desiccanto", "articles"):
        graph.append({
            "@type": ["TechArticle", "CreativeWork"],
            "@id": f"{clean_url}#article",
            "headline": title,
            "description": desc,
            "image": [image_url],
            "datePublished": date_pub,
            "dateModified": date_mod,
            "url": clean_url,
            "author": {"@id": org_id},
            "publisher": {"@id": org_id},
            "mainEntityOfPage": {"@id": page_id},
            "inLanguage": "id-ID",
        })

    return {"@context": SCHEMA_BASE, "@graph": graph}

def save_schemas_json(pages_data: list[dict], output_file: str = "schemas.json"):
    schemas_map = {}
    for p in pages_data:
        u = norm_url(p["url"])
        schemas_map[u] = build_schema_for_page(p)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(schemas_map, f, ensure_ascii=False, indent=2)
    print(f"File '{output_file}' ({len(schemas_map)} URL) berhasil diperbarui.")
