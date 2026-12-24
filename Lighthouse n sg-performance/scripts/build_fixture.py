#!/usr/bin/env python3
"""Rekam ulang tests/fixtures/kalkulator_cases.json dari PHP (kalkulator-desiccanto-v2.5.0.php).

Fixture berisi: data komoditas/material, daftar input kasus uji, dan hasil yang
diharapkan (calc + HTML) dari sg_v23_calculate() / sg_v23_result_html().
JS (sg-kalkulator.js) wajib menghasilkan angka dan HTML yang sama
(diuji tests/test_kalkulator_parity.py).

Butuh php-wasm CLI (tidak perlu PHP native):
  cd /tmp/phpwasm && bun add @php-wasm/cli
  PHP_WASM=/tmp/phpwasm/node_modules/.bin/php-wasm-cli python3 scripts/build_fixture.py

Kasus lama dipertahankan; kasus baru di NEW_CASES ditambahkan (menimpa nama yang sama).
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNIPPET = os.path.join(ROOT, "kalkulator-desiccanto-v2.5.0.php")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "kalkulator_cases.json")
PHP_WASM = os.environ.get("PHP_WASM", "/tmp/phpwasm/node_modules/.bin/php-wasm-cli")

COMMENT = (
    "Fixture paritas kalkulator: dihasilkan dari PHP v2.5.0 (sg_v23_calculate + sg_v23_result_html) "
    "lewat scripts/build_fixture.py. JS (sg-kalkulator.js) harus menghasilkan angka dan HTML yang sama."
)

EXAMPLE_INPUT = {
    "sg23_product": "silica",
    "sg23_commodity": "beras",
    "sg23_method": "dimension",
    "sg23_length": "30",
    "sg23_width": "20",
    "sg23_height": "15",
    "sg23_duration": "30",
    "sg23_cargo_volume": "0",
    "sg23_material": "plastic-standard",
}

_SILICA_DEFAULT = {
    "sg23_product": "silica",
    "sg23_commodity": "beras",
    "sg23_method": "dimension",
    "sg23_length": "30",
    "sg23_width": "20",
    "sg23_height": "15",
    "sg23_quantity": "100",
    "sg23_duration": "30",
    "sg23_cargo_volume": "0",
    "sg23_material": "plastic-standard",
}

# Kasus usang yang dibuang saat fixture dibangun ulang.
RETIRED_CASES = (
    "silica_items_1media_100pcs",
    "silica_items_2media_100pcs",
    "silica_cargo_total_langsung",
    "err_item_count_zero",
    "err_item_count_float",
    "err_cargo_items_ge_volume",
)

# Kasus baru v2.5.0 (Suhu, Kelembapan Awal, Kelembapan Diinginkan, Faktor Keamanan,
# Volume Barang/Komoditi per media).
NEW_CASES = {
    "silica_temp_rh_sf": dict(
        _SILICA_DEFAULT, sg23_temp="31.5", sg23_target_rh="35", sg23_safety_factor="2.5"
    ),
    "silica_sf_15": dict(_SILICA_DEFAULT, sg23_safety_factor="1.5"),
    "silica_sf_3": dict(_SILICA_DEFAULT, sg23_safety_factor="3"),
    "silica_volume_temp30": {
        "sg23_product": "silica",
        "sg23_commodity": "kopi",
        "sg23_method": "volume",
        "sg23_volume": "12.5",
        "sg23_quantity": "250",
        "sg23_duration": "90",
        "sg23_material": "plastic-barrier",
        "sg23_cargo_volume": "4",
        "sg23_temp": "30",
        "sg23_target_rh": "30",
        "sg23_safety_factor": "2",
    },
    "err_temp_high": {"sg23_product": "silica", "sg23_temp": "61"},
    "err_temp_low": {"sg23_product": "silica", "sg23_temp": "-21"},
    "err_target_rh": {"sg23_product": "silica", "sg23_target_rh": "100"},
    "unknown_sf_falls_back": dict(_SILICA_DEFAULT, sg23_safety_factor="9"),
    # Kelembapan Awal (RH udara ruangan) kini diisi pengguna; default 60%.
    "silica_ambient_rh_60": dict(
        _SILICA_DEFAULT, sg23_ambient_rh="60", sg23_temp="30", sg23_target_rh="30"
    ),
    "silica_ambient_rh_80": dict(
        _SILICA_DEFAULT, sg23_ambient_rh="80", sg23_temp="30", sg23_target_rh="30"
    ),
    "err_ambient_rh_high": {"sg23_product": "silica", "sg23_ambient_rh": "100"},
    "err_ambient_le_target": {"sg23_product": "silica", "sg23_ambient_rh": "40", "sg23_target_rh": "40"},
    # Volume diisi per media lalu dikalikan Jumlah Media: 9 L x 100 media = 900 L.
    "silica_volume_9x100": {
        "sg23_product": "silica",
        "sg23_commodity": "beras",
        "sg23_method": "volume",
        "sg23_volume": "9",
        "sg23_quantity": "100",
        "sg23_duration": "30",
        "sg23_material": "plastic-standard",
        "sg23_cargo_volume": "0",
    },
    # Volume Barang/Komoditi (liter per media) = 5 L: 1 media 9 L -> headspace 4 L.
    "silica_cargo_5l_1media": {
        "sg23_product": "silica",
        "sg23_commodity": "beras",
        "sg23_method": "volume",
        "sg23_volume": "9",
        "sg23_quantity": "1",
        "sg23_duration": "30",
        "sg23_material": "plastic-standard",
        "sg23_cargo_volume": "5",
    },
    # 2 media x 9 L, Volume Barang/Komoditi 5 L per media -> barang 10 L, headspace 8 L.
    "silica_cargo_5l_2media": {
        "sg23_product": "silica",
        "sg23_commodity": "beras",
        "sg23_method": "volume",
        "sg23_volume": "9",
        "sg23_quantity": "2",
        "sg23_duration": "30",
        "sg23_material": "plastic-standard",
        "sg23_cargo_volume": "5",
    },
    # Default Jumlah Media = 1: volume 9 L x 1 media = 9 L total.
    "default_quantity_1": {"sg23_product": "silica"},
}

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
function selected($a, $b = true, $e = true) { return ''; }
function checked($a, $b = true, $e = true) { return ''; }
function is_admin() { return false; }
function is_singular($t = '') { return false; }
function in_the_loop() { return false; }
function is_main_query() { return false; }
function is_page($s = '') { return false; }
require SNIPPET_PATH;
$cases = json_decode(file_get_contents(CASES_PATH), true);
$out = array(
    'data' => array('commodities' => sg_v23_commodity_rules(), 'materials' => sg_v23_materials()),
    'expected' => array(),
    'example' => array(),
);
foreach ($cases['cases'] as $name => $post) {
    $_POST = $post;
    $calc = sg_v23_calculate();
    $out['expected'][$name] = array('calc' => $calc, 'html' => sg_v23_result_html($calc, false));
}
$_POST = $cases['example'];
$calc = sg_v23_calculate();
$out['example'] = array('input' => $cases['example'], 'html' => sg_v23_result_html($calc, true));
echo json_encode($out, JSON_UNESCAPED_UNICODE);
"""


