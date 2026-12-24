#!/usr/bin/env python3
"""Sinkronkan folder deploy/ dari file sumber di root repo, lalu tulis ulang SEMUA-FILE.txt.

Jalankan: python3 scripts/build_deploy.py
- Menyalin skrip workflow + tes ke deploy/github-repo/
- Menyalin paket repo kalkulator terpisah ke deploy/kalkulator-repo/ (isi repo
  silicagelsurabaya/kalkulator: sg-kalkulator.js + tes + .gitignore + README)
- Menyalin mu-plugin + snippet kalkulator ke deploy/wordpress/
- Menulis deploy/SEMUA-FILE.txt (gabungan semua file, per bagian bernomor)
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPLOY = os.path.join(ROOT, "deploy")

GITHUB_FILES = [
    "generate_llms.py",
    "build_schemas.py",
    "schema_builder.py",
    "warm_cache.py",
    ".lighthouserc.json",
    ".github/workflows/llms-generator.yml",
    ".github/workflows/lighthouse.yml",
    "tests/test_schema_builder.py",
    "tests/test_build_schemas.py",
]
# Isi repo terpisah silicagelsurabaya/kalkulator: (sumber di workspace, tujuan di repo)
KALKULATOR_REPO_FILES = [
    ("calculator/sg-kalkulator.js", "sg-kalkulator.js"),
    ("tests/test_kalkulator_parity.py", "tests/test_kalkulator_parity.py"),
    ("tests/kalkulator_parity_harness.mjs", "tests/kalkulator_parity_harness.mjs"),
    ("tests/fixtures/kalkulator_cases.json", "tests/fixtures/kalkulator_cases.json"),
    ("kalkulator-repo/.gitignore", ".gitignore"),
    ("kalkulator-repo/README.md", "README.md"),
    ("kalkulator-repo/.github/workflows/test.yml", ".github/workflows/test.yml"),
]
# File lama di deploy/github-repo yang kini pindah ke deploy/kalkulator-repo
GITHUB_REPO_STALE = [
    "calculator",
    "tests/test_kalkulator_parity.py",
    "tests/kalkulator_parity_harness.mjs",
    "tests/fixtures",
]
MU_PLUGINS = ["github-schema-loader.php", "sg-performance.php"]
WPCODE_SNIPPET = "kalkulator-desiccanto-v2.5.0.php"

# (judul bagian, path relatif terhadap root, catatan tambahan)
SECTIONS = [
    ("KE GITHUB: generate_llms.py (generator llms.txt & llms-full.txt, dipulihkan)", "generate_llms.py", ""),
    ("KE GITHUB: build_schemas.py (pembuat schemas.json dari WP REST)", "build_schemas.py", ""),
    ("KE GITHUB: schema_builder.py", "schema_builder.py", ""),
    ("KE GITHUB: warm_cache.py (pemanas cache LiteSpeed + HCDN)", "warm_cache.py", ""),
    ("KE GITHUB: .lighthouserc.json", ".lighthouserc.json", ""),
    ("KE GITHUB: .github/workflows/llms-generator.yml", ".github/workflows/llms-generator.yml", ""),
    ("KE GITHUB: .github/workflows/lighthouse.yml", ".github/workflows/lighthouse.yml", ""),
    ("KE GITHUB: tests/test_schema_builder.py", "tests/test_schema_builder.py", ""),
    ("KE GITHUB: tests/test_build_schemas.py", "tests/test_build_schemas.py", ""),
    ("KE WORDPRESS: wp-content/mu-plugins/github-schema-loader.php", "github-schema-loader.php", ""),
    ("KE WORDPRESS: wp-content/mu-plugins/sg-performance.php", "sg-performance.php", ""),
    ("KE WORDPRESS (mu-plugin KALKULATOR, cara termudah): wp-content/mu-plugins/sg-kalkulator.php — sama persis dengan snippet v2.5.0 (dengan <?php di awal); tanpa setting WPCode", WPCODE_SNIPPET, ""),
    ("KE REPO KALKULATOR: sg-kalkulator.js (root repo — logika hitung + render hasil, disajikan CDN jsDelivr)", "calculator/sg-kalkulator.js", ""),
    ("KE REPO KALKULATOR: .gitignore", "kalkulator-repo/.gitignore", ""),
    ("KE REPO KALKULATOR: README.md", "kalkulator-repo/README.md", ""),
    ("KE REPO KALKULATOR: .github/workflows/test.yml (tes otomatis tanpa secret)", "kalkulator-repo/.github/workflows/test.yml", ""),
    ("KE REPO KALKULATOR: tests/test_kalkulator_parity.py", "tests/test_kalkulator_parity.py", ""),
    ("KE REPO KALKULATOR: tests/kalkulator_parity_harness.mjs", "tests/kalkulator_parity_harness.mjs", ""),
    ("KE REPO KALKULATOR: tests/fixtures/kalkulator_cases.json (data + 12 kasus uji + HTML hasil dari PHP — lebih baik diunggah sebagai file)", "tests/fixtures/kalkulator_cases.json", ""),
    ("KE WORDPRESS (WPCode): kalkulator-desiccanto-v2.5.0.php — GANTI snippet lama; salin TANPA baris pertama <?php (pakai juga file deploy/wordpress/wpcode/kalkulator-desiccanto-v2.5.0-wpcode.txt)", WPCODE_SNIPPET, ""),
]

BUNDLE_HEADER = """==============================================================================
SEMUA FILE DEPLOY JSON-LD + LLMS + OPTIMASI + KALKULATOR (v2.5.0) SILICAGEL.ID

