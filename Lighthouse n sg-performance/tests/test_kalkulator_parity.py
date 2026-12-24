"""Paritas kalkulator JS (sg-kalkulator.js) vs PHP (kalkulator-desiccanto-v2.5.0.php).

Fixture tests/fixtures/kalkulator_cases.json direkam dari PHP asli (sg_v23_calculate +
sg_v23_result_html) sehingga tes ini tidak butuh PHP saat berjalan di GitHub Actions.
File ini dipakai di dua tempat: repo kalkulator (sg-kalkulator.js di root, tanpa file
PHP — tes struktural snippet otomatis di-skip) dan repo llms-generator
(sg-kalkulator.js di calculator/, snippet PHP ada di root).
"""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = os.path.join(ROOT, "tests", "kalkulator_parity_harness.mjs")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "kalkulator_cases.json")
CALC_JS = next(
    (
        p
        for p in (
            os.path.join(ROOT, "calculator", "sg-kalkulator.js"),
            os.path.join(ROOT, "sg-kalkulator.js"),
        )
        if os.path.exists(p)
    ),
    os.path.join(ROOT, "sg-kalkulator.js"),
)
PHP_V240 = os.path.join(ROOT, "kalkulator-desiccanto-v2.5.0.php")


class KalkulatorParityTest(unittest.TestCase):
    def test_fixture_lengkap(self):
        with open(FIXTURE, encoding="utf-8") as fh:
            fixture = json.load(fh)
        self.assertGreaterEqual(len(fixture["cases"]), 12)
        self.assertEqual(len(fixture["data"]["commodities"]), 18)
        self.assertEqual(len(fixture["data"]["materials"]), 4)
        for name, item in fixture["expected"].items():
            self.assertIn("calc", item, name)
            self.assertIn("html", item, name)

    def test_paritas_js_php(self):
        if not os.path.exists(CALC_JS):
            self.skipTest("sg-kalkulator.js tidak ada")
        runtime = shutil.which("bun") or shutil.which("node")
        if not runtime:
            self.skipTest("bun/node tidak tersedia")
        proc = subprocess.run(
            [runtime, HARNESS, FIXTURE], cwd=ROOT, capture_output=True, text=True, timeout=60
        )
        try:
            result = json.loads(proc.stdout)
        except ValueError:
            self.fail("Harness JS gagal: %s %s" % (proc.stdout[-500:], proc.stderr[-500:]))
        self.assertEqual(result["failures"], [], "Selisih JS vs PHP:\n" + "\n".join(result["failures"][:10]))
        self.assertEqual(proc.returncode, 0)
        self.assertGreaterEqual(result["total"], 13)


