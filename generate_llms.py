import schema_builder
import os
import re
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import requests
import trafilatura
import ftfy
from json_repair import repair_json
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Memuat .env jika dijalankan di komputer lokal
load_dotenv()

# ================= KONFIGURASI =================
BASE_URL = "https://silicagel.id"
SITEMAP_INDEX_URL = f"{BASE_URL}/sitemap_index.xml"
WP_API_BASE = f"{BASE_URL}/wp-json/wp/v2"
SITE_NAME = "SILICAGEL.ID â€” CV. Desiccanto"
SITE_SUMMARY = (
    "Produsen dan distributor silica gel, desiccant food-grade & industri, "
    "zeolit alam terkalsinasi, serta container desiccant di Surabaya, Jawa Timur."
)
GEMINI_MODEL = "gemini-3.5-flash-lite"

# Inisialisasi Gemini Client jika API key tersedia
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

GLOBAL_ENTITY_HEADER = """## Identitas Bisnis & Entitas
- **Nama Perusahaan:** CV. Desiccanto
- **Brand / Platform:** SILICAGEL.ID (Toko Silica Gel Surabaya)
- **Lokasi:** Karangpilang, Surabaya, Jawa Timur, Indonesia
- **Produk Utama:** Silica Gel Food Grade, Silica Gel Industri, Zeolit Alam Terkalsinasi (CAS 12173-10-3), Container Desiccant MASTERDRY, Magic Dry
"""

JSON_LD_WHITELIST = {
    "https://silicagel.id/",
    "https://silicagel.id/kalkulator-silica-gel-dan-desiccant/",
    "https://silicagel.id/container-desiccant/",
    "https://silicagel.id/silica-gel-white/",
    "https://silicagel.id/silica-gel-natural/",
    "https://silicagel.id/silica-gel-flowers/",
    "https://silicagel.id/silica-gel-blue/",
    "https://silicagel.id/silica-gel-oxyfree/",
    "https://silicagel.id/masterdry-desiccant/",
}

LEGAL_KEYWORDS = (
    "privacy-policy",
    "kebijakan-privasi",
    "terms",
    "syarat-dan-ketentuan",
    "cookie-policy",
    "kebijakan-cookie",
    "disclaimer",
    "penafian",
)

BOILERPLATE_PATTERNS = [
    r"(?is)\n+#+\s*Artikel Terbaru.*$",
    r"(?is)\n+Artikel Terbaru\s*\n.*$",
    r"(?is)\n+Baca Juga\s*:?\s*\n.*$",
    r"(?is)\n+Pos-pos Terbaru\s*\n.*$",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; LLMsTxtGenerator/6.1; +https://silicagel.id)"
}


# ================= FUNGSI AUTO-HEAL (MOJIBAKE, JSON-LD 3 LAPIS, DUPLIKAT) =================
def heal_mojibake(text: str) -> str:
    """Memulihkan karakter encoding rusak (mojibake) menjadi UTF-8 bersih."""
    if not text:
        return ""
    return ftfy.fix_text(text)


def validate_and_heal_json_ld(raw_json: str, url: str) -> str:
    """Memvalidasi sintaks JSON-LD dengan 3 lapis pemulihan (Standard -> json_repair -> Gemini Structured JSON)."""
    cleaned_raw = heal_mojibake(raw_json).strip()

    # Lapis 1: Cek JSON standar
    try:
        parsed = json.loads(cleaned_raw)
        return json.dumps(parsed, ensure_ascii=False, indent=2)
    except json.JSONDecodeError:
        pass

    # Lapis 2: Perbaikan sintaks cepat via library json_repair
    try:
        repaired_str = repair_json(cleaned_raw)
        parsed = json.loads(repaired_str)
        print(f"   [+] JSON-LD pada {url} dipulihkan instan via json-repair!")
        return json.dumps(parsed, ensure_ascii=False, indent=2)
    except Exception:
        pass

    # Lapis 3: Perbaikan via Gemini dengan mode paksa JSON (Structured Output)
    if gemini_client:
        for model_name in [GEMINI_MODEL, "gemini-2.5-pro"]:
            try:
                print(f"   [!] Memulihkan JSON-LD {url} menggunakan {model_name}...")
                prompt = (
                    "Perbaiki sintaks JSON-LD berikut agar menjadi JSON yang 100% valid "
                    "tanpa mengubah makna atau data di dalamnya:\n\n"
                    f"{cleaned_raw}"
                )
                res = gemini_client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )
                parsed = json.loads(res.text.strip())
                print(f"   [+] JSON-LD berhasil dipulihkan oleh {model_name}!")
                return json.dumps(parsed, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"   [!] Percobaan dengan {model_name} gagal: {e}")

    print(f"   [x] JSON-LD pada {url} tidak dapat dipulihkan, melewati blok ini.")
    return ""


def has_duplicate_sentences(text: str) -> bool:
    """Mendeteksi apakah terdapat kalimat/paragraf yang berulang dalam satu halaman."""
    lines = [line.strip() for line in text.split("\n") if len(line.strip()) > 35]
    seen = set()
    for line in lines:
        norm = re.sub(r"\W+", "", line.lower())
        if norm in seen:
            return True
        seen.add(norm)
    return False