def php_str(path):
    return "'" + path.replace("\\", "\\\\").replace("'", "\\'") + "'"


def main():
    cases = {}
    if os.path.exists(FIXTURE):
        with open(FIXTURE, encoding="utf-8") as fh:
            cases = json.load(fh).get("cases", {})
    for name in RETIRED_CASES:
        cases.pop(name, None)
    cases.update(NEW_CASES)
    payload = {"cases": cases, "example": EXAMPLE_INPUT}

    php = RUNNER.replace("SNIPPET_PATH", php_str(SNIPPET))
    with tempfile.TemporaryDirectory() as tmp:
        cases_path = os.path.join(tmp, "cases.json")
        runner = os.path.join(tmp, "runner.php")
        with open(cases_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        with open(runner, "w", encoding="utf-8") as fh:
            fh.write(php.replace("CASES_PATH", php_str(cases_path)))
        res = subprocess.run([PHP_WASM, runner], capture_output=True, text=True, timeout=120)
    if res.returncode != 0 or not res.stdout.startswith("{"):
        sys.stderr.write("PHP gagal: %s\n%s\n" % (res.stdout[-500:], res.stderr[-1500:]))
        sys.exit(1)
    out = json.loads(res.stdout)

    fixture = {
        "_comment": COMMENT,
        "data": out["data"],
        "cases": cases,
        "expected": out["expected"],
        "example": out["example"],
    }
    os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
    with open(FIXTURE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(fixture, ensure_ascii=False, separators=(",", ":")))
    print(
        "fixture: %d kasus, %d byte; example: %s"
        % (len(cases), os.path.getsize(FIXTURE), out["example"]["html"][:0] or "ok")
    )


if __name__ == "__main__":
    main()
