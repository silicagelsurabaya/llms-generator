"""Validator JSON-LD offline untuk schemas.json (silicagel.id).

Pemakaian:
    python3 validate_schemas.py schemas.json
    python3 validate_schemas.py schemas.json --strict   # warning juga exit code 1
"""

import argparse
import json
import re
import sys
from collections import Counter
from urllib.parse import urlparse

ISO_DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?$"
)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, ctx: str, msg: str) -> None:
        self.errors.append(f"[ERROR] {ctx}: {msg}")

    def warn(self, ctx: str, msg: str) -> None:
        self.warnings.append(f"[WARN]  {ctx}: {msg}")


def _types(node: dict) -> set[str]:
    t = node.get("@type")
    if isinstance(t, str):
        return {t}
    if isinstance(t, list):
        return {x for x in t if isinstance(x, str)}
    return set()


def _valid_http_url(val) -> bool:
    if not isinstance(val, str) or not val.strip():
        return False
    p = urlparse(val.strip())
    return p.scheme in ("http", "https") and bool(p.netloc)


def _image_urls(val) -> list[str]:
    if isinstance(val, str):
        return [val]
    if isinstance(val, dict):
        u = val.get("url")
        return [u] if isinstance(u, str) else []
    if isinstance(val, list):
        out = []
        for item in val:
            out.extend(_image_urls(item))
        return out
    return []


def _check_ref_or_node(val, ref_ids: set[str], report: Report, ctx: str, field: str) -> None:
    if isinstance(val, dict):
        if "@id" in val and len(val) == 1:
            if val["@id"] not in ref_ids:
                report.err(ctx, f"{field} mereferensikan @id yang tidak ada di @graph: {val['@id']}")
        return
    if isinstance(val, list):
        for i, item in enumerate(val):
            _check_ref_or_node(item, ref_ids, report, ctx, f"{field}[{i}]")


