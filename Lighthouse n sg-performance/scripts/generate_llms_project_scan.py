import os
import re
import chardet
import hashlib
from datetime import datetime

# =========================================================
# KONFIGURASI
# =========================================================

OUTPUT_FULL = "llms-full.txt"
OUTPUT_SIMPLE = "llms.txt"
OUTPUT_SITEMAP = "ai-sitemap.txt"

IGNORED_DIRS = {
    ".git", "__pycache__", "node_modules", "dist", "build",
    "vendor", "cache", "tmp"
}

IGNORED_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf",
    ".zip", ".exe", ".bin", ".woff", ".woff2", ".ttf"
}

IGNORED_FILES = {
    "generator_llms_full.py",
    OUTPUT_FULL,
    OUTPUT_SIMPLE,
    OUTPUT_SITEMAP
}

SAFE_EXT = {
    ".py", ".js", ".css", ".html", ".md", ".txt",
    ".json", ".xml", ".yml", ".yaml", ".ini", ".cfg",
    ".tex", ".bib"
}

HEADER = """
# SILICAGEL.ID | Silica Gel dan Desiccant Indonesia

> Panduan teknis dan informasi produk DESICCANTO tentang silica gel, desiccant, dan pengendalian kelembapan untuk pengemasan, penyimpanan, dan pengiriman.

Informasi bisnis:
- Merek: DESICCANTO
- Alamat: Gunungsari Indah Blok U No. 5, Kedurus, Karangpilang, Surabaya 60223
- WhatsApp: +6281331949115
- Pembelian online: https://desiccanto.shop
- Bahasa: Indonesia

Berkas ini memuat 50 halaman. Untuk daftar ringkas dan tautan ke sumber Markdown setiap halaman, lihat llms.txt.

Harga dan ketersediaan dapat berubah. Hasil kalkulator merupakan estimasi awal, bukan jaminan kinerja.

---
"""

# =========================================================
# FUNGSI PEMBACA FILE AMAN (ANTI MOJIBAKE)
# =========================================================

def read_file_clean(path):
    raw = open(path, "rb").read()
    enc = chardet.detect(raw)["encoding"] or "utf-8"

    try:
        text = raw.decode(enc, errors="replace")
    except:
        text = raw.decode("utf-8", errors="replace")

    text = text.replace("\ufffd", "")
    return text


# =========================================================
# MINIFY CSS & JS
# =========================================================

def minify_css_js(content, ext):
    if ext == ".css":
        content = re.sub(r"/\*.*?\*/", "", content, flags=re.S)
        content = re.sub(r"\s+", " ", content)
    elif ext == ".js":
        content = re.sub(r"//.*?$", "", content, flags=re.M)
        content = re.sub(r"/\*.*?\*/", "", content, flags=re.S)
        content = re.sub(r"\s+", " ", content)
    return content


# =========================================================
# SEMANTIC CHUNKING
# =========================================================

def semantic_chunk(content):
    chunks = []
    lines = content.split("\n")
    buffer = []

    for line in lines:
        if re.match(r"^#{1,6}\s", line):  # Markdown heading
            if buffer:
                chunks.append("\n".join(buffer))
                buffer = []
        elif re.match(r"^(def |class |function )", line):  # Code structure
            if buffer:
                chunks.append("\n".join(buffer))
                buffer = []
        buffer.append(line)

    if buffer:
        chunks.append("\n".join(buffer))

    return chunks


# =========================================================
# AI SITEMAP GENERATOR
# =========================================================

def generate_ai_sitemap(files):
    out = ["# AI Sitemap", f"Generated: {datetime.utcnow().isoformat()} UTC\n"]
    for f in files:
        out.append(f"- {f}")
    return "\n".join(out)


# =========================================================
# HASH VALIDATION
# =========================================================

def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


# =========================================================
# COLLECT FILES
# =========================================================

def collect_files(root):
    collected = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]

        for filename in filenames:
            if filename in IGNORED_FILES:
                continue

            ext = os.path.splitext(filename)[1].lower()
            if ext in IGNORED_EXT:
                continue

            full = os.path.join(dirpath, filename)
            rel = os.path.relpath(full, root)
            collected.append(rel)
    return sorted(collected)


# =========================================================
# GENERATOR UTAMA
# =========================================================

def generate_llms_full(root="."):
    files = collect_files(root)

    # SIMPLE OUTPUT (llms.txt)
    with open(OUTPUT_SIMPLE, "w", encoding="utf-8") as simple:
        simple.write("# llms.txt\n")
        simple.write("Ringkasan proyek untuk konsumsi LLM.\n\n")
        for f in files:
            simple.write(f"- {f}\n")

    # FULL OUTPUT (llms-full.txt)
    out = []
    out.append(HEADER)
    out.append("# llms-full.txt (Version 4.0)\n")
    out.append("Dokumentasi lengkap proyek untuk konsumsi LLM.\n")
    out.append("Fitur: semantic chunking, minify CSS/JS, AI sitemap.\n")
    out.append("\n---\n")

    # Table of Contents
    out.append("# Table of Contents\n")
    for i, f in enumerate(files, 1):
        out.append(f"{i}. `{f}`")
    out.append("\n---\n")

    # Process each file
    for f in files:
        full_path = os.path.join(root, f)
        content = read_file_clean(full_path)
        ext = os.path.splitext(f)[1].lower()

        if ext in {".css", ".js"}:
            content = minify_css_js(content, ext)

        chunks = semantic_chunk(content)
        hashed = sha1(full_path)

        out.append(f"\n\n## File: {f}")
        out.append(f"SHA1: `{hashed}`")

        for idx, chunk in enumerate(chunks, 1):
            out.append(f"\n### Chunk {idx}\n```")
            out.append(chunk)
            out.append("```")

    with open(OUTPUT_FULL, "w", encoding="utf-8") as full:
        full.write("\n".join(out))

    # AI Sitemap
    with open(OUTPUT_SITEMAP, "w", encoding="utf-8") as sm:
        sm.write(generate_ai_sitemap(files))

    return {
        "llms": OUTPUT_SIMPLE,
        "llms_full": OUTPUT_FULL,
        "sitemap": OUTPUT_SITEMAP,
        "files": len(files)
    }


# =========================================================
# WRAPPER UNTUK AGENT AI
# =========================================================

def agent_tool_generate_llms(args):
    root = args.get("root", ".")
    result = generate_llms_full(root)
    return {
        "status": "success",
        "generated": result,
        "timestamp": datetime.utcnow().isoformat()
    }


# =========================================================
# JSON SCHEMA UNTUK TOOL CALLING
# =========================================================

AGENT_TOOL_SCHEMA = {
    "name": "generate_llms_full",
    "description": "Generate llms.txt, llms-full.txt, and AI sitemap from project directory.",
    "parameters": {
        "type": "object",
        "properties": {
            "root": {
                "type": "string",
                "description": "Root directory of the project."
            }
        },
        "required": ["root"]
    }
}


# =========================================================
# VALIDASI OUTPUT
# =========================================================

def validate_output():
    return {
        "llms_exists": os.path.exists(OUTPUT_SIMPLE),
        "llms_full_exists": os.path.exists(OUTPUT_FULL),
        "sitemap_exists": os.path.exists(OUTPUT_SITEMAP),
        "llms_sha1": sha1(OUTPUT_SIMPLE) if os.path.exists(OUTPUT_SIMPLE) else None,
        "llms_full_sha1": sha1(OUTPUT_FULL) if os.path.exists(OUTPUT_FULL) else None,
    }


if __name__ == "__main__":
    print(agent_tool_generate_llms({"root": "."}))