class KalkulatorSnippetV250Test(unittest.TestCase):
    """Pemeriksaan struktural snippet PHP v2.5.0 (tanpa butuh PHP CLI)."""

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(PHP_V240):
            raise unittest.SkipTest("kalkulator-desiccanto-v2.5.0.php tidak ada di repo ini")
        with open(PHP_V240, encoding="utf-8") as fh:
            cls.php = fh.read()
        with open(CALC_JS, encoding="utf-8") as fh:
            cls.js = fh.read()

    def test_logika_js_tidak_lagi_inline_di_php(self):
        self.assertNotIn('id="sg23-script"', self.php)
        self.assertNotIn("function sg_v23_script(", self.php)
        # Tidak ada perhitungan yang dipindah keluar dari PHP fallback.
        self.assertIn("function sg_v23_calculate()", self.php)
        self.assertIn("function sg_v23_result_html(", self.php)

    def test_enqueue_cdn_github(self):
        self.assertIn("wp_enqueue_script(", self.php)
        self.assertIn(
            "https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js",
            self.php,
        )
        self.assertNotIn("llms-generator@main/calculator", self.php)
        self.assertIn("'sg23-kalkulator'", self.php)
        self.assertIn("'strategy' => 'defer'", self.php)
        self.assertIn("'in_footer' => true", self.php)
        # LiteSpeed Delay JS tidak boleh menunda script kalkulator.
        self.assertIn("data-no-defer=\"1\"", self.php)
        self.assertIn("add_filter('script_loader_tag', 'sg_v23_script_tag'", self.php)

    def test_data_json_dan_nonce_tetap_ada(self):
        self.assertIn('<script type="application/json" data-sg23-data>', self.php)
        self.assertIn("wp_json_encode($payload, JSON_HEX_TAG", self.php)
        self.assertIn("wp_nonce_field('sg23_calculate', 'sg23_nonce')", self.php)
        self.assertIn("wp_verify_nonce($nonce, 'sg23_calculate')", self.php)
        self.assertIn('<form method="post"', self.php)
        self.assertIn("add_shortcode('kalkulator_desiccanto_v23', 'sg_v23_render_full')", self.php)

    def test_auto_insert_halaman_kalkulator(self):
        # Mode WPCode Auto Insert: kalkulator disisipkan ke konten halaman tanpa shortcode.
        self.assertIn("add_filter('the_content', 'sg_v23_auto_insert'", self.php)
        self.assertIn("define('SG_V23_AUTO_PAGE', 'kalkulator-silica-gel-dan-desiccant')", self.php)
        self.assertIn("is_page(SG_V23_AUTO_PAGE)", self.php)
        self.assertIn("in_the_loop()", self.php)
        self.assertIn("is_main_query()", self.php)
        # Tidak dobel: render kedua dalam satu request mengembalikan string kosong.
        self.assertIn("static $rendered = false;", self.php)

    def test_markup_dan_selector_ui_js(self):
        for attr in (
            "data-sg23-root", "data-sg23-form", "data-sg23-product-input", "data-sg23-silica-fields",
            "data-sg23-masterdry-fields", "data-sg23-detail-title", "data-sg23-category",
            "data-sg23-commodity", "data-sg23-dimensions", "data-sg23-volume", "data-sg23-group",
        ):
            self.assertIn(attr, self.php, attr)
        for sel in (
            ".sg23-calculator[data-sg23-root]", "script[data-sg23-data]", "[data-sg23-form]",
            ".sg23-output-panel", "#sg23-result", "data-sg23-ready", "form.noValidate = true",
        ):
            self.assertIn(sel, self.js, sel)
        # Kunci data yang dipakai JS harus sama dengan yang dikirim PHP.
        for key in ("commodities", "materials", "category", "label", "wvtr"):
            self.assertIn(key, self.js, key)

    def test_mu_plugin_kalkulator_sama_dengan_sumber(self):
        # Versi mu-plugin = file sumber apa adanya (dengan <?php), jadi tidak butuh
        # setting WPCode dan selalu dijalankan WordPress.
        deploy = os.path.join(
            ROOT, "deploy", "wordpress", "wp-content", "mu-plugins", "sg-kalkulator.php"
        )
        if not os.path.exists(deploy):
            self.skipTest("deploy/ hanya ada di workspace lokal")
        with open(deploy, encoding="utf-8") as fh:
            body = fh.read()
        self.assertTrue(body.startswith("<?php"))
        self.assertEqual(body, self.php)
        self.assertIn("add_filter('the_content', 'sg_v23_auto_insert', 20);", body)

    def test_html_statis_tanpa_php(self):
        # kalkulator-static.html = hasil render snippet (HTML+CSS+data) tanpa PHP, untuk
        # blok "HTML Kustom" / WPCode HTML Snippet. Dibangun oleh scripts/build_static_kalkulator.py.
        static = os.path.join(ROOT, "deploy", "wordpress", "wpcode", "kalkulator-static.html")
        if not os.path.exists(static):
            self.skipTest("deploy/ hanya ada di workspace lokal")
        with open(static, encoding="utf-8") as fh:
            body = fh.read()
        self.assertNotIn("<?php", body)
        self.assertEqual(body.count('class="sg23-calculator'), 1)
        self.assertEqual(body.count('data-sg23-data'), 1)
        self.assertIn('id="sg23-style"', body)
        self.assertIn(
            '<script src="https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js"'
            ' id="sg23-kalkulator-js" data-no-defer="1" defer></script>',
            body,
        )
        # Editor HTML WordPress/WPCode (HTMLHint) memakai space-tab-mixed-disabled='tab':
        # indentasi spasi memunculkan peringatan kuning di tiap baris. Pakai tab.
        self.assertEqual([n for n, line in enumerate(body.split("\n"), 1) if line[:1] == " "], [])
        # v2.5.0: label silica + tiga input baru ada di HTML statis; default Faktor Keamanan 2x.
        for label in ("Detail Media &amp; Barang/Komoditas", "Jumlah Media", "Material Media"):
            self.assertIn(label, body, label)
        for old_label in ("Detail Kemasan", "Detail Media Penyimpanan", "Jumlah Kemasan", "Material Kemasan", "Data Komoditas &amp; Kemasan"):
            self.assertNotIn(old_label, body, old_label)
        self.assertIn("Data Komoditas &amp; Media Penyimpanan", body)
        for field in ('id="sg23_temp"', 'id="sg23_ambient_rh"', 'id="sg23_target_rh"', 'id="sg23_safety_factor"',
                      'id="sg23_cargo_volume"'):
            self.assertEqual(body.count(field), 1, field)
        self.assertNotIn('id="sg23_item_count"', body)
        self.assertNotIn("Jumlah Barang", body)
        self.assertIn('<label for="sg23_ambient_rh">Kelembapan Awal</label>', body)
        self.assertIn('<label for="sg23_cargo_volume">Volume Barang/Komoditi</label>', body)
        self.assertIn('<label for="sg23_volume">Volume Ruang Kosong</label>', body)
        self.assertNotIn("liter per media", body)
        self.assertNotIn("per media", body)
        self.assertNotIn("Faktor Komoditas", body)
        self.assertIn("Jenis Barang/Komoditas", body)
        self.assertNotIn("2,5 (Beras)", body)
        self.assertIn('id="sg23_volume" name="sg23_volume" type="number" min="0.1" max="1000000" step="0.1" value="9"', body)
        # Tata letak baru: Volume Barang | RH Awal | RH Diinginkan satu baris, lalu teks headspace;
        # baris lingkungan di bawahnya tinggal Suhu | Faktor Keamanan.
        order = ["sg23-cargo-block", 'id="sg23_cargo_volume"', 'id="sg23_ambient_rh"', 'id="sg23_target_rh"',
                 "Headspace = Volume Ruang Kosong − Volume Barang/Komoditi. Isi <strong>0</strong> jika menghitung kapasitas ruang kosong penuh.",
                 'class="sg23-env-row"', 'id="sg23_temp"', 'id="sg23_safety_factor"']
        positions = [body.index(token) for token in order]
        self.assertEqual(positions, sorted(positions), order)
        cargo_start = body.index('class="sg23-cargo-fields"')
        env_start = body.index('class="sg23-env-row"')
        env_end = body.index('<small class="sg23-help">Suhu mengikuti', env_start)
        cargo_html = body[cargo_start:env_start]
        env_html = body[env_start:env_end]
        self.assertEqual(cargo_html.count("<label "), 3)
        self.assertIn("Kelembapan Awal", cargo_html)
        self.assertIn("Kelembapan Diinginkan", cargo_html)
        self.assertEqual(env_html.count("<label "), 2)
        self.assertIn("Suhu", env_html)
        self.assertIn("Faktor Keamanan", env_html)
        self.assertNotIn("Kelembapan", env_html)
        # Teks headspace berada di bawah baris volume (setelah field RH, sebelum env-row).
        self.assertLess(body.index('id="sg23_target_rh"'), body.index("Headspace = Volume Ruang Kosong − Volume Barang/Komoditi."))
        self.assertIn(".sg23-cargo-fields{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))", body)
        self.assertIn('id="sg23_quantity" name="sg23_quantity" type="number" min="1" max="100000" step="1" value="1"', body)
        self.assertNotIn('name="sg23_quantity" type="number" min="1" max="100000" step="1" value="100"', body)
        self.assertIn('id="sg23_ambient_rh" name="sg23_ambient_rh" type="number" min="1" max="99" step="1" value="60"', body)
        self.assertIn('<option value="1.5" >1,5x</option>', body)
        self.assertIn('<option value="2"  selected="selected">2x</option>', body)
        self.assertIn('<option value="2.5" >2,5x</option>', body)
        self.assertIn('<option value="3" >3x</option>', body)

    def test_input_baru_v250_silica(self):
        # v2.5.0: label silica diganti "media" + input Suhu, Kelembapan Diinginkan,
        # Faktor Keamanan (1,5x/2x/2,5x/3x, default 2x) di PHP dan JS.
        for label in ("Detail Media &amp; Barang/Komoditas", "Jumlah Media", "Material Media"):
            self.assertIn(label, self.php, label)
        self.assertIn("Detail Media & Barang/Komoditas", self.js)
        self.assertNotIn("Detail Media Penyimpanan", self.php)
        self.assertNotIn("Detail Media Penyimpanan", self.js)
        self.assertIn("Data Komoditas &amp; Media Penyimpanan", self.php)
        self.assertNotIn("Data Komoditas &amp; Kemasan", self.php)
        # Label lama hanya boleh tersisa di komentar changelog header PHP, bukan di markup/pesan.
        for old in (
            '<label for="sg23_quantity">Jumlah Kemasan</label>',
            '<label for="sg23_material">Material Kemasan</label>',
            "<h3>Data Komoditas &amp; Kemasan</h3>",
            "'Detail Kemasan' :",
            "kemasan harus", "ruang kosong kemasan", "kosong kemasan (",
        ):
            self.assertNotIn(old, self.php, old)
            self.assertNotIn(old, self.js, old)
        for field in ("sg23_temp", "sg23_ambient_rh", "sg23_target_rh", "sg23_safety_factor",
                      "sg23_cargo_volume"):
            self.assertIn('name="%s"' % field, self.php, field)
            self.assertIn("'%s'" % field, self.js, field)
        self.assertIn('<label for="sg23_ambient_rh">Kelembapan Awal</label>', self.php)
        # Jumlah Barang dihapus: Volume Barang/Komoditi diisi total volume barang per media.
        for side in (self.php, self.js.replace("\\'", "'")):
            self.assertNotIn("Jumlah Barang", side)
            self.assertNotIn("sg23_item_count", side)
            self.assertNotIn("item_count", side)
            self.assertIn('<label for="sg23_cargo_volume">Volume Barang/Komoditi</label>', self.php)
            self.assertNotIn("Volume Barang/Komoditi (liter per media)", self.php)
            self.assertIn("'Volume barang/komoditi harus lebih kecil dari volume ruang kosong media ('", side)
            self.assertIn("cargo_volume_per_package", side)
        self.assertIn("Headspace = Volume Ruang Kosong − Volume Barang/Komoditi. Isi <strong>0</strong> jika menghitung kapasitas ruang kosong penuh.", self.php)
        # Jumlah Media default 1 (bukan 100) supaya 9 L per media tidak berubah jadi 900 L.
        self.assertIn("sg_v23_number('sg23_quantity', 1)", self.php)
        self.assertIn("readNumber(input, 'sg23_quantity', 1)", self.js)
        self.assertNotIn("sg_v23_number('sg23_quantity', 100)", self.php)
        self.assertNotIn("readNumber(input, 'sg23_quantity', 100)", self.js)
        self.assertIn("sg_v23_num_text('sg23_quantity', '1')", self.php)
        # Volume diisi per media: label eksplisit (sebelumnya "Volume Ruang Kosong (liter)").
        self.assertIn('<label for="sg23_volume">Volume Ruang Kosong</label>', self.php)
        self.assertNotIn('<label for="sg23_volume">Volume Ruang Kosong (liter per media)</label>', self.php)
        # "liter per media" tidak tampil di UI mana pun (label/teks bantuan/HTML statis).
        self.assertNotIn("liter per media", self.php)
        # Teks UI di JS (label/pesan) juga tidak memuat "per media".
        self.assertNotIn("liter per media", self.js)
        # Faktor komoditas tetap dihitung (data) tapi tidak ditampilkan; rincian hasil
        # menampilkan "Jenis Barang/Komoditas" tanpa angka faktor.
        for side in (self.php, self.js.replace("\\'", "'")):
            self.assertNotIn("'Faktor Komoditas'", side)
            self.assertIn("'Jenis Barang/Komoditas'", side)
        self.assertNotIn("commodity_factor'], 1) . ' ('", self.php)
        self.assertIn("'commodity_factor' => $commodity_factor", self.php)
        self.assertIn("'Kelembapan awal harus antara 1% dan 99%.'", self.php)
        self.assertIn("'Kelembapan awal harus antara 1% dan 99%.'", self.js)
        self.assertIn("'Kelembapan awal harus lebih besar dari kelembapan yang diinginkan.'", self.php)
        self.assertIn("'Kelembapan awal harus lebih besar dari kelembapan yang diinginkan.'", self.js)
        self.assertIn("function sg_v23_fmt_auto(", self.php)
        self.assertIn("function fmtAuto(", self.js)
        self.assertIn("'Suhu harus antara -20 dan 60 °C.'", self.php)
        self.assertIn("'Suhu harus antara -20 dan 60 °C.'", self.js)
        self.assertIn("'Kelembapan yang diinginkan harus antara 1% dan 99%.'", self.php)
        self.assertIn("'Kelembapan yang diinginkan harus antara 1% dan 99%.'", self.js)
        # Default faktor keamanan 2x (bukan 1.5) di kedua sisi.
        self.assertIn("sg_v23_number('sg23_safety_factor', 2.0)", self.php)
        self.assertIn("readNumber(input, 'sg23_safety_factor', 2)", self.js)
        self.assertIn("define('SG_V23_VERSION', '2.5.0')", self.php)

    def test_fixture_kasus_v250(self):
        with open(FIXTURE, encoding="utf-8") as fh:
            fixture = json.load(fh)
        self.assertEqual(len(fixture["cases"]), 28)
        for name in (
            "silica_temp_rh_sf", "silica_sf_15", "silica_sf_3", "silica_volume_temp30",
            "err_temp_high", "err_temp_low", "err_target_rh", "unknown_sf_falls_back",
            "silica_ambient_rh_80", "err_ambient_rh_high", "err_ambient_le_target",
            "silica_volume_9x100", "silica_cargo_5l_1media", "silica_cargo_5l_2media",
            "default_quantity_1", "silica_ambient_rh_60", "err_cargo_ge_volume",
        ):
            self.assertIn(name, fixture["expected"], name)
        for retired in ("silica_items_1media_100pcs", "silica_items_2media_100pcs",
                        "silica_cargo_total_langsung", "err_item_count_zero",
                        "err_item_count_float", "err_cargo_items_ge_volume"):
            self.assertNotIn(retired, fixture["cases"], retired)
        # Default Jumlah Media = 1: Volume Ruang Kosong 9 L per media -> total 9 L, bukan 900 L.
        dq = fixture["expected"]["default_quantity_1"]["calc"]
        self.assertEqual((dq["quantity"], dq["volume_per_package"], dq["total_volume_l"]), (1, 9, 9))
        self.assertEqual(fixture["expected"]["default_silica"]["calc"], dq)
        dq_html = fixture["expected"]["default_quantity_1"]["html"]
        self.assertIn("9 L", dq_html)
        self.assertIn("(1 media · 9.000 cm³)", dq_html)
        # Volume Barang/Komoditi (liter per media) = 5 L: 1 media 9 L -> headspace 4 L;
        # 2 media -> barang 10 L, headspace 8 L (tanpa kolom Jumlah Barang).
        c1 = fixture["expected"]["silica_cargo_5l_1media"]["calc"]
        c2 = fixture["expected"]["silica_cargo_5l_2media"]["calc"]
        self.assertEqual((c1["cargo_volume_per_package"], c1["headspace_per_package_l"]), (5, 4))
        self.assertEqual((c1["total_cargo_l"], c1["total_headspace_l"]), (5, 4))
        self.assertAlmostEqual(c1["silica_required_g"], 779.183, places=2)
        self.assertEqual((c2["cargo_volume_per_package"], c2["headspace_per_package_l"]), (5, 4))
        self.assertEqual((c2["total_cargo_l"], c2["total_headspace_l"]), (10, 8))
        self.assertAlmostEqual(c2["silica_required_g"] / c1["silica_required_g"], 2.0, places=6)
        for key in ("item_count", "total_item_count", "cargo_volume_per_item", "cargo_per_package_l"):
            self.assertNotIn(key, c1, key)
            self.assertNotIn(key, c2, key)
        c1_html = fixture["expected"]["silica_cargo_5l_1media"]["html"]
        self.assertIn("5,00 L", c1_html)
        self.assertNotIn("pcs ×", c1_html)
        self.assertIn("9 L", c1_html)
        self.assertIn("(1 media · 9.000 cm³)", c1_html)
        # Baris volume barang tidak lagi menampilkan rincian pcs.
        ex_html = fixture["example"]["html"]
        self.assertNotIn("pcs ×", ex_html)
        # Rincian hasil menampilkan "Jenis Barang/Komoditas" tanpa angka faktor.
        self.assertIn("Jenis Barang/Komoditas", ex_html)
        self.assertIn("Beras", ex_html)
        self.assertNotIn("Faktor Komoditas", ex_html)
        self.assertNotIn("2,5 (Beras)", ex_html)
        self.assertNotIn("2,5", ex_html.split("Jenis Barang/Komoditas")[1][:80])
        # Volume barang >= volume ruang kosong media ditolak.
        self.assertEqual(
            fixture["expected"]["err_cargo_ge_volume"]["calc"]["error"],
            "Volume barang/komoditi harus lebih kecil dari volume ruang kosong media (1,00 liter).",
        )
        for name in ("err_cargo_ge_volume", "silica_dim"):
            for key in ("item_count", "total_item_count", "cargo_volume_per_item", "cargo_per_package_l"):
                self.assertNotIn(key, fixture["expected"][name]["calc"], (name, key))
        dim = fixture["expected"]["silica_dim"]["calc"]
        self.assertEqual((dim["cargo_volume_per_package"], dim["total_cargo_l"]), (5, 200))
        # Volume Ruang Kosong diisi PER MEDIA lalu dikalikan Jumlah Media:
        # 9 L x 100 media = 900 L (bukan 9 L), dan baris hasil menyebut jumlah medianya.
        v = fixture["expected"]["silica_volume_9x100"]["calc"]
        self.assertEqual(v["volume_per_package"], 9)
        self.assertEqual(v["total_volume_l"], 900)
        v_html = fixture["expected"]["silica_volume_9x100"]["html"]
        self.assertIn("900 L", v_html)
        self.assertIn("(100 media · 900.000 cm³)", v_html)
        # Volume 9 L dengan 1 media = 9 L.
        one = {"sg23_product": "silica", "sg23_method": "volume", "sg23_volume": "9", "sg23_quantity": "1"}
        self.assertEqual(fixture["cases"]["silica_volume_9x100"]["sg23_volume"], "9")
        self.assertIn("sg23_quantity", one)
        # Kelembapan awal dari input dipakai di rumus; nilai awal tidak lagi tetap 60.
        self.assertEqual(fixture["expected"]["default_silica"]["calc"]["ambient_rh"], 60)
        self.assertEqual(fixture["expected"]["silica_ambient_rh_80"]["calc"]["ambient_rh"], 80)
        # Kasus pembanding sama-sama 100 media, hanya beda RH awal 60 vs 80.
        self.assertEqual(fixture["expected"]["silica_ambient_rh_60"]["calc"]["ambient_rh"], 60)
        self.assertGreater(
            fixture["expected"]["silica_ambient_rh_80"]["calc"]["silica_required_g"],
            fixture["expected"]["silica_ambient_rh_60"]["calc"]["silica_required_g"],
        )
        # Default 2x: 1,5x harus lebih kecil, nilai faktor tak dikenal jatuh ke 2x, 3x = 1,5× dari 2x.
        # (default_silica memakai Jumlah Media default 1; kasus di bawah memakai 100 media.)
        g = {k: fixture["expected"][k]["calc"]["silica_required_g"] for k in
             ("default_silica", "silica_sf_15", "silica_sf_3", "unknown_sf_falls_back")}
        self.assertAlmostEqual(g["unknown_sf_falls_back"] / g["default_silica"], 100.0, places=6)
        self.assertAlmostEqual(g["unknown_sf_falls_back"] / g["silica_sf_15"], 2.0 / 1.5, places=6)
        self.assertAlmostEqual(g["silica_sf_3"] / g["unknown_sf_falls_back"], 3.0 / 2.0, places=6)
        # Contoh awal: tanpa nol desimal berlebih, faktor 2,0x.
        html = fixture["example"]["html"]
        self.assertIn("60% → 40% (25°C)", html)
        self.assertIn("2,0x", html)
        self.assertNotIn("25,0°C", html)


if __name__ == "__main__":
    unittest.main()
