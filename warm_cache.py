import sys
import time
import logging
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
 
# ================= KONFIGURASI =================
DOMAIN = "https://silicagel.id"
# SEOPress melayani indeks sitemap di /sitemaps.xml (sitemap_index.xml -> 301).
SITEMAP_FILE = "sitemaps.xml"
SITEMAP_URL = f"{DOMAIN}/{SITEMAP_FILE}"
 
MAX_WORKERS = 1      # semula 5. Uji 18 Des 22:45: dari IP datacenter, 66 URL dgn 2 worker + jeda
                     # 1 dtk -> HTTP 200 hanya 16, sisanya 429 (rate limit HCDN/Hostinger).
                     # Jadi sapuan harus 1 worker berurutan + jeda panjang.
TIMEOUT = 20
DELAY_PER_REQ = 2.5  # semula 0.2: ~3 dtk per URL -> 66 URL x 2 putaran ~ 7 menit
# Dua putaran: putaran 1 membentuk cache halaman di LiteSpeed (origin),
# putaran 2 memastikan edge HCDN sudah HIT (MISS pertama per edge itu normal).
PASSES = 2
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
 
# 25 URL dengan TTFB > 500 ms menurut Ahrefs (crawl 23 Des 2026), urut dari
# yang paling lambat. Dihangatkan LEBIH DULU di setiap putaran (sebelum URL
# sitemap lainnya) supaya crawler Ahrefs menemukan cache LiteSpeed/HCDN sudah
# terisi. Daftar ini juga mencakup URL yang tidak ada di sitemap
# (/category/silica-gel-products/page/2/, /articles/, /hubungi-kami/,
# /kebijakan-privasi/, /disclaimer/).
PRIORITY_URLS = [
    "https://silicagel.id/silica-gel-oxyfree/",
    "https://silicagel.id/silica-gel-vs-desiccant/",
    "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/",
    "https://silicagel.id/silica-gel-orange/",
    "https://silicagel.id/apa-itu-silica-gel/",
    "https://silicagel.id/articles/",
    "https://silicagel.id/category/silica-gel-products/",
    "https://silicagel.id/category/silica-gel-products/silica-gel-non-foodgrade/",
    "https://silicagel.id/category/silica-gel-products/silica-gel-non-foodgrade/silica-gel-blue/",
    "https://silicagel.id/desiccant/",
    "https://silicagel.id/category/silica-gel-products/silica-gel-non-foodgrade/silica-gel-orange/",
    "https://silicagel.id/hubungi-kami/",
    "https://silicagel.id/serap-air-gantung-100ml/",
    "https://silicagel.id/kebijakan-privasi/",
    "https://silicagel.id/disclaimer/",
    "https://silicagel.id/category/silica-gel-products/page/2/",
    "https://silicagel.id/menghitung-kebutuhan-desiccant-dan-silicagel/",
    "https://silicagel.id/metode-menghitung-container-desiccant/",
    "https://silicagel.id/container-desiccant/",
    "https://silicagel.id/silica-gel-di-surabaya/",
    "https://silicagel.id/category/guide-tips/",
    "https://silicagel.id/silica-gel-white-sachet-dan-curah/",
    "https://silicagel.id/category/application/",
    "https://silicagel.id/category/desiccant-products/desiccant-serap-lembab-gantung/",
    "https://silicagel.id/silica-gel-chromatography-powder/",
]
# ===============================================
 
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
 
session = requests.Session()
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    # Jangan minta br: requests hanya bisa dekompresi brotli bila paket `brotli`
    # terpasang; tanpa itu resp.text berisi byte biner dan sitemap gagal diparse.
    "Accept-Encoding": "gzip, deflate"
})
 
