import html
import os
import re
import sys
import time
import unicodedata
import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md

# ==========================================
# KONFIGURASI SITUS SILICAGEL.ID
# ==========================================
BASE_URL = "https://silicagel.id"
OUTPUT_FULL = "llms-full.txt"
OUTPUT_SIMPLE = "llms.txt"
MAX_RECOMMENDED_KB = 500

HEADER_INFO = """# SILICAGEL.ID | Silica Gel dan Desiccant Indonesia

> Panduan teknis dan informasi produk DESICCANTO tentang silica gel, desiccant, dan pengendalian kelembapan untuk pengemasan, penyimpanan, dan pengiriman.

Informasi bisnis:
- Merek: DESICCANTO
- Alamat: Gunungsari Indah Blok U No. 5, Kedurus, Karangpilang, Surabaya 60223
- WhatsApp: +6281331949115
- Pembelian online: https://desiccanto.shop
- Bahasa: Indonesia

Catatan: Harga dan ketersediaan dapat berubah. Hasil kalkulator merupakan estimasi awal, bukan jaminan kinerja.

---

"""

HEADERS = {
    "User-Agent": "SILICAGEL-LLMsGenerator/3.0"
}

# ==========================================
# 1. PERBAIKAN MOJIBAKE & KARAKTER RUSAK
# ==========================================
def fix_mojibake(text):
    if not text:
        return ""

    for _ in range(2):
        try:
            repaired = text.encode("latin-1").decode("utf-8")
            text = repaired
        except (UnicodeEncodeError, UnicodeDecodeError):
            break

    mojibake_map = {
        "Â°": "°", "Ã—": "×", "Ã·": "÷", "Â±": "±", "Âµ": "µ",
        "âˆ’": "−", "â€“": "–", "â€”": "—", "â‰¤": "≤", "â‰¥": "≥",
        "â‰ˆ": "≈", "âˆž": "∞", "â†’": "→", "â†”": "↔", "âˆ‘": "∑",
        "âˆš": "√", "Î”": "Δ", "Î©": "Ω", "Î¼": "μ", "Â²": "²",
        "Â³": "³", "Â¹": "¹", "Â·": "·", "\ufffd": ""
    }
    for bad, good in mojibake_map.items():
        text = text.replace(bad, good)

    return unicodedata.normalize("NFC", text)

# ==========================================
# 2. PERLINDUNGAN RUMUS LATEX & KIMIA
# ==========================================
def extract_and_protect_latex(text):
    latex_blocks = []

    def _replacer(match):
        raw_latex = match.group(0)
        clean_latex = re.sub(r'<[^>]+>', '', raw_latex)
        clean_latex = html.unescape(clean_latex)
        placeholder = f"LATEXPLACEHOLDER{len(latex_blocks)}END"
        latex_blocks.append((placeholder, clean_latex))
        return placeholder

    pattern = re.compile(
        r'(\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)\$[^\$\n]+?(?<!\\)\$)',
        re.DOTALL
    )
    return pattern.sub(_replacer, text), latex_blocks

def restore_latex(text, latex_blocks):
    for placeholder, clean_latex in latex_blocks:
        text = text.replace(placeholder, clean_latex)
    return text

# ==========================================
# 3. TARIK DATA DARI WP REST API
# ==========================================
def fetch_wp_content(endpoint):
    items = []
    page = 1
    print(f"[SCAN] Memindai /wp-json/wp/v2/{endpoint} ...")

    while True:
        url = f"{BASE_URL}/wp-json/wp/v2/{endpoint}?_fields=title,link,content,excerpt&per_page=100&page={page}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=20)
            if response.status_code != 200:
                break

            response.encoding = "utf-8"
            data = response.json()
            if not data:
                break

            items.extend(data)
            total_pages = int(response.headers.get("X-WP-TotalPages", 1))
            if page >= total_pages:
                break

            page += 1
            time.sleep(0.5)
        except Exception as e:
            print(f"[WARNING] Gagal pada {endpoint} halaman {page}: {e}")
            break

    return items

