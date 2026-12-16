import time
import logging
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

# ================= KONFIGURASI =================
DOMAIN = "https://silicagel.id"
SITEMAP_FILE = "sitemap_index.xml"
SITEMAP_URL = f"{DOMAIN}/{SITEMAP_FILE}"

MAX_WORKERS = 5
TIMEOUT = 15
DELAY_PER_REQ = 0.2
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
    "Accept-Encoding": "gzip, deflate, br"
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
            resp.headers.get("CF-Cache-Status") or
            resp.headers.get("X-LiteSpeed-Cache") or
            resp.headers.get("X-Cache") or
            resp.headers.get("X-Proxy-Cache") or
            "N/A"
        )
        return url, resp.status_code, cache_status, elapsed
    except Exception as e:
        elapsed = round(time.time() - start, 2)
        return url, 0, f"ERROR: {e}", elapsed

def main():
    logging.info(f"Memulai proses warm cache dari: {SITEMAP_URL}")
    start_all = time.time()

    urls = fetch_urls_from_sitemap(SITEMAP_URL)
    total_urls = len(urls)

    if total_urls == 0:
        logging.warning("Tidak ada URL yang ditemukan di sitemap.")
        return

    logging.info(f"Ditemukan {total_urls} URL. Memulai penyapuan dengan {MAX_WORKERS} worker...")

    sukses = 0
    gagal = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(warm_url, url): url for url in urls}
        for i, future in enumerate(as_completed(futures), 1):
            url, status, cache_header, duration = future.result()
            if status == 200:
                sukses += 1
                logging.info(f"[{i}/{total_urls}] {status} | Cache: {cache_header} | {duration}s | {url}")
            else:
                gagal += 1
                logging.warning(f"[{i}/{total_urls}] {status} | {cache_header} | {duration}s | {url}")

    total_time = round(time.time() - start_all, 2)
    logging.info(f"Selesai! Total: {total_urls} | Sukses: {sukses} | Gagal: {gagal} | Waktu: {total_time} detik.")

if __name__ == "__main__":
    main()
