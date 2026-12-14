import os
import re
import time
import html
import json
import unicodedata
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md

# ==========================================
# KONFIGURASI
# ==========================================
BASE_URL = "https://silicagel.id"
OUTPUT_FULL = "llms-full.txt"
OUTPUT_SIMPLE = "llms.txt"
MAX_RECOMMENDED_KB = 1200

HEADERS = {
    "User-Agent": "LLMS-Generator-4.1/Surabaya (+https://silicagel.id)"
}

NOISE_SELECTORS = [
    "header", "nav", "footer", "aside",
    "script", "style", "iframe", "svg", "form", "button", "noscript",
    ".site-header", ".site-footer", ".main-navigation", ".menu",
    ".navbar", ".breadcrumb", ".breadcrumbs", ".sidebar", ".widget-area",
    ".comments-area", "#comments", ".share-buttons", ".social-share",
    ".related-posts", ".wp-block-navigation"
]

CONTENT_SELECTORS = [
    "article",
    "main",
    ".entry-content",
    ".post-content",
    ".page-content",
    ".site-content",
    "#content",
    "#main"
]

HEADER_INFO = """# SILICAGEL.ID — LLMS Generator v4.1

Sumber data:
- WP REST API
- Full HTML Scraping (BeautifulSoup)
- Meta Tags & Normalized Schema JSON-LD
- Heading Hierarchy Validation
- Broken Link Checker
- Duplicate Content Detector

---
"""

# ==========================================
# 1. FIX MOJIBAKE & ENTITIES
# ==========================================
def fix_mojibake(text):
    if not text:
        return ""

    text = html.unescape(str(text))

    for _ in range(2):
        try:
            text = text.encode("latin-1").decode("utf-8")
        except Exception:
            break

    text = html.unescape(text)

    replacements = {
        "Â°": "°", "Ã—": "×", "Ã·": "÷", "Â±": "±",
        "â€“": "–", "â€”": "—", "â€˜": "‘", "â€™": "’",
        "â€œ": "“", "â€": "”", "ï¿½": ""
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)

    return unicodedata.normalize("NFC", text).strip()

# ==========================================
# 2. PROTECT LATEX
# ==========================================
def protect_latex(text):
    blocks = []

    def repl(match):
        raw = match.group(0)
        clean = re.sub(r"<[^>]+>", "", raw)
        clean = fix_mojibake(clean)
        placeholder = f"LATEX{len(blocks)}END"
        blocks.append((placeholder, clean))
        return placeholder

    pattern = re.compile(
        r'(\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)\$[^$\n]+?(?<!\\)\$)',
        re.DOTALL
    )
    protected = pattern.sub(repl, text)
    return protected, blocks

def restore_latex(text, blocks):
    for placeholder, latex in blocks:
        text = text.replace(placeholder, latex)
    return text

# ==========================================
# 3. WP REST API FETCH
# ==========================================
def fetch_wp(endpoint):
    items = []
    page = 1

    while True:
        url = f"{BASE_URL}/wp-json/wp/v2/{endpoint}?per_page=100&page={page}"
        try:
            res = requests.get(url, headers=HEADERS, timeout=20)
            if res.status_code != 200:
                break

            data = res.json()
            if not data:
                break

            items.extend(data)

            total_pages = int(res.headers.get("X-WP-TotalPages", 1))
            if page >= total_pages:
                break

            page += 1
            time.sleep(0.3)

        except Exception as e:
            print(f"[WP ERROR] {endpoint}: {e}")
            break

    return items