# ==========================================
# 4. PEMBERSIHAN HTML & KONVERSI MARKDOWN
# ==========================================
def clean_html_and_convert(raw_html):
    if not raw_html:
        return ""

    text = fix_mojibake(html.unescape(raw_html))
    text = re.sub(r'\[/?(?!latex)[a-zA-Z0-9_-]+[^\]]*\]', '', text)

    sub_map = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
    sup_map = str.maketrans("0123456789+-=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾")

    soup = BeautifulSoup(text, "html.parser")
    for bad_tag in soup(["script", "style", "iframe", "noscript", "svg", "form", "button"]):
        bad_tag.decompose()

    for math_span in soup.find_all(["span", "div"], class_=re.compile(r'(katex|mathjax|mjx)', re.I)):
        annotation = math_span.find("annotation", {"encoding": "application/x-tex"})
        if annotation and annotation.text:
            math_span.replace_with(f" ${annotation.text.strip()}$ ")

    for sub in soup.find_all("sub"):
        val = sub.get_text()
        sub.replace_with(val.translate(sub_map) if val.isdigit() else f"_{val}")

    for sup in soup.find_all("sup"):
        val = sup.get_text()
        sup.replace_with(val.translate(sup_map) if val.isdigit() else f"^{val}")

    protected_html, latex_blocks = extract_and_protect_latex(str(soup))
    markdown_text = md(protected_html, heading_style="ATX", bullets="-", strip=["img"])
    markdown_text = restore_latex(markdown_text, latex_blocks)
    markdown_text = fix_mojibake(markdown_text)

    md_text = re.sub(r'[\u200b-\u200d\ufeff]', '', markdown_text)
    lines = [line.rstrip() for line in md_text.splitlines()]
    md_text = "\n".join(lines)
    md_text = re.sub(r'\n{3,}', '\n\n', md_text)
    md_text = re.sub(r'^#{1,3}\s+', '#### ', md_text, flags=re.MULTILINE)
    return md_text.strip()

# ==========================================
# 5. VALIDASI HASIL & CEK MOJIBAKE
# ==========================================
def validate_outputs():
    print("\n[VALIDASI] Memeriksa llms-full.txt & llms.txt...")
    for fname in [OUTPUT_FULL, OUTPUT_SIMPLE]:
        if not os.path.exists(fname) or os.path.getsize(fname) == 0:
            print(f"[GAGAL] File {fname} kosong atau tidak ditemukan!")
            sys.exit(1)

    with open(OUTPUT_FULL, "r", encoding="utf-8") as f:
        content = f.read()

    size_kb = os.path.getsize(OUTPUT_FULL) / 1024
    mojibake_leaks = re.findall(r'(Ã[\x80-\xbf]|Â[\x80-\xbf]|â€[™“”–—•]|ï¿½)', content)

    print(f" -> Ukuran {OUTPUT_FULL} : {size_kb:.2f} KB")
    if size_kb > MAX_RECOMMENDED_KB:
        print(f" [PERINGATAN] Ukuran melebihi {MAX_RECOMMENDED_KB} KB.")
    if mojibake_leaks:
        print(f" [PERINGATAN] Sisa mojibake terdeteksi: {set(mojibake_leaks[:5])}")
    else:
        print(" -> Cek Mojibake          : BERSIH (0 karakter rusak)")

    print(" [STATUS] VALIDASI LULUS 100%!")

# ==========================================
# EKSEKUSI UTAMA
# ==========================================
def main():
    full_lines = [HEADER_INFO]
    simple_lines = [HEADER_INFO]

    # 1. Halaman Utama
    pages = fetch_wp_content("pages")
    if pages:
        full_lines.append("## Halaman Utama\n\n")
        simple_lines.append("## Halaman Utama\n\n")
        for item in pages:
            title = fix_mojibake(html.unescape(item["title"]["rendered"])).strip()
            link = item["link"].strip()
            body = clean_html_and_convert(item["content"]["rendered"])
            if body:
                full_lines.append(f"### [{title}]({link})\n\n{body}\n\n---\n\n")
                simple_lines.append(f"- [{title}]({link})\n")

    # 2. Artikel & Panduan Teknis
    posts = fetch_wp_content("posts")
    if posts:
        full_lines.append("\n## Artikel & Panduan Teknis\n\n")
        simple_lines.append("\n## Artikel & Panduan Teknis\n\n")
        for item in posts:
            title = fix_mojibake(html.unescape(item["title"]["rendered"])).strip()
            link = item["link"].strip()
            body = clean_html_and_convert(item["content"]["rendered"])
            if body:
                full_lines.append(f"### [{title}]({link})\n\n{body}\n\n---\n\n")
                simple_lines.append(f"- [{title}]({link})\n")

    with open(OUTPUT_FULL, "w", encoding="utf-8") as f:
        f.writelines(full_lines)

    with open(OUTPUT_SIMPLE, "w", encoding="utf-8") as f:
        f.writelines(simple_lines)

    validate_outputs()

if __name__ == "__main__":
    main()
