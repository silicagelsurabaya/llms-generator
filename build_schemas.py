#!/usr/bin/env python3
"""Ambil konten silicagel.id dari WP REST API lalu bangun schemas.json.

Dijalankan oleh GitHub Actions (.github/workflows/llms-generator.yml):
    python build_schemas.py
(llms.txt & llms-full.txt dibuat terpisah oleh generate_llms.py)

Alur:
    WP REST (pages + posts + categories) -> pages_data -> save_schemas_json()

Catatan:
- Hanya memakai library standar Python (tidak perlu pip install).
- llms.txt / llms-full.txt tidak disentuh oleh skrip ini.
- Kalau WordPress tidak bisa dihubungi, skrip keluar dengan kode 1 supaya
  workflow gagal dan tidak meng-commit schemas.json yang basi.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

from schema_builder import save_schemas_json

SITE = os.environ.get("SG_SITE", "https://silicagel.id").rstrip("/")
OUTPUT = os.environ.get("SG_SCHEMAS_OUTPUT", "schemas.json")
UA = "Mozilla/5.0 (compatible; silicagel-id-schema-bot/1.0; +https://silicagel.id)"
PER_PAGE = 100
TIMEOUT = 30
RETRIES = 3

# `_links` wajib ikut diminta agar WordPress mengirim `_embedded.wp:featuredmedia`.
POST_FIELDS = "link,title,excerpt,modified,date,categories,_links,_embedded"
CAT_FIELDS = "id,link,name,description,slug,parent,count"


class WPFetchError(RuntimeError):
    """Gagal mengambil data dari WP REST API."""


def _get(url: str, timeout: float = TIMEOUT):
    """GET JSON dengan beberapa kali percobaan; return (data, headers)."""
    last = None
    for attempt in range(1, RETRIES + 1):
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return json.loads(res.read().decode("utf-8")), res.headers
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last = exc
            if attempt < RETRIES:
                time.sleep(2 * attempt)
    raise WPFetchError(f"Gagal mengambil {url}: {last}")


def _collection(kind: str, fields: str) -> list:
    """Ambil seluruh item sebuah koleksi WP REST (mengikuti paginasi)."""
    items = []
    page = 1
    while True:
        query = urlencode(
            {"per_page": PER_PAGE, "page": page, "_embed": "wp:featuredmedia", "_fields": fields}
        )
        url = f"{SITE}/wp-json/wp/v2/{kind}?{query}"
        batch, headers = _get(url)
        if not isinstance(batch, list):
            raise WPFetchError(f"Respons bukan daftar untuk {url}")
        items.extend(batch)
        try:
            total_pages = int(headers.get("X-WP-TotalPages") or 1)
        except (TypeError, ValueError):
            total_pages = 1
        if page >= total_pages or not batch:
            break
        page += 1
    return items


def wp_item_to_page(item: dict) -> dict:
    """Ubah satu item WP REST (post/page/category) menjadi entri pages_data."""
    page = {
        "url": item.get("link", ""),
        "title": item.get("title") or item.get("name") or "",
        "summary": item.get("excerpt") or item.get("description") or "",
        "date_published": item.get("date"),
        "date_modified": item.get("modified"),
    }
    if item.get("_embedded"):
        page["_embedded"] = item["_embedded"]
    # Artikel: daftar ID kategori (untuk ItemList di halaman kategori).
    if item.get("categories"):
        page["categories"] = list(item["categories"])
    # Kategori: ID term & induknya (untuk menurunkan sub-kategori).
    # Hanya item kategori yang meminta field "id" (POST_FIELDS tidak meminta id).
    if item.get("id") is not None and "/category/" in (item.get("link") or ""):
        page["term_id"] = item["id"]
        page["parent"] = item.get("parent") or 0
    return page


def collect_pages(collection=None) -> list:
    """Kumpulkan semua halaman, artikel, dan kategori sebagai pages_data."""
    collection = collection or _collection
    pages = []
    for kind in ("pages", "posts"):
        for item in collection(kind, POST_FIELDS):
            page = wp_item_to_page(item)
            if page["url"]:
                pages.append(page)
    for item in collection("categories", CAT_FIELDS):
        page = wp_item_to_page(item)
        if page["url"]:
            pages.append(page)
    return pages


def main() -> int:
    try:
        pages = collect_pages()
    except WPFetchError as exc:
        print(f"GAGAL: {exc}", file=sys.stderr)
        return 1
    if not pages:
        print("GAGAL: WP REST API tidak mengembalikan halaman apa pun.", file=sys.stderr)
        return 1
    save_schemas_json(pages, OUTPUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