# ==========================================
# 4. CLEAN HTML -> MARKDOWN (BEAUTIFULSOUP)
# ==========================================
def clean_html(raw_html, extract_main=False):
    if not raw_html:
        return ""

    raw_html = fix_mojibake(raw_html)
    soup = BeautifulSoup(raw_html, "html.parser")

    if extract_main:
        container = None
        for sel in CONTENT_SELECTORS:
            found = soup.select_one(sel)
            if found and len(found.get_text(" ", strip=True)) > 80:
                container = found
                break
        if container is not None:
            soup = container

    for sel in NOISE_SELECTORS:
        for el in soup.select(sel):
            el.decompose()

    # Hapus heading kosong sebelum konversi ke Markdown
    for h_tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if not h_tag.get_text(strip=True):
            h_tag.decompose()

    protected, blocks = protect_latex(str(soup))
    md_text = md(protected, heading_style="ATX", bullets="-", strip=["img"])
    md_text = restore_latex(md_text, blocks)
    md_text = fix_mojibake(md_text)

    # Hapus baris heading kosong hasil konversi Markdown
    md_text = re.sub(r'(?m)^#{1,6}\s*[+\-–—]*\s*$\n?', '', md_text)
    md_text = re.sub(r'\n{3,}', '\n\n', md_text)
    return md_text.strip()

# ==========================================
# 5. SCHEMA DEDUPLICATION & NORMALIZATION
# ==========================================
def normalize_schema(schema_blocks):
    seen = set()
    cleaned = []

    for block in schema_blocks:
        if not block:
            continue
        entries = block if isinstance(block, list) else [block]
        for entry in entries:
            if isinstance(entry, dict) and "@graph" in entry and isinstance(entry["@graph"], list):
                sub_items = entry["@graph"]
            else:
                sub_items = [entry]

            for item in sub_items:
                if not isinstance(item, dict):
                    continue
                canonical = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if canonical not in seen:
                    seen.add(canonical)
                    cleaned.append(item)

    return cleaned

# ==========================================
# 6. FULL HTML SCRAPING + META + SCHEMA
# ==========================================
def scrape_html(url):
    try:
        res = requests.get(url, headers=HEADERS, timeout=20)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        meta_title = soup.find("meta", property="og:title") or soup.find("title")
        meta_desc = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")

        if meta_title:
            title_val = meta_title["content"] if meta_title.has_attr("content") else meta_title.get_text()
        else:
            title_val = ""

        desc_val = meta_desc["content"] if (meta_desc and meta_desc.has_attr("content")) else ""

        meta = {
            "title": fix_mojibake(title_val),
            "description": fix_mojibake(desc_val)
        }

        raw_schemas = []
        for script in soup.find_all("script", type="application/ld+json"):
            raw_json = script.string or script.get_text()
            if not raw_json:
                continue
            try:
                raw_schemas.append(json.loads(raw_json))
            except Exception:
                pass

        main_md = clean_html(str(soup), extract_main=True)

        return {
            "meta": meta,
            "schema": normalize_schema(raw_schemas),
            "main_md": main_md
        }

    except Exception as e:
        print(f"[SCRAPE ERROR] {url}: {e}")
        return {"meta": {}, "schema": [], "main_md": ""}

# ==========================================
# 7. VALIDASI HEADING HIERARCHY
# ==========================================
def validate_headings(text):
    headings = re.findall(r'^(#{1,6})\s+', text, flags=re.MULTILINE)
    errors = []

    if not headings:
        return errors

    last_level = len(headings[0])
    for h in headings[1:]:
        level = len(h)
        if level - last_level > 1:
            errors.append(f"Lompatan heading: H{last_level} → H{level}")
        last_level = level

    return errors

# ==========================================
# 8. BROKEN LINK CHECKER (SUPPORT KURUNG)
# ==========================================
def extract_urls(text):
    urls = set()

    # Tangkap URL di dalam markdown link [teks](url) termasuk yang punya tanda kurung berimbang
    for match in re.finditer(r'\[[^\]]*\]\((https?://(?:[^()\s]+|\([^()\s]*\))+)\)', text):
        urls.add(match.group(1))

    # Tangkap URL polos di luar tanda kurung
    for match in re.finditer(r'(?<!\]\()(?<!\S)(https?://(?:[^()\s]+|\([^()\s]*\))+)', text):
        u = match.group(1).rstrip(".,;:")
        urls.add(u)

    return sorted(urls)

