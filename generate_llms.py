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
SITEMAP_INDEX_URL = f"{BASE_URL}/sitemaps.xml"
WP_API_BASE = f"{BASE_URL}/wp-json/wp/v2"
SITE_NAME = "SILICAGEL.ID — CV. Desiccanto"
SITE_SUMMARY = (
    "Produsen dan distributor silica gel, desiccant food-grade & industri, "
    "zeolit alam terkalsinasi, serta container desiccant di Surabaya, Jawa Timur."
)
GEMINI_MODEL = "gemini-3.5-flash-lite"

# ================= TEMPLATE llms.txt (format lama yang lengkap & rapi) =================
# Tautan memakai berkas .md; daftar & urutan kelompok mengikuti llms.txt lama (9 Des 2026).
# URL yang dulu bermasalah sudah dikoreksi: silica-gel-surabaya -> silica-gel-di-surabaya,
# artikel -> articles.
LLMS_TXT_TITLE = "SILICAGEL.ID | Silica Gel dan Desiccant Indonesia"

LLMS_TXT_SUMMARY = (
    "SILICAGEL.ID | Pusat informasi teknis silica gel & desiccant serta solusi pengendalian "
    "kelembapan dari DESICCANTO untuk kebutuhan industri dan ekspor Indonesia. Meliputi kalkulator "
    "dosis, panduan teknis, dan katalog resmi produsen dan distributor silica gel white, blue, "
    "orange, food grade, natural, oxyfree, pharmaceutical grade, bentonite clay, serta MasterDry "
    "Container Desiccant untuk kontainer ekspor di Surabaya, Jawa Timur."
)

LLMS_TXT_BUSINESS_INFO = """- Nama merek: DESICCANTO
- Alamat: Gunungsari Indah Blok U No. 5, Kedurus, Karangpilang, Surabaya 60223
- WhatsApp: +6281331949115
- Pembelian online: https://desiccanto.shop
- Bahasa: Indonesia
- Catatan: Hasil kalkulator merupakan estimasi teknis awal, bukan jaminan. Harga dan ketersediaan stok dapat berubah sewaktu-waktu; konfirmasi ke tim teknis sebelum pemesanan."""