def validate_page_schema(url: str, schema: dict, report: Report) -> None:
    ctx = url
    if not isinstance(schema, dict):
        report.err(ctx, "schema halaman bukan object JSON")
        return

    context = schema.get("@context")
    if context != "https://schema.org":
        report.err(ctx, f"@context harus 'https://schema.org', didapat: {context!r}")

    graph = schema.get("@graph")
    if not isinstance(graph, list) or not graph:
        report.err(ctx, "@graph harus berupa list non-kosong")
        return

    ids = [n.get("@id") for n in graph if isinstance(n, dict) and n.get("@id")]
    dup_ids = [k for k, v in Counter(ids).items() if v > 1]
    if dup_ids:
        report.err(ctx, f"@id ganda dalam satu @graph: {dup_ids}")
    id_set = set(ids)

    seen_types: Counter[str] = Counter()

    for idx, node in enumerate(graph):
        nctx = f"{url} -> graph[{idx}]"
        if not isinstance(node, dict):
            report.err(nctx, "node bukan dict")
            continue

        types = _types(node)
        if not types:
            report.err(nctx, "kehilangan @type")
            continue
        if not node.get("@id"):
            report.warn(nctx, "tidak memiliki @id")

        for t in types:
            seen_types[t] += 1

        # Cek referensi @id umum
        for ref_field in ("publisher", "author", "provider", "manufacturer", "isPartOf", "about", "breadcrumb", "mainEntity"):
            if ref_field in node:
                _check_ref_or_node(node[ref_field], id_set, report, nctx, ref_field)

        # Cek tanggal jika ada (tidak mewajibkan jika memang dihapus oleh test anti-karangan)
        for date_field in ("datePublished", "dateModified"):
            if date_field in node:
                val = node[date_field]
                if not isinstance(val, str) or not ISO_DATE_RE.match(val):
                    report.err(nctx, f"{date_field} bukan format ISO 8601 valid: {val!r}")

        # Validasi spesifik per tipe
        if "Organization" in types or "LocalBusiness" in types:
            for req in ("name", "url"):
                if not node.get(req):
                    report.err(nctx, f"Organization/LocalBusiness kurang '{req}'")
            if "url" in node and not _valid_http_url(node["url"]):
                report.err(nctx, f"Organization.url tidak valid: {node['url']!r}")
            logo_urls = _image_urls(node.get("logo"))
            if not logo_urls or not all(_valid_http_url(u) for u in logo_urls):
                report.warn(nctx, "Organization.logo kosong atau bukan URL HTTP(S)")
            addr = node.get("address")
            if not isinstance(addr, dict) or not addr.get("addressLocality"):
                report.warn(nctx, "LocalBusiness disarankan memiliki address.addressLocality")
            same_as = node.get("sameAs")
            if isinstance(same_as, list) and any(not _valid_http_url(u) for u in same_as):
                report.err(nctx, "Organization.sameAs mengandung URL tidak valid")

        if "WebPage" in types or "CollectionPage" in types or "ContactPage" in types or "AboutPage" in types:
            for req in ("url", "name"):
                if not node.get(req):
                    report.err(nctx, f"WebPage kurang '{req}'")
            if "url" in node and not _valid_http_url(node["url"]):
                report.err(nctx, f"WebPage.url tidak valid: {node['url']!r}")
            imgs = _image_urls(node.get("image"))
            if imgs and not all(_valid_http_url(u) for u in imgs):
                report.err(nctx, f"WebPage.image tidak valid: {imgs}")

        if "BreadcrumbList" in types:
            elems = node.get("itemListElement")
            if not isinstance(elems, list) or not elems:
                report.err(nctx, "BreadcrumbList tanpa itemListElement")
            else:
                for pos, item in enumerate(elems, start=1):
                    if not isinstance(item, dict):
                        report.err(nctx, f"Breadcrumb item[{pos}] bukan dict")
                        continue
                    if item.get("position") != pos:
                        report.err(nctx, f"Breadcrumb position tidak urut: dapat {item.get('position')}, harap {pos}")
                    if not item.get("name") or not _valid_http_url(item.get("item")):
                        report.err(nctx, f"Breadcrumb item[{pos}] kurang name/item URL valid")

        if "ItemList" in types:
            elems = node.get("itemListElement")
            if not isinstance(elems, list) or not elems:
                report.err(nctx, "ItemList kosong")
            elif node.get("numberOfItems") not in (None, len(elems)):
                report.warn(nctx, f"numberOfItems ({node.get('numberOfItems')}) != panjang itemListElement ({len(elems)})")

        if "FAQPage" in types:
            qs = node.get("mainEntity")
            if not isinstance(qs, list) or not qs:
                report.err(nctx, "FAQPage tanpa mainEntity")
            else:
                for qi, q in enumerate(qs):
                    ans = (q or {}).get("acceptedAnswer") if isinstance(q, dict) else None
                    if not (isinstance(q, dict) and q.get("@type") == "Question" and q.get("name")):
                        report.err(nctx, f"FAQ mainEntity[{qi}] bukan Question valid")
                    if not (isinstance(ans, dict) and ans.get("@type") == "Answer" and ans.get("text")):
                        report.err(nctx, f"FAQ mainEntity[{qi}] kurang acceptedAnswer.text")

        if "WebApplication" in types:
            for req in ("name", "url", "offers"):
                if not node.get(req):
                    report.err(nctx, f"WebApplication kurang '{req}'")
            offers = node.get("offers")
            if isinstance(offers, dict) and "price" not in offers:
                report.err(nctx, "WebApplication.offers kurang 'price'")

        if "Product" in types:
            for req in ("name", "offers"):
                if not node.get(req):
                    report.err(nctx, f"Product kurang '{req}'")
            imgs = _image_urls(node.get("image"))
            if not imgs or not all(_valid_http_url(u) for u in imgs):
                report.err(nctx, "Product Rich Results mewajibkan image URL valid")
            offers = node.get("offers")
            offer_list = offers if isinstance(offers, list) else ([offers] if isinstance(offers, dict) else [])
            if not offer_list:
                report.err(nctx, "Product tanpa Offer valid")
            for oi, off in enumerate(offer_list):
                if not isinstance(off, dict):
                    report.err(nctx, f"Product.offers[{oi}] bukan dict")
                    continue
                for oreq in ("price", "priceCurrency"):
                    if off.get(oreq) in (None, ""):
                        report.err(nctx, f"Product.offers[{oi}] kurang '{oreq}'")
                if not off.get("priceValidUntil"):
                    report.warn(nctx, f"Product.offers[{oi}] disarankan memiliki priceValidUntil")

        if "TechArticle" in types or "Article" in types:
            for req in ("headline", "author", "publisher"):
                if not node.get(req):
                    report.err(nctx, f"Article/TechArticle kurang '{req}'")
            imgs = _image_urls(node.get("image"))
            if not imgs or not all(_valid_http_url(u) for u in imgs):
                report.err(nctx, "Article/TechArticle mewajibkan image URL valid")
            if "datePublished" not in node:
                report.warn(nctx, "Article/TechArticle tanpa datePublished (cek kebijakan E-E-A-T/Rich Results)")

    if seen_types.get("WebPage", 0) + seen_types.get("CollectionPage", 0) + seen_types.get("ContactPage", 0) + seen_types.get("AboutPage", 0) == 0:
        report.warn(ctx, "tidak ada node halaman utama di @graph")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validasi offline schemas.json")
    parser.add_argument("schemas_json", help="Path ke file schemas.json")
    parser.add_argument("--strict", action="store_true", help="Perlakukan warning sebagai error")
    args = parser.parse_args()

    try:
        with open(args.schemas_json, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:
        print(f"[ERROR] Gagal membaca {args.schemas_json}: {exc}", file=sys.stderr)
        return 1

    if not isinstance(data, dict) or not data:
        print("[ERROR] schemas.json harus berupa JSON object {url: schema} non-kosong", file=sys.stderr)
        return 1

    report = Report()
    for url, schema in data.items():
        validate_page_schema(str(url), schema, report)

    for line in report.warnings:
        print(line)
    for line in report.errors:
        print(line, file=sys.stderr)

    print(
        f"Selesai: {len(data)} URL diperiksa, "
        f"{len(report.errors)} error, {len(report.warnings)} warning."
    )

    if report.errors:
        return 1
    if args.strict and report.warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