def check_links(text):
    links = extract_urls(text)
    broken = []

    for link in links:
        host = urlparse(link).netloc.lower()
        # Lewati host yang sering memblokir bot/HEAD otomatis
        if any(skip in host for skip in ["blob.core.windows.net", "unece.org"]):
            continue
        try:
            r = requests.head(link, headers=HEADERS, timeout=10, allow_redirects=True)
            if r.status_code in (403, 405):
                r = requests.get(link, headers=HEADERS, timeout=12, stream=True)
            if r.status_code >= 400:
                broken.append(f"{link} (HTTP {r.status_code})")
        except Exception:
            broken.append(f"{link} (unreachable)")

    return broken

# ==========================================
# 9. DUPLICATE CONTENT DETECTOR
# ==========================================
def detect_duplicates(contents):
    seen = {}
    duplicates = []

    for url, body in contents.items():
        normalized = re.sub(r'\s+', ' ', body).strip()
        if not normalized:
            continue
        key = hash(normalized[:800])
        if key in seen:
            duplicates.append((url, seen[key]))
        else:
            seen[key] = url

    return duplicates

# ==========================================
# 10. GENERATE LLMS
# ==========================================
def append_section(full, simple, section_title, items):
    full.append(f"## {section_title}\n\n")
    simple.append(f"## {section_title}\n\n")
    contents_map = {}

    for item in items:
        title = fix_mojibake(item["title"]["rendered"])
        link = item["link"]

        wp_body = clean_html(item["content"]["rendered"], extract_main=False)
        scraped = scrape_html(link)

        # Prioritaskan hasil scrape konten utama; gunakan wp_body jika scrape kosong
        body = scraped["main_md"] if len(scraped["main_md"]) >= len(wp_body) * 0.6 and scraped["main_md"] else wp_body

        heading_errors = validate_headings(body)
        broken_links = check_links(body)
        contents_map[link] = body

        full.append(f"### [{title}]({link})\n\n")
        full.append(f"**Meta Title:** {scraped['meta'].get('title', '')}\n\n")
        full.append(f"**Meta Description:** {scraped['meta'].get('description', '')}\n\n")

        if scraped["schema"]:
            full.append("**Schema JSON-LD:**\n\n```json\n")
            full.append(json.dumps(scraped["schema"], indent=2, ensure_ascii=False))
            full.append("\n```\n\n")

        full.append(body + "\n\n")

        if heading_errors:
            full.append("**Heading Errors:**\n")
            for err in heading_errors:
                full.append(f"- {err}\n")
            full.append("\n")

        if broken_links:
            full.append("**Broken Links:**\n")
            for bl in broken_links:
                full.append(f"- {bl}\n")
            full.append("\n")

        full.append("---\n\n")
        simple.append(f"- [{title}]({link})\n")

    return contents_map

def generate_llms():
    full = [HEADER_INFO]
    simple = [HEADER_INFO]
    all_contents = {}

    pages = fetch_wp("pages")
    all_contents.update(append_section(full, simple, "Halaman", pages))

    posts = fetch_wp("posts")
    all_contents.update(append_section(full, simple, "Artikel", posts))

    duplicates = detect_duplicates(all_contents)
    if duplicates:
        full.append("## Duplicate Content Detected\n\n")
        for dup in duplicates:
            full.append(f"- {dup[0]} duplikat dengan {dup[1]}\n")

    with open(OUTPUT_FULL, "w", encoding="utf-8") as f:
        f.writelines(full)

    with open(OUTPUT_SIMPLE, "w", encoding="utf-8") as f:
        f.writelines(simple)

    print("[DONE] LLMS v4.1 generated.")

# ==========================================
# 11. VALIDATOR
# ==========================================
def validate():
    size = os.path.getsize(OUTPUT_FULL) / 1024
    print(f"[SIZE] llms-full.txt = {size:.2f} KB")

    if size > MAX_RECOMMENDED_KB:
        print("[WARNING] File terlalu besar.")

    with open(OUTPUT_FULL, "r", encoding="utf-8") as f:
        content = f.read()

    mojibake = re.findall(r'(Ã.|Â.|â€.)', content)
    if mojibake:
        print("[WARNING] Mojibake terdeteksi.")
    else:
        print("[OK] Tidak ada mojibake.")

if __name__ == "__main__":
    generate_llms()
    validate()