# (judul, path relatif, deskripsi)
LLMS_TXT_GROUPS = [
    ("Harga dan Alat", [
        ("Daftar Harga Produk", "price-list-products.md", "Varian produk, spesifikasi kemasan, kegunaan, minimum order, dan estimasi harga silica gel serta desiccant Desiccanto."),
        ("Kalkulator Silica Gel & Desiccant", "kalkulator-silica-gel-dan-desiccant.md", "Alat hitung estimasi gramasi silica gel untuk kemasan dan jumlah unit MasterDry untuk kontainer ekspor, lengkap dengan langkah pengisian dan faktor keamanan."),
    ]),
    ("Produk Silica Gel", [
        ("Silica Gel: Jenis, Struktur dan Fungsi", "silica-gel.md", "Silica gel adalah material berbasis silikon dioksida sebagai pengendali kelembapan untuk menjaga produk tetap kering selama penyimpanan pengemasan & pengiriman."),
        ("Silica Gel Surabaya", "silica-gel-di-surabaya.md", "Ringkasan seluruh varian silica gel dan industrial desiccant yang tersedia di Surabaya beserta aplikasi industrinya."),
        ("Silica Gel White", "silica-gel-white.md", "Penyerap lembap putih non-indikator untuk kemasan makanan, farmasi, dan produk non-makanan."),
        ("Silica Gel White Surabaya", "silica-gel-white-surabaya.md", "Pasokan dan spesifikasi teknis silica gel white dari fasilitas Desiccanto di Surabaya."),
        ("Silica Gel White Sachet dan Curah", "silica-gel-white-sachet-dan-curah.md", "Spesifikasi produk silica gel white kemasan sachet hingga curah untuk kebutuhan industri dan pengemasan."),
        ("Silica Gel Blue: Panduan Pemakaian Aman", "silica-gel-blue.md", "Cara kerja perubahan warna indikator biru ke merah muda serta batas aman penggunaannya."),
        ("Silica Gel Blue Kamera", "silica-gel-blue-kamera.md", "Pemakaian silica gel blue di dry box untuk mencegah jamur pada lensa dan peralatan optik."),
        ("Silica Gel Orange", "silica-gel-orange.md", "Desiccant indikator bebas kobalt yang berubah dari oranye ke hijau saat jenuh, ramah lingkungan untuk industri dan laboratorium."),
        ("Silica Gel Natural", "silica-gel-natural.md", "Fungsi, manfaat, dan cara pakai silica gel berbahan mineral alami yang ekonomis."),
        ("Silica Gel Oxyfree", "silica-gel-oxyfree.md", "Penyerap oksigen (oxygen absorber) untuk mencegah ketengikan dan jamur pada makanan kering maupun berminyak."),
        ("Silica Gel Food Grade & Keamanan Pangan", "silica-gel-food-grade.md", "Syarat kemurnian silikon dioksida sintetis amorf dan standar keamanan kontak pangan."),
        ("Silica Gel Flowers", "silica-gel-flowers.md", "Silica gel bubuk halus khusus untuk mengeringkan dan mengawetkan bunga hidup."),
        ("Silica Gel Chromatography Powder", "silica-gel-chromatography-powder.md", "Spesifikasi ukuran partikel, distribusi pori, dan penggunaan serbuk silika amorf sebagai fase diam kromatografi."),
    ]),
    ("Desiccant Lainnya dan Container Desiccant", [
        ("Desiccant", "desiccant.md", "Solusi industrial desiccant berkapasitas tinggi untuk kemasan, ruang penyimpanan, gudang, dan pengiriman."),
        ("Bentonite Desiccant Clay Active", "bentonite-desiccant-clay-active.md", "Tinjauan kimia mineral kalsium montmorillonit dan performa adsorpsi desiccant berbahan lempung aktif."),
        ("Container Desiccant: MasterDry", "container-desiccant.md", "Pengertian container desiccant berbasis CaCl2, mekanisme pencegahan container rain, dan perbedaannya dengan silica gel biasa."),
        ("MasterDry Container Desiccant", "masterdry-container-desiccant.md", "Panduan penerapan MasterDry Container Desiccant untuk rantai pasok ekspor lintas laut beserta perhitungan kebutuhannya."),
        ("MasterDry Desiccant: Gudang & Container", "masterdry-desiccant.md", "Penggunaan strip dan paket MasterDry Desiccant untuk mencegah kondensasi di ruang gudang dan kontainer."),
        ("Magic Dry Desiccanto", "magic-dry-desiccanto.md", "Dehumidifier box berdaya serap tinggi untuk pengendalian kelembapan berlebih di lemari dan ruangan tertutup."),
        ("Serap Air Gantung 100ml", "serap-air-gantung-100ml.md", "Kantong penyerap kelembapan gantung untuk mencegah jamur dan bau apek pada pakaian di lemari."),
    ]),
    ("Panduan Memilih Jenis Desiccant", [
        ("Apa Itu Silica Gel? Fungsi, Jenis, Manfaat, dan Cara Menggunakannya", "apa-itu-silica-gel.md", "Pengantar komposisi silikon dioksida amorf, jenis-jenis silica gel, fungsi, dan panduan pemakaiannya."),
        ("Apa Itu Desiccant?", "apa-itu-desiccant.md", "Definisi desiccant, klasifikasi sorben, dan penerapannya di berbagai sektor industri."),
        ("Silica Gel vs Desiccant, Apa Bedanya?", "silica-gel-vs-desiccant.md", "Perbedaan kedua istilah serta panduan memilih untuk makanan, elektronik, dan industri."),
        ("Silica Gel White vs Silica Gel Blue", "silica-gel-white-vs-silica-gel-blue.md", "Perbandingan kapasitas adsorpsi, indikator warna, profil keamanan, dan aplikasi antara tipe white dan blue."),
        ("Silica Gel untuk Makanan, Apakah Aman?", "silica-gel-untuk-makanan.md", "Panduan keamanan penempatan sachet silica gel dalam kemasan pangan."),
        ("Panduan Memilih Container Desiccant Standar Ekspor", "container-desiccant-standar-ekspor.md", "Kriteria teknis memilih container desiccant standar ekspor agar komoditas tidak berjamur atau berkarat."),
        ("Bio-Based Desiccant", "bio-based-desiccant.md", "Kajian pengering biodegradable berbasis pati dan biopolimer sebagai alternatif ramah lingkungan."),
        ("Scented Desiccant Artinya", "scented-desiccant-artinya.md", "Pengertian dan cara kerja desiccant beraroma."),
        ("Analisis Komprehensif Scented Desiccant", "scented-desiccant.md", "Termodinamika sorpsi dan kinetika pelepasan aroma pada material hibrida adsorben."),
    ]),
    ("Perhitungan, Keamanan, dan Kajian Teknis", [
        ("Metode Menghitung Container Desiccant untuk Ekspor", "metode-menghitung-container-desiccant.md", "Cara menghitung kebutuhan unit container desiccant berdasarkan volume kontainer, kadar air kemasan/kayu, dan lama transit laut."),
        ("Menghitung Kebutuhan Desiccant dan Silica Gel", "menghitung-kebutuhan-desiccant-dan-silicagel.md", "Metodologi umum menentukan gramasi desiccant berdasarkan volume ruang, MVTR kemasan, dan target RH."),
        ("Volume Ruang Terhadap Desiccant", "volume-ruang-terhadap-desiccant.md", "Analisis hubungan volume ruang tertutup (enclosure) dengan kapasitas adsorpsi desiccant yang dibutuhkan."),
        ("Hubungan Silica Gel Terhadap Lembab", "hubungan-silicagel-terhadap-lembab.md", "Mekanisme isoterm adsorpsi dan cara silica gel menurunkan kelembapan relatif di ruang tertutup."),
        ("Adsorpsi vs Absorpsi", "adsorpsi-vs-absorpsi.md", "Perbedaan fisika-kimia antara adsorpsi permukaan (silica gel) dan absorpsi volume (kalsium klorida)."),
        ("Cara Regenerasi Silica Gel Jenuh", "cara-regenerasi-silica-gel-jenuh.md", "Prosedur pemanasan ulang, batas suhu aman, dan kinetika desorpsi untuk mengaktifkan kembali silica gel jenuh."),
        ("Jika Silica Gel Tertelan: Panduan P3K", "jika-silica-gel-tertelan.md", "Langkah pertolongan pertama jika butiran silica gel tertelan. Informasi edukasi, bukan pengganti saran dokter."),
        ("Analisis Silica Gel Blue & Batas Aman Penggunaannya", "analisis-keamanan-silica-gel-blue.md", "Tinjauan batas aman indikator warna biru dan pemisahannya dari produk konsumsi."),
        ("Silica Gel Blue Surabaya: Toksikologi", "silica-gel-blue-surabaya.md", "Analisis profil toksikologi indikator kobalt klorida pada silica gel blue dan protokol penanganan di industri."),
        ("Silica Gel di Surabaya: Sintesis, Karakterisasi, dan Aplikasi", "silica-gel-di-surabaya.md", "Kajian teknis sintesis material silika berbasis limbah agroindustri hingga komersialisasi desikan di Jawa Timur."),
    ]),
    ("Perusahaan dan Kontak", [
        ("Kontak", "hubungi-kami.md", "Saluran konsultasi teknis pengendalian kelembapan dan permintaan penawaran harga (RFQ) Desiccanto."),
        ("Tentang Desiccanto", "tentang-desiccanto.md", "Profil produsen Desiccanto, kapabilitas manufaktur, dan fokusnya pada solusi pengendalian kelembapan."),
        ("Produsen Silica Gel Desiccanto", "produsen-silica-gel-desiccanto.md", "Gambaran proses produksi, sintesis material berpori, dan kontrol kualitas produk Desiccanto."),
        ("Silica Gel Desiccanto Surabaya", "silica-gel-desiccanto-surabaya.md", "Layanan pasokan dan distribusi lini produk silica gel Desiccanto dari Surabaya."),
    ]),
]