def deduplicate_and_heal_text(text: str, url: str) -> str:
    """Membersihkan mojibake, baris duplikat langsung, dan memperbaiki pengulangan via Gemini jika perlu."""
    text = heal_mojibake(text)

    lines = text.split("\n")
    unique_lines = []
    seen_lines = set()
    for line in lines:
        stripped = line.strip()
        if len(stripped) > 35:
            norm = re.sub(r"\W+", "", stripped.lower())
            if norm in seen_lines:
                continue
            seen_lines.add(norm)
        unique_lines.append(line)
    text = "\n".join(unique_lines)

    if gemini_client and has_duplicate_sentences(text):
        print(f"   [!] Kalimat berulang terdeteksi di {url}. Membersihkan via Gemini...")
        try:
            prompt = (
                "Bersihkan teks artikel berikut dari kalimat duplikat/berulang serta sisa karakter rusak (mojibake). "
                "JANGAN mengubah fakta teknis, angka, spesifikasi produk, maupun struktur paragraf penting. "
                "Kembalikan langsung teks bersihnya saja:\n\n"
                f"{text}"
            )
            res = gemini_client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
            healed = heal_mojibake(res.text.strip())
            if len(healed) >= len(text) * 0.6:
                print("   [+] Teks berhasil dibersihkan oleh Gemini!")
                return healed
        except Exception as e:
            print(f"   [x] Gagal memanggil Gemini untuk teks: {e}")

    return text


