#!/usr/bin/env python3
"""Validator offline untuk schemas.json (tanpa akses jaringan)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

EXPECTED_CONTEXT = "https://schema.org"
CONTENT_TYPES = {"Article", "TechArticle", "BlogPosting", "WebPage", "CollectionPage", "Product"}


def _is_valid_http_url(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _node_types(node: dict[str, Any]) -> set[str]:
    raw = node.get("@type")
    if isinstance(raw, str):
        return {raw}
    if isinstance(raw, list):
        return {t for t in raw if isinstance(t, str)}
    return set()


def _validate_image(value: Any, loc: str, errors: list[str]) -> None:
    if value is None:
        errors.append(f"{loc}: 'image' kosong/None")
        return
    if isinstance(value, str):
        if not _is_valid_http_url(value):
            errors.append(f"{loc}: 'image' bukan URL http(s) valid ({value!r})")
        return
    if isinstance(value, list):
        if not value:
            errors.append(f"{loc}: 'image' list kosong")
            return
        for idx, item in enumerate(value):
            _validate_image(item, f"{loc}.image[{idx}]", errors)
        return
    if isinstance(value, dict):
        img_url = value.get("url") or value.get("@id")
        if not _is_valid_http_url(img_url):
            errors.append(f"{loc}: ImageObject tanpa 'url' http(s) valid")
        return
    errors.append(f"{loc}: tipe 'image' tidak didukung ({type(value).__name__})")


def _validate_offers(offers: Any, loc: str, errors: list[str]) -> None:
    if offers is None:
        errors.append(f"{loc}: 'offers' kosong/None")
        return
    offer_list = offers if isinstance(offers, list) else [offers]
    if not offer_list:
        errors.append(f"{loc}: 'offers' kosong")
        return
    for idx, offer in enumerate(offer_list):
        if not isinstance(offer, dict):
            errors.append(f"{loc}.offers[{idx}]: harus berupa objek JSON")
            continue
        if offer.get("@type") not in {"Offer", "AggregateOffer"}:
            errors.append(f"{loc}.offers[{idx}]: @type harus Offer atau AggregateOffer")
        price_keys = {"price", "lowPrice", "highPrice"}
        if not any(offer.get(k) not in (None, "") for k in price_keys):
            errors.append(f"{loc}.offers[{idx}]: kehilangan harga (price/lowPrice/highPrice)")
        if not offer.get("priceCurrency"):
            errors.append(f"{loc}.offers[{idx}]: kehilangan 'priceCurrency'")


def validate_schemas_data(data: Any, require_price_list_offers: bool = True) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(data, dict) or not data:
        return ["Root schemas.json harus berupa objek JSON non-kosong per URL."], warnings

    for url_key, doc in data.items():
        loc = f"[{url_key}]"
        if not isinstance(doc, dict):
            errors.append(f"{loc}: entri schema harus berupa objek JSON")
            continue

        context = doc.get("@context")
        if context != EXPECTED_CONTEXT:
            errors.append(f"{loc}: @context harus {EXPECTED_CONTEXT!r}, dapat {context!r}")

        graph = doc.get("@graph")
        if not isinstance(graph, list) or not graph:
            errors.append(f"{loc}: @graph harus berupa list non-kosong")
            continue

        seen_ids: set[str] = set()
        has_offer_on_page = False

        for idx, node in enumerate(graph):
            nloc = f"{loc}.@graph[{idx}]"
            if not isinstance(node, dict):
                errors.append(f"{nloc}: node harus berupa objek JSON")
                continue

            node_id = node.get("@id")
            if not isinstance(node_id, str) or not node_id.strip():
                errors.append(f"{nloc}: kehilangan '@id' valid")
            elif node_id in seen_ids:
                errors.append(f"{nloc}: duplikat '@id' dalam satu @graph ({node_id})")
            else:
                seen_ids.add(node_id)

            types = _node_types(node)
            if not types:
                errors.append(f"{nloc}: kehilangan '@type'")
                continue

            if types & CONTENT_TYPES:
                if "image" not in node:
                    errors.append(f"{nloc} ({'/'.join(sorted(types))}): kehilangan 'image'")
                else:
                    _validate_image(node["image"], f"{nloc}.image", errors)

            if "offers" in node:
                has_offer_on_page = True
                _validate_offers(node["offers"], nloc, errors)

            if "mainEntity" in node and isinstance(node["mainEntity"], dict):
                me = node["mainEntity"]
                if "offers" in me:
                    has_offer_on_page = True
                    _validate_offers(me["offers"], f"{nloc}.mainEntity", errors)

        is_price_list = "price-list" in str(url_key).lower()
        if require_price_list_offers and is_price_list and not has_offer_on_page:
            errors.append(f"{loc}: halaman price-list tidak memiliki 'offers' valid")

        if not any("WebPage" in _node_types(n) for n in graph if isinstance(n, dict)):
            warnings.append(f"{loc}: tidak ada node WebPage di @graph")

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validasi offline schemas.json")
    parser.add_argument("file", nargs="?", default="schemas.json", help="Path ke schemas.json")
    parser.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Perlakukan warning sebagai kegagalan (exit 1)",
    )
    parser.add_argument(
        "--no-require-price-offers",
        action="store_true",
        help="Jangan wajibkan offers pada URL yang mengandung 'price-list'",
    )
    args = parser.parse_args(argv)

    path = Path(args.file)
    if not path.is_file():
        print(f"ERROR: file tidak ditemukan: {path}", file=sys.stderr)
        return 1

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: JSON tidak valid di {path}: {exc}", file=sys.stderr)
        return 1

    errors, warnings = validate_schemas_data(
        payload,
        require_price_list_offers=not args.no_require_price_offers,
    )

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    if errors or (args.strict_warnings and warnings):
        print(
            f"Validasi GAGAL: {len(errors)} error, {len(warnings)} warning.",
            file=sys.stderr,
        )
        return 1

    print(f"Validasi OK: {len(payload)} URL diperiksa ({len(warnings)} warning).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