def fetch_urls_from_sitemap(sitemap_url: str) -> list[str]:
    urls = []
    try:
        resp = session.get(sitemap_url, timeout=TIMEOUT)
        resp.raise_for_status()
 
        xml_text = resp.text.lstrip()
        if not xml_text.startswith("<"):
            logging.error(f"Respons bukan XML valid. Awal teks: {xml_text[:120]}")
            return []
 
        root = ET.fromstring(xml_text.encode("utf-8"))
        for elem in root.iter():
            if '}' in elem.tag:
                elem.tag = elem.tag.split('}', 1)[1]
 
        sitemaps = root.findall(".//sitemap/loc")
        if sitemaps:
            for sm in sitemaps:
                if sm.text:
                    urls.extend(fetch_urls_from_sitemap(sm.text.strip()))
        else:
            for loc in root.findall(".//url/loc"):
                if loc.text:
                    urls.append(loc.text.strip())
 
    except Exception as e:
        logging.error(f"Gagal mengambil sitemap {sitemap_url}: {e}")
 
    return list(dict.fromkeys(urls))
 
RETRY_STATUS = {403, 429, 500, 502, 503, 504, 508}
 
 
def warm_url(url: str) -> tuple[str, int, str, float]:
    """GET satu URL dengan retry + backoff untuk 403/429/5xx (termasuk 508
    Insufficient Resource dari Hostinger). Jangan pernah membanjiri origin:
    berhenti setelah 3 percobaan."""
    start = time.time()
    last = (url, 0, "ERROR: belum ada percobaan", 0.0)
    for attempt in range(1, 4):
        try:
            time.sleep(DELAY_PER_REQ * attempt)
            resp = session.get(url, timeout=TIMEOUT)
            elapsed = round(time.time() - start, 2)
            cache_status = (
                resp.headers.get("X-HCDN-Cache-Status") or
                resp.headers.get("X-LiteSpeed-Cache") or
                resp.headers.get("CF-Cache-Status") or
                resp.headers.get("X-Cache") or
                "N/A"
            )
            last = (url, resp.status_code, cache_status, elapsed)
            if resp.status_code not in RETRY_STATUS:
                return last
            if resp.status_code == 403:
                # 403 berulang = proteksi bot/WAF; jangan diteruskan memaksa.
                break
        except Exception as e:
            last = (url, 0, f"ERROR: {e}", round(time.time() - start, 2))
        time.sleep(min(30, 5 * attempt))
    return last
 
def warm_pass(urls: list[str], label: str) -> dict[str, int]:
    total_urls = len(urls)
    sukses = 0
    gagal = 0
    status_count: dict[str, int] = {}
 
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(warm_url, url): url for url in urls}
        for i, future in enumerate(as_completed(futures), 1):
            url, status, cache_header, duration = future.result()
            status_count[cache_header] = status_count.get(cache_header, 0) + 1
            if status == 200:
                sukses += 1
                logging.info(f"[{label} {i}/{total_urls}] {status} | Cache: {cache_header} | {duration}s | {url}")
            else:
                gagal += 1
                logging.warning(f"[{label} {i}/{total_urls}] {status} | {cache_header} | {duration}s | {url}")
 
    logging.info(f"[{label}] Total: {total_urls} | Sukses: {sukses} | Gagal: {gagal} | Status cache: {status_count}")
    return status_count
 
def main():
    logging.info(f"Memulai proses warm cache dari: {SITEMAP_URL}")
    start_all = time.time()
 
    urls = fetch_urls_from_sitemap(SITEMAP_URL)
    if not urls:
        # Jangan diam-diam sukses: sitemap gagal diambil (403/404/format salah)
        # harus terlihat sebagai kegagalan workflow.
        logging.error("Tidak ada URL yang ditemukan di sitemap — warm dibatalkan.")
        return 1
 
    # URL prioritas (TTFB Ahrefs > 500 ms) selalu di depan, lalu sisanya.
    priority = [u for u in dict.fromkeys(PRIORITY_URLS)]
    rest = [u for u in urls if u not in set(priority)]
    urls = priority + rest
    logging.info(f"Prioritas: {len(priority)} URL dihangatkan lebih dulu; sisanya {len(rest)} URL.")
    logging.info(f"Ditemukan {len(urls)} URL. Memulai penyapuan dengan {MAX_WORKERS} worker...")
    for p in range(1, PASSES + 1):
        warm_pass(urls, f"putaran {p}/{PASSES}")
 
    logging.info(f"Selesai! Waktu total: {round(time.time() - start_all, 2)} detik.")
    return 0
 
if __name__ == "__main__":
    sys.exit(main())
