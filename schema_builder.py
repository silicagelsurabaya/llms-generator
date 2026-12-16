import json
from urllib.parse import urlparse

DOMAIN = "https://silicagel.id"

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

def build_schema_for_page(url: str, title: str, summary: str, is_legal: bool) -> dict:
    clean_url = norm_url(url)
    desc = summary or "Produsen dan distributor silica gel & desiccant di Surabaya."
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
            "telephone": "+6281331949115",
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
        },
        {
            "@type": "WebPage",
            "@id": page_id,
            "url": clean_url,
            "name": title,
            "description": desc,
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
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "All",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "IDR"},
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
        })
    elif slug in PRODUCT_SLUGS:
        graph.append({
            "@type": "Product",
            "@id": f"{clean_url}#product",
            "name": title,
            "description": desc,
            "url": clean_url,
            "brand": {"@type": "Brand", "name": "DESICCANTO"},
            "manufacturer": {"@id": org_id},
        })
    elif path != "" and not is_legal:
        graph.append({
            "@type": ["TechArticle", "CreativeWork"],
            "@id": f"{clean_url}#article",
            "headline": title,
            "description": desc,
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
        schemas_map[u] = build_schema_for_page(u, p["title"], p["summary"], p["is_legal"])
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(schemas_map, f, ensure_ascii=False, indent=2)
    print(f"File '{output_file}' ({len(schemas_map)} URL) berhasil dibuat.")
