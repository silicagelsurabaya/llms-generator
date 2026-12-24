#!/usr/bin/env python3
"""Bangun kalkulator-static.html: kalkulator lengkap (HTML + CSS + data JSON + <script src>)
TANPA PHP, siap ditempel ke blok "HTML Kustom" WordPress atau WPCode (Code Type: HTML Snippet).

Cara kerja: snippet PHP v2.5.0 dirender sekali di luar WordPress (php-wasm + stub fungsi WP),
lalu hasilnya (CSS + markup form + data JSON) disimpan sebagai HTML statis. Semua hitungan
tetap berjalan di browser lewat sg-kalkulator.js dari CDN jsDelivr; tidak ada PHP di WordPress
yang dieksekusi untuk kalkulator ini.

Butuh php-wasm CLI (tidak perlu PHP native):
  cd /tmp/phpwasm && bun add @php-wasm/cli
  PHP_WASM=/tmp/phpwasm/node_modules/.bin/php-wasm-cli python3 scripts/build_static_kalkulator.py

Jalankan ulang setiap kali kalkulator-desiccanto-v2.5.0.php atau sg-kalkulator.js berubah
(markup/data). Lalu salin hasilnya dari halaman preview (tab kalkulator-static.html).
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNIPPET = os.path.join(ROOT, "kalkulator-desiccanto-v2.5.0.php")
OUT = os.path.join(ROOT, "deploy", "wordpress", "wpcode", "kalkulator-static.html")
PHP_WASM = os.environ.get("PHP_WASM", "/tmp/phpwasm/node_modules/.bin/php-wasm-cli")

SCRIPT_URL = "https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js"

RUNNER = r"""<?php
define('ABSPATH', '/tmp/');
function add_action() {}
function add_filter() {}
function add_shortcode() {}
function wp_enqueue_script() {}
function wp_json_encode($d, $f = 0) { return json_encode($d, $f); }
function sanitize_text_field($s) { return is_scalar($s) ? trim(strip_tags((string) $s)) : ''; }
function wp_unslash($v) { return is_array($v) ? array_map('wp_unslash', $v) : stripslashes((string) $v); }
function esc_attr($s) { return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8'); }
function esc_html($s) { return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8'); }
function wp_nonce_field($a = -1, $n = '_wpnonce', $r = true, $e = true) { return ''; }
function selected($a, $b = true, $e = true) { $r = ((string) $a === (string) $b) ? ' selected="selected"' : ''; if ($e) { echo $r; } return $r; }
function checked($a, $b = true, $e = true) { $r = ((string) $a === (string) $b) ? ' checked="checked"' : ''; if ($e) { echo $r; } return $r; }
function is_admin() { return false; }
function is_singular($t = '') { return false; }
function in_the_loop() { return false; }
function is_main_query() { return false; }
function is_page($s = '') { return false; }
require SNIPPET_PATH;
echo sg_v23_render_full();
"""


def render():
    php = RUNNER.replace("SNIPPET_PATH", "'" + SNIPPET.replace("\\", "\\\\").replace("'", "\\'") + "'")
    with tempfile.NamedTemporaryFile("w", suffix=".php", delete=False, encoding="utf-8") as fh:
        fh.write(php)
        runner = fh.name
    try:
        res = subprocess.run([PHP_WASM, runner], capture_output=True, text=True, timeout=120)
    finally:
        os.unlink(runner)
    if res.returncode != 0 or "class=\"sg23-calculator" not in res.stdout:
        sys.stderr.write("Gagal merender snippet lewat php-wasm:\n" + res.stderr[-2000:] + "\n")
        sys.exit(1)
    return res.stdout


def main():
    body = render()
    # Pastikan tidak ada sisa yang hanya jalan di WordPress/PHP.
    for bad, why in (
        ("wp_nonce_field", "nonce WordPress"),
        ("<?php", "kode PHP"),
    ):
        if bad in body:
            sys.stderr.write("Output masih memuat %s (%s) — periksa stub/runner.\n" % (bad, why))
            sys.exit(1)
    script = (
        "\n<!-- Mesin hitung: sg-kalkulator.js dari CDN jsDelivr (repo GitHub silicagelsurabaya/kalkulator) -->\n"
        '<script src="' + SCRIPT_URL + '" id="sg23-kalkulator-js" data-no-defer="1" defer></script>\n'
    )
    html = (
        "<!-- Kalkulator Desiccanto & MasterDry — HTML statis (tanpa PHP).\n"
        "     Dihasilkan otomatis oleh scripts/build_static_kalkulator.py dari kalkulator-desiccanto-v2.5.0.php.\n"
        "     Tempel ke blok 'HTML Kustom' di halaman kalkulator, atau ke WPCode (Code Type: HTML Snippet). -->\n"
        + body.rstrip()
        + script
    )
    # Editor HTML WordPress/WPCode memakai HTMLHint dengan aturan space-tab-mixed-disabled='tab',
    # jadi indentasi spasi memunculkan peringatan kuning di setiap baris (tidak berbahaya, tapi
    # mengganggu). Baris di file ini tidak ada yang berada di dalam <pre>/<textarea>, jadi aman
    # memakai tab untuk indentasi.
    html = re.sub(r"(?m)^ +", lambda m: "\t" * ((len(m.group(0)) + 3) // 4), html)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("kalkulator-static.html: %d byte; script jsDelivr: %s" % (len(html), SCRIPT_URL in html))


if __name__ == "__main__":
    main()