LLMS_TXT_OPTIONAL_HEAD = [
    ("llms-full.txt", "llms-full.txt", "Teks lengkap seluruh halaman dan artikel teknis dalam satu file Markdown (berukuran besar)."),
    ("Artikel", "articles.md", "Indeks seluruh artikel tentang silica gel dan desiccant."),
]

LLMS_TXT_OPTIONAL_LEGAL = [
    ("Disclaimer", "disclaimer.md", "Batasan tanggung jawab atas informasi teknis di situs."),
    ("Syarat dan Ketentuan", "terms-conditions.md", "Ketentuan penggunaan situs SILICAGEL.ID."),
    ("Kebijakan Privasi", "kebijakan-privasi.md", "Kebijakan pengelolaan data pengunjung."),
    ("Kebijakan Cookie", "kebijakan-cookie.md", "Informasi penggunaan cookie pada situs."),
]

# Inisialisasi Gemini Client jika API key tersedia
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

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
            if any(skip in sub_url for skip in ("category-sitemap", "post_tag-sitemap", "author-sitemap")):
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


def _llms_md_url(path: str) -> str:
    if path.endswith(".txt"):
        return f"{BASE_URL}/{path}"
    return f"{BASE_URL}/{path}"


def build_llms_txt(grouped_pages: dict, legal_pages: list, sitemap_paths: set[str]) -> str:
    """Susun llms.txt dengan format lama: judul, ringkasan, info bisnis, kelompok bertema, .md."""
    lines = [
        f"# {LLMS_TXT_TITLE}",
        "",
        f"> {LLMS_TXT_SUMMARY}",
        "",
        "Informasi bisnis:",
        LLMS_TXT_BUSINESS_INFO,
        "",
    ]
    covered: set[str] = set()

    def entry_line(title: str, path: str, desc: str) -> str:
        suffix = f": {desc}" if desc else ""
        return f"- [{title}]({_llms_md_url(path)}){suffix}"

    for group_name, entries in LLMS_TXT_GROUPS:
        kept = []
        for title, path, desc in entries:
            base = path[:-3] if path.endswith(".md") else path
            if sitemap_paths and base not in sitemap_paths:
                continue  # halaman sudah tidak ada / dipindah -> jangan tautkan URL mati
            covered.add(base)
            kept.append((title, path, desc))
        if not kept:
            continue
        lines.append(f"## {group_name}")
        lines.append("")
        for title, path, desc in kept:
            lines.append(entry_line(title, path, desc))
        lines.append("")

    # Halaman baru yang belum masuk daftar kurasi tetap ditambahkan otomatis.
    extras = []
    for items in grouped_pages.values():
        for item in items:
            base = urlparse(item["url"]).path.strip("/")
            if not base or base in covered or base == "articles":
                continue
            covered.add(base)
            extras.append((item["title"], f"{base}.md", item["summary"]))
    if extras:
        lines.append("## Artikel Lainnya")
        lines.append("")
        for title, path, desc in extras:
            lines.append(entry_line(title, path, desc))
        lines.append("")

    optional = list(LLMS_TXT_OPTIONAL_HEAD)
    for title, path, desc in LLMS_TXT_OPTIONAL_LEGAL:
        base = path[:-3] if path.endswith(".md") else path
        if sitemap_paths and base not in sitemap_paths:
            continue
        covered.add(base)
        optional.append((title, path, desc))
    for item in legal_pages:
        base = urlparse(item["url"]).path.strip("/")
        if base and base not in covered:
            covered.add(base)
            optional.append((item["title"], f"{base}.md", item["summary"]))
    if optional:
        lines.append("## Optional")
        lines.append("")
        for title, path, desc in optional:
            lines.append(entry_line(title, path, desc))
        lines.append("")

    return heal_mojibake("\n".join(lines).strip() + "\n")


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

        if page["is_legal"]:
            legal_pages.append(page)
        else:
            grouped_pages[classify_group(url)].append(page)

    # 1. Tulis llms.txt (format lama: kelompok bertema, tautan .md, deskripsi kurasi)
    sitemap_paths = {urlparse(url).path.strip("/") for url in urls}
    with open("llms.txt", "w", encoding="utf-8") as f:
        f.write(build_llms_txt(grouped_pages, legal_pages, sitemap_paths))

    # 2. Tulis llms-full.txt
    # Pembuka llms-full.txt disamakan dengan llms.txt (judul, ringkasan, info bisnis).
    full_lines = [
        f"# {LLMS_TXT_TITLE}",
        "",
        f"> {LLMS_TXT_SUMMARY}",
        "",
        "Informasi bisnis:",
        LLMS_TXT_BUSINESS_INFO,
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

    print("Selesai! File 'llms.txt' dan 'llms-full.txt' berhasil dibuat & dibersihkan.")


if __name__ == "__main__":
    generate_files()