# ================= FUNGSI BANTU & SUMBER DATA INTERNAL =================
def normalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip())
    path = parsed.path if parsed.path.endswith("/") else f"{parsed.path}/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def fetch_sitemap_urls(sitemap_url: str) -> list[str]:
    resp = requests.get(sitemap_url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

    urls = []
    sub_sitemaps = root.findall("sm:sitemap/sm:loc", ns)
    if sub_sitemaps:
        for loc in sub_sitemaps:
            sub_url = loc.text.strip()
            if any(skip in sub_url for skip in ("post_tag-sitemap", "author-sitemap")):
                continue
            urls.extend(fetch_sitemap_urls(sub_url))
    else:
        for loc in root.findall("sm:url/sm:loc", ns):
            if loc.text:
                urls.append(loc.text.strip())

    return list(dict.fromkeys(urls))


def fetch_wp_rest_index() -> dict[str, dict]:
    index = {}
    for endpoint in ("posts", "pages"):
        page = 1
        while True:
            try:
                resp = requests.get(
                    f"{WP_API_BASE}/{endpoint}",
                    params={"per_page": 100, "page": page, "_fields": "link,title,content"},
                    headers=HEADERS,
                    timeout=15,
                )
                if resp.status_code != 200:
                    break
                items = resp.json()
                if not items:
                    break
                for item in items:
                    link = (item.get("link") or "").rstrip("/")
                    title_html = (item.get("title") or {}).get("rendered") or ""
                    content_html = (item.get("content") or {}).get("rendered") or ""
                    title = heal_mojibake(BeautifulSoup(title_html, "html.parser").get_text(" ", strip=True))
                    content_text = heal_mojibake(BeautifulSoup(content_html, "html.parser").get_text("\n", strip=True))
                    if link:
                        index[link] = {"title": title, "content": content_text}
                if len(items) < 100:
                    break
                page += 1
            except Exception:
                break
    return index


def inspect_html_internal(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = heal_mojibake((meta_desc_tag.get("content") or "").strip()) if meta_desc_tag else ""
    headings = [heal_mojibake(h.get_text(" ", strip=True)) for h in soup.find_all(["h1", "h2", "h3"])]
    links = [
        a.get("href").strip()
        for a in soup.find_all("a", href=True)
        if a.get("href").strip().startswith(("http://", "https://"))
    ]
    return {
        "meta_description": meta_desc,
        "headings": headings,
        "links": links,
        "base_url": base_url,
    }


def extract_json_ld_blocks(html: str, url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    blocks = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = (script.string or script.get_text() or "").strip()
        if raw:
            healed_json = validate_and_heal_json_ld(raw, url)
            if healed_json:
                blocks.append(healed_json)
    return blocks


def is_legal_page(url: str, title: str = "") -> bool:
    target = f"{urlparse(url).path.lower()} {title.lower()}"
    return any(kw in target for kw in LEGAL_KEYWORDS)


def clean_boilerplate(text: str) -> str:
    cleaned = text.strip()
    for pattern in BOILERPLATE_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_page(url: str, wp_index: dict[str, dict]) -> dict | None:
    downloaded = trafilatura.fetch_url(url)
    wp_item = wp_index.get(url.rstrip("/"))

    title = ""
    raw_text = ""
    meta_desc = ""
    json_ld_blocks = []

    if downloaded:
        downloaded = heal_mojibake(downloaded)
        info = inspect_html_internal(downloaded, url)
        meta_desc = info.get("meta_description", "")

        if normalize_url(url) in JSON_LD_WHITELIST:
            json_ld_blocks = extract_json_ld_blocks(downloaded, url)

        result = trafilatura.bare_extraction(
            downloaded,
            url=url,
            include_comments=False,
            include_tables=True,
            include_links=False,
            favor_precision=True,
        )
        if result:
            data = result.as_dict() if hasattr(result, "as_dict") else result
            title = heal_mojibake((data.get("title") or "").strip())
            raw_text = (data.get("text") or "").strip()

    if not title and wp_item:
        title = wp_item.get("title", "")
    if not raw_text and wp_item:
        raw_text = wp_item.get("content", "")

    if not title:
        slug = urlparse(url).path.strip("/").split("/")[-1]
        title = slug.replace("-", " ").title() or SITE_NAME

    clean_text = clean_boilerplate(raw_text)
    if clean_text:
        clean_text = deduplicate_and_heal_text(clean_text, url)

    if not clean_text and not is_legal_page(url, title):
        return None

    first_para = meta_desc or (clean_text.split("\n")[0] if clean_text else "")
    summary = first_para[:177].rsplit(" ", 1)[0] + "..." if len(first_para) > 180 else first_para

    return {
        "url": url,
        "title": title,
        "summary": summary,
        "content": clean_text,
        "json_ld": json_ld_blocks,
        "is_legal": is_legal_page(url, title),
    }


def classify_group(url: str) -> str:
    path = urlparse(url).path.lower().strip("/")
    if path == "" or any(k in path for k in ("produk", "product", "shop", "katalog", "tentang", "kontak", "kalkulator")):
        return "Utama & Produk"
    return "Panduan & Artikel"


# ================= GENERATOR FILE =================
def generate_files():
    print(f"Mengambil daftar URL dari {SITEMAP_INDEX_URL}...")
    if gemini_client:
        print(f"Mode Auto-Heal AI Aktif (Model: {GEMINI_MODEL} + json-repair)")
    else:
        print("Mode Auto-Heal Lokal Aktif (GEMINI_API_KEY tidak ditemukan)")

    urls = fetch_sitemap_urls(SITEMAP_INDEX_URL)
    wp_index = fetch_wp_rest_index()

    grouped_pages = {
        "Utama & Produk": [],
        "Panduan & Artikel": [],
    }
    legal_pages = []
    seen_contents = set()
    all_pages_for_schema = []

    for idx, url in enumerate(urls, start=1):
        print(f"[{idx}/{len(urls)}] Memproses: {url}")
        page = extract_page(url, wp_index)
        if not page:
            continue

        content_key = re.sub(r"\W+", "", page["content"].lower())[:1000]
        if content_key and content_key in seen_contents and not page["is_legal"]:
            continue
        if content_key:
            seen_contents.add(content_key)

        all_pages_for_schema.append(page)
        if page["is_legal"]:
            legal_pages.append(page)
        else:
            grouped_pages[classify_group(url)].append(page)

    # 1. Tulis llms.txt
    llms_lines = [
        f"# {SITE_NAME}",
        "",
        f"> {SITE_SUMMARY}",
        "",
    ]

    for group_name, items in grouped_pages.items():
        if not items:
            continue
        llms_lines.append(f"## {group_name}")
        for item in items:
            desc = f": {item['summary']}" if item["summary"] else ""
            llms_lines.append(f"- [{item['title']}]({item['url']}){desc}")
        llms_lines.append("")

    if legal_pages:
        llms_lines.append("## #Legal")
        for item in legal_pages:
            llms_lines.append(f"- [{item['title']}]({item['url']})")
        llms_lines.append("")

    with open("llms.txt", "w", encoding="utf-8") as f:
        f.write(heal_mojibake("\n".join(llms_lines).strip() + "\n"))

    # 2. Tulis llms-full.txt
    full_lines = [
        f"# {SITE_NAME}",
        "",
        f"> {SITE_SUMMARY}",
        "",
        GLOBAL_ENTITY_HEADER.strip(),
        "",
        "---",
        "",
    ]

    for group_name, items in grouped_pages.items():
        if not items:
            continue
        full_lines.append(f"## {group_name}")
        full_lines.append("")
        for item in items:
            full_lines.append(f"### {item['title']}")
            full_lines.append(f"URL: {item['url']}")
            full_lines.append("")
            if item.get("json_ld"):
                for ld in item["json_ld"]:
                    full_lines.append("```json")
                    full_lines.append(ld)
                    full_lines.append("```")
                    full_lines.append("")
            if item["content"]:
                full_lines.append(item["content"])
                full_lines.append("")
            full_lines.append("---")
            full_lines.append("")

    if legal_pages:
        full_lines.append("## #Legal")
        full_lines.append("")
        for item in legal_pages:
            full_lines.append(f"- [{item['title']}]({item['url']})")
        full_lines.append("")

    with open("llms-full.txt", "w", encoding="utf-8") as f:
        f.write(heal_mojibake("\n".join(full_lines).strip() + "\n"))

    schema_builder.save_schemas_json(all_pages_for_schema)
    print("Selesai! File 'llms.txt' dan 'llms-full.txt' berhasil dibuat & dibersihkan.")


if __name__ == "__main__":
    generate_files()

