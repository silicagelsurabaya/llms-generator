import json
from urllib.parse import urlparse

DOMAIN = "https://silicagel.id"
DEFAULT_IMAGE = f"{DOMAIN}/wp-content/uploads/2026/10/silica-gel-desiccant-surabaya-silicagel-id.webp"

PRODUCT_SLUGS = {
    "container-desiccant", "silica-gel-white", "silica-gel-natural",
    "silica-gel-flowers", "silica-gel-blue", "silica-gel-oxyfree",
    "silica-gel-orange", "masterdry-desiccant", "masterdry-container-desiccant",
    "magic-dry-desiccanto", "serap-air-gantung-100ml",
    "bentonite-desiccant-clay-active", "bio-based-desiccant",
    "scented-desiccant", "silica-gel-chromatography-powder",
}

def norm_url(url: str) -> str:
    parsed = urlparse(url.strip())
    path = parsed.path if parsed.path.endswith("/") else f"{parsed.path}/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"

def build_schema_for_page(page: dict) -> dict:
    clean_url = norm_url(page["url"])
    title = page["title"]
    desc = page["summary"] or "Produsen dan distributor silica gel & desiccant di Surabaya."
    image_url = page.get("image") or DEFAULT_IMAGE
    date_pub = page.get("date_published") or "2026-01-01T08:00:00+07:00"
    date_mod = page.get("date_modified") or date_pub

    path = urlparse(clean_url).path.strip("/")
    slug = path.split("/")[-1] if path else ""

    org_id = f"{DOMAIN}/#organization"
    web_id = f"{DOMAIN}/#website"
    page_id = f"{clean_url}#webpage"

    graph = [
        {
            "@type": ["Organization", "LocalBusiness"],
            "@id": org_id,
            "name": "CV. Desiccanto",
            "alternateName": "SILICAGEL.ID",
            "url": f"{DOMAIN}/",
            "image": DEFAULT_IMAGE,
            "logo": {
                "@type": "ImageObject",
                "url": DEFAULT_IMAGE
            },
            "telephone": "+6281331949115",
            "priceRange": "$$",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "Gunungsari Indah blok U No. 5, Kedurus, Karangpilang",
                "addressLocality": "Surabaya",
                "addressRegion": "Jawa Timur",
                "postalCode": "60223",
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
        {
            "@type": "WebPage",
            "@id": page_id,
            "url": clean_url,
            "name": title,
            "description": desc,
            "primaryImageOfPage": {
                "@type": "ImageObject",
                "url": image_url
            },
            "isPartOf": {"@id": web_id},
            "about": {"@id": org_id},
            "inLanguage": "id-ID",
        },
    ]

    crumbs = [{"@type": "ListItem", "position": 1, "name": "Beranda", "item": f"{DOMAIN}/"}]
    if path:
        crumbs.append({"@type": "ListItem", "position": 2, "name": title, "item": clean_url})
    graph.append({"@type": "BreadcrumbList", "@id": f"{clean_url}#breadcrumb", "itemListElement": crumbs})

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
                "availability": "https://schema.org"
            },
            "provider": {"@id": org_id},
        })
    elif "/category/" in clean_url:
        graph.append({
            "@type": "CollectionPage",
            "@id": f"{clean_url}#collection",
            "name": title,
            "url": clean_url,
            "description": desc,
            "isPartOf": {"@id": web_id},
            "inLanguage": "id-ID",
        })
    elif slug in PRODUCT_SLUGS:
        graph.append({
            "@type": "Product",
            "@id": f"{clean_url}#product",
            "name": title,
            "description": desc,
            "image": [image_url],
            "sku": slug.upper(),
            "url": clean_url,
            "brand": {"@type": "Brand", "name": "DESICCANTO"},
            "manufacturer": {"@id": org_id},
            "offers": {
                "@type": "Offer",
                "url": clean_url,
                "priceCurrency": "IDR",
                "price": "15000",
                "priceValidUntil": "2027-12-31",
                "availability": "https://schema.org",
                "itemCondition": "https://schema.org",
                "seller": {"@id": org_id}
            }
        })
    elif path != "" and not page.get("is_legal"):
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

    return {"@context": "https://schema.org", "@graph": graph}

def save_schemas_json(pages_data: list[dict], output_file: str = "schemas.json"):
    schemas_map = {}
    for p in pages_data:
        u = norm_url(p["url"])
        schemas_map[u] = build_schema_for_page(p)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(schemas_map, f, ensure_ascii=False, indent=2)
    print(f"File '{output_file}' ({len(schemas_map)} URL) berhasil dibuat dengan standar Google Rich Results.")