Cara pakai: cari bagian bernomor, copy SELURUH isi antara penanda
'--- MULAI FILE ---' dan '--- AKHIR FILE ---', lalu tempel ke file tujuan
di GitHub / WordPress. Panduan lengkap: deploy/CARA-DEPLOY.md.

File yang lebih besar (fixture tes, schema_builder.py) sebaiknya diunggah
langsung sebagai file, bukan di-copy dari sini.
==============================================================================
"""


def sync():
    for rel in GITHUB_FILES:
        src = os.path.join(ROOT, rel)
        dst = os.path.join(DEPLOY, "github-repo", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    for rel in GITHUB_REPO_STALE:
        stale = os.path.join(DEPLOY, "github-repo", rel)
        if os.path.isdir(stale):
            shutil.rmtree(stale)
        elif os.path.exists(stale):
            os.remove(stale)
    for src_rel, dst_rel in KALKULATOR_REPO_FILES:
        src = os.path.join(ROOT, src_rel)
        dst = os.path.join(DEPLOY, "kalkulator-repo", dst_rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    for name in MU_PLUGINS:
        src = os.path.join(ROOT, name)
        dst = os.path.join(DEPLOY, "wordpress", "wp-content", "mu-plugins", name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    # Kalkulator sebagai mu-plugin: file yang sama persis dengan snippet v2.5.0 (termasuk <?php).
    # Opsional, tapi tidak butuh setting WPCode sama sekali (auto-load dari wp-content/mu-plugins/).
    shutil.copyfile(
        os.path.join(ROOT, WPCODE_SNIPPET),
        os.path.join(DEPLOY, "wordpress", "wp-content", "mu-plugins", "sg-kalkulator.php"),
    )
    wpcode_dir = os.path.join(DEPLOY, "wordpress", "wpcode")
    os.makedirs(wpcode_dir, exist_ok=True)
    snippet_src = os.path.join(ROOT, WPCODE_SNIPPET)
    shutil.copyfile(snippet_src, os.path.join(wpcode_dir, WPCODE_SNIPPET))
    with open(snippet_src, encoding="utf-8") as fh:
        text = fh.read()
    if text.startswith("<?php"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
    with open(os.path.join(wpcode_dir, "kalkulator-desiccanto-v2.5.0-wpcode.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    # Buang versi lama di folder wpcode agar tidak tertukar saat copy.
    keep = {os.path.basename(snippet_src), "kalkulator-desiccanto-v2.5.0-wpcode.txt", "kalkulator-static.html"}
    for name in os.listdir(wpcode_dir):
        if name not in keep:
            os.remove(os.path.join(wpcode_dir, name))


def write_bundle():
    out = [BUNDLE_HEADER]
    for i, (title, rel, _note) in enumerate(SECTIONS, 1):
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as fh:
            body = fh.read()
        if not body.endswith("\n"):
            body += "\n"
        out.append("\n" + "#" * 78 + "\n")
        out.append("# %d. %s\n" % (i, title))
        out.append("#" * 78 + "\n")
        out.append("--- MULAI FILE ---\n")
        out.append(body)
        out.append("--- AKHIR FILE ---\n")
    bundle_path = os.path.join(DEPLOY, "SEMUA-FILE.txt")
    with open(bundle_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(out))
    return bundle_path, sum(len(x) for x in out)


if __name__ == "__main__":
    sync()
    path, size = write_bundle()
    print("deploy/ disinkronkan; SEMUA-FILE.txt: %d bagian, %d byte" % (len(SECTIONS), size))
