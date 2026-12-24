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

MAX_WORKERS = 5
TIMEOUT = 15
DELAY_PER_REQ = 0.2
# Dua putaran: putaran 1 membentuk cache halaman di LiteSpeed (origin),
# putaran 2 memastikan edge HCDN sudah HIT (MISS pertama per edge itu normal).
PASSES = 2
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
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

def warm_url(url: str) -> tuple[str, int, str, float]:
    start = time.time()
    try:
        time.sleep(DELAY_PER_REQ)
        resp = session.get(url, timeout=TIMEOUT)
        elapsed = round(time.time() - start, 2)
        cache_status = (
            resp.headers.get("X-HCDN-Cache-Status") or
            resp.headers.get("X-LiteSpeed-Cache") or
            resp.headers.get("CF-Cache-Status") or
            resp.headers.get("X-Cache") or
            "N/A"
        )
        return url, resp.status_code, cache_status, elapsed
    except Exception as e:
        elapsed = round(time.time() - start, 2)
        return url, 0, f"ERROR: {e}", elapsed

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
        logging.warning("Tidak ada URL yang ditemukan di sitemap.")
        return

    logging.info(f"Ditemukan {len(urls)} URL. Memulai penyapuan dengan {MAX_WORKERS} worker...")
    for p in range(1, PASSES + 1):
        warm_pass(urls, f"putaran {p}/{PASSES}")

    logging.info(f"Selesai! Waktu total: {round(time.time() - start_all, 2)} detik.")

if __name__ == "__main__":
    main()
