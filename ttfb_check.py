"""Cek TTFB + status cache untuk SEMUA URL di sitemap silicagel.id.

Dijalankan sesudah warm_cache.py, jadi angka TTFB yang dicatat adalah kondisi
cache hangat. Tanpa browser (hanya requests) -> ringan untuk seluruh URL sitemap.

Output:
- tabel ringkasan di log Actions,
- ringkasan Markdown di GITHUB_STEP_SUMMARY (bila ada),
- file ttfb-report.json (diunggah sebagai artifact).

Exit code 1 hanya bila ada URL non-200 atau lebih dari MAX_SLOW_RATIO URL
masih lambat (> WARN_TTFB_MS) sesudah warm — supaya job tidak gagal hanya
karena satu halaman kebetulan MISS.
"""
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from warm_cache import (
    DELAY_PER_REQ,
    MAX_WORKERS,
    SITEMAP_URL,
    fetch_clean,
    fetch_urls_from_sitemap,
)

WARN_TTFB_MS = 1500      # setelah warm seharusnya < 1 dtk; di atas 1,5 dtk dicatat lambat
MAX_SLOW_RATIO = 0.15    # toleransi URL lambat/non-200 sebelum job dianggap gagal
REPORT_FILE = "ttfb-report.json"


def check(url):
    start = time.perf_counter()
    try:
        time.sleep(DELAY_PER_REQ)
        resp = fetch_clean(url)
        # resp.elapsed = waktu sampai header respons diterima (TTFB), tanpa body.
        ttfb_ms = round(resp.elapsed.total_seconds() * 1000)
        return {
            "url": url,
            "status": resp.status_code,
            "ttfb_ms": ttfb_ms,
            "final_url": resp.url,
            "ls_cache": (resp.headers.get("X-LiteSpeed-Cache") or "").lower(),
            "hcdn": (resp.headers.get("X-HCDN-Cache-Status") or "").upper(),
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 - laporkan apa pun yang gagal
        return {
            "url": url,
            "status": 0,
            "ttfb_ms": round((time.perf_counter() - start) * 1000),
            "final_url": url,
            "ls_cache": "",
            "hcdn": "",
            "error": str(exc)[:200],
        }


def percentile(values, pct):
    if not values:
        return 0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, round((pct / 100) * (len(ordered) - 1)))
    return ordered[idx]


def main():
    urls = fetch_urls_from_sitemap(SITEMAP_URL)
    if not urls:
        print(f"Tidak ada URL di sitemap {SITEMAP_URL}", file=sys.stderr)
        return 1

    print(f"Cek TTFB {len(urls)} URL dari {SITEMAP_URL} ...")
    results = []
    consecutive_blocked = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(check, u): u for u in urls}
        for fut in as_completed(futures):
            res = fut.result()
            results.append(res)
            if res["status"] in (403, 429):
                consecutive_blocked += 1
                if consecutive_blocked >= 3:
                    print("Terdeteksi blokir 403/429 beruntun, menghentikan sisa pengecekan.", file=sys.stderr)
                    for pending in futures:
                        pending.cancel()
                    break
            else:
                consecutive_blocked = 0

    results.sort(key=lambda r: r["ttfb_ms"], reverse=True)

    ok = [r for r in results if r["status"] == 200]
    bad = [r for r in results if r["status"] != 200]
    blocked = sum(1 for r in results if r["status"] in (403, 429))
    slow = [r for r in ok if r["ttfb_ms"] > WARN_TTFB_MS]
    ttfb_all = [r["ttfb_ms"] for r in results]
    hcdn_hit = sum(1 for r in ok if r["hcdn"] == "HIT")
    ls_hit = sum(1 for r in ok if r["ls_cache"] == "hit")

    summary = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total": len(results),
        "status_200": len(ok),
        "blocked_403_429": blocked,
        "non_200": [{"url": r["url"], "status": r["status"], "error": r["error"]} for r in bad],
        "slow_over_warn": len(slow),
        "warn_ttfb_ms": WARN_TTFB_MS,
        "ttfb_ms": {
            "median": round(statistics.median(ttfb_all)) if ttfb_all else 0,
            "p95": percentile(ttfb_all, 95),
            "max": max(ttfb_all) if ttfb_all else 0,
        },
        "cache": {
            "hcdn_hit": hcdn_hit,
            "hcdn_miss_or_other": len(ok) - hcdn_hit,
            "litespeed_hit": ls_hit,
        },
        "slowest": [
            {"url": r["url"], "ttfb_ms": r["ttfb_ms"], "hcdn": r["hcdn"], "ls_cache": r["ls_cache"]}
            for r in results[:10]
        ],
        "results": results,
    }
    with open(REPORT_FILE, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    lines = [
        "## TTFB check — seluruh URL sitemap",
        "",
        f"- Diperiksa: **{len(results)}** URL | HTTP 200: **{len(ok)}** | non-200: **{len(bad)}**",
        f"- TTFB median **{summary['ttfb_ms']['median']} ms** | p95 **{summary['ttfb_ms']['p95']} ms** | maks **{summary['ttfb_ms']['max']} ms**",
        f"- HCDN HIT: **{hcdn_hit}/{len(ok)}** | LiteSpeed hit: **{ls_hit}/{len(ok)}** | lambat (> {WARN_TTFB_MS} ms): **{len(slow)}**",
        "",
        "### 10 URL paling lambat",
        "",
        "| TTFB (ms) | HCDN | LiteSpeed | URL |",
        "| ---: | --- | --- | --- |",
    ]
    for r in summary["slowest"]:
        lines.append(f"| {r['ttfb_ms']} | {r['hcdn'] or '-'} | {r['ls_cache'] or '-'} | {r['url']} |")
    if bad:
        lines += ["", "### Non-200", "", "| Status | URL | Error |", "| ---: | --- | --- |"]
        for r in bad[:20]:
            lines.append(f"| {r['status']} | {r['url']} | {r['error'] or '-'} |")
    text = "\n".join(lines)
    print(text)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")

    total_bad = len(bad) + len(slow)
    if total_bad / len(results) > MAX_SLOW_RATIO:
        print(f"GAGAL: {total_bad}/{len(results)} URL non-200 atau lambat (>{WARN_TTFB_MS} ms).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
