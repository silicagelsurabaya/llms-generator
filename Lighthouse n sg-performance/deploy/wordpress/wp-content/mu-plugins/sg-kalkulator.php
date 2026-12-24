<?php
/**
 * KALKULATOR DESICCANTO & MASTERDRY v2.5.0 (logika JS di GitHub/CDN)
 * Shortcode WordPress: [kalkulator_desiccanto_v23]
 *
 * Perubahan v2.5.0 (khusus tab Silica Gel / Desiccanto):
 * - Label: "Detail Kemasan" -> subjudul baru (lihat butir tata letak), "Jumlah Kemasan" ->
 *   "Jumlah Media", "Material Kemasan" -> "Material Media", judul panel
 *   "Data Komoditas & Kemasan" -> "Data Komoditas & Media Penyimpanan".
 * - Input baru: Suhu ruang penyimpanan (°C, default 25, rentang -20 s.d. 60),
 *   Kelembapan Awal (%, default 60, rentang 1 s.d. 99, harus lebih besar dari
 *   Kelembapan Diinginkan), Kelembapan Diinginkan (%, default 40, rentang 1 s.d.
 *   99), dan Faktor Keamanan (pilihan 1,5x / 2x / 2,5x / 3x, default 2x).
 *   Sebelumnya suhu 25 °C, kelembapan awal 60%, target kelembapan 40%, dan
 *   faktor keamanan 1,5x tertanam tetap di rumus.
 * - Volume barang = Volume Barang/Komoditi (liter, per media) yang diisi
 *   pengguna; headspace per media = Volume Ruang Kosong per media - volume
 *   barang per media, lalu semuanya dikali Jumlah Media. Semua input volume
 *   adalah PER MEDIA (media dianggap identik). Jumlah Media default 1
 *   (sebelumnya 100) supaya Volume Ruang Kosong per media langsung terbaca
 *   sebagai total bila hanya ada 1 media; logikanya 1 atau lebih.
 * - Tata letak: Kelembapan Awal & Kelembapan Diinginkan pindah ke kanan
 *   Volume Barang/Komoditi (satu baris), teks "Headspace = Volume Ruang
 *   Kosong - Volume Barang/Komoditi..." di bawah Volume Barang; baris
 *   lingkungan tinggal Suhu dan Faktor Keamanan. Subjudul tab Silica Gel
 *   menjadi "Detail Media & Barang/Komoditas".
 * - sg-kalkulator.js di repo GitHub harus ikut diperbarui (versi 2.5.0).
 *
 * Perubahan v2.4.0 (pindah beban hitung dari server ke browser):
 * - Mesin hitung + render hasil dipindah ke file JS di repo GitHub terpisah
 *   silicagelsurabaya/kalkulator: sg-kalkulator.js, dimuat lewat CDN jsDelivr
 *   (SG_V23_SCRIPT_URL). Semua perhitungan berjalan di browser
 *   pengunjung, jadi submit form tidak lagi me-render ulang halaman di Hostinger.
 * - HTML form, CSS, ikon/SVG, dan data komoditas/material tetap di snippet ini.
 *   Data dikirim ke JS lewat <script type="application/json" data-sg23-data>.
 * - PHP POST (sg_v23_calculate / sg_v23_result_html) dipertahankan hanya sebagai
 *   fallback bila JS gagal dimuat; rumus, validasi, dan HTML hasilnya identik
 *   dengan versi JS (diuji paritas: tests/test_kalkulator_parity.py).
 * - Tag script diberi data-no-defer="1" (filter script_loader_tag) supaya
 *   LiteSpeed Cache tidak menunda JS kalkulator sampai interaksi pertama.
 * - Perhitungan, validasi, pesan error, contoh hasil awal, dan toggle UI tidak
 *   berubah dari v2.3.3. Jika memperbarui sg-kalkulator.js di repo kalkulator,
 *   naikkan SG_V23_VERSION dan sesuaikan snippet ini bila markup berubah.
 *
 * Instalasi (pilih SALAH SATU; cara A paling anti-gagal):
 * - Cara A (disarankan) — mu-plugin: unggah file ini APA ADANYA (termasuk baris
 *   pembuka tag PHP) ke wp-content/mu-plugins/sg-kalkulator.php. Mu-plugin selalu
 *   dijalankan WordPress, tidak butuh setting WPCode. Setelah itu nonaktifkan
 *   snippet WPCode 2711 (kalau keduanya aktif tidak fatal, tapi jangan dobel).
 * - Cara B — WPCode > Add Snippet > PHP Snippet.
 * - Salin isi file ini TANPA baris pembuka tag PHP dan tanpa tag penutup.
 * - Insert Method: pilih "Auto Insert" (lokasi Frontend Only / Site Wide),
 *   JANGAN "Shortcode". Snippet ini hanya mendaftarkan shortcode lewat
 *   add_shortcode() dan tidak meng-echo apa pun; pada mode Shortcode, WPCode
 *   baru menjalankannya saat shortcode milik WPCode sendiri ([wpcode id=...])
 *   dirender, sehingga [kalkulator_desiccanto_v23] tidak pernah terdaftar.
 * - Kosongkan field Shortcode Attributes (jangan diisi nama shortcode).
 * - Aktifkan snippet (Save Changes + toggle Active). Snippet Auto Insert tidak
 *   menampilkan apa pun di halaman lain karena script baru di-enqueue di dalam
 *   callback shortcode.
 * - Cara memasang di halaman (pilih salah satu, jangan dua-duanya):
 *   a) Tanpa shortcode (disarankan): biarkan snippet Auto Insert bekerja.
 *      Filter the_content (sg_v23_auto_insert) menyisipkan kalkulator otomatis
 *      di halaman dengan slug SG_V23_AUTO_PAGE (kalkulator-silica-gel-dan-desiccant),
 *      tepat sebelum heading FAQ. Tidak perlu blok apa pun di halaman; hapus
 *      shortcode/blok lama agar tidak ada sisa kosong.
 *   b) Dengan shortcode: pasang blok Shortcode berisi [kalkulator_desiccanto_v23]
 *      (BUKAN [wpcode id="..."], karena shortcode WPCode hanya menjalankan snippet
 *      yang tidak mencetak apa pun). Bila shortcode sudah merender kalkulator,
 *      auto insert tidak menambah apa pun (deteksi penanda "sg23-calculator").
 * - File JS sg-kalkulator.js harus sudah ada di repo GitHub publik
 *   silicagelsurabaya/kalkulator (branch main). Bila nama repo lain, ubah
 *   konstanta SG_V23_SCRIPT_URL di bawah.
 * - Pratinjau lokal tanpa WordPress: lihat preview/router.php.
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!defined('SG_V23_SCRIPT_URL')) {
    // Disajikan lewat CDN jsDelivr dari repo GitHub (branch main, cache ±12 jam).
    define('SG_V23_SCRIPT_URL', 'https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js');
}
if (!defined('SG_V23_VERSION')) {
    define('SG_V23_VERSION', '2.5.0');
}

if (!function_exists('sg_v23_commodity_rules')) {
    function sg_v23_commodity_rules() {
        return [
            'beras'           => ['label' => 'Beras', 'category' => 'hasil-bumi'],
            'kayu'            => ['label' => 'Kayu / produk kayu', 'category' => 'hasil-bumi'],
            'kopi'            => ['label' => 'Kopi', 'category' => 'hasil-bumi'],
            'rempah'          => ['label' => 'Rempah-rempah', 'category' => 'hasil-bumi'],
            'kakao'           => ['label' => 'Kakao / biji cokelat', 'category' => 'hasil-bumi'],
            'tepung-tapioka'  => ['label' => 'Tepung tapioka', 'category' => 'hasil-bumi'],
            'tepung-jagung'   => ['label' => 'Tepung jagung / corn starch', 'category' => 'hasil-bumi'],
            'tepung-terigu'   => ['label' => 'Tepung terigu', 'category' => 'hasil-bumi'],
            'hasil-pertanian' => ['label' => 'Hasil pertanian lainnya', 'category' => 'hasil-bumi'],

            'wicker-plastik'  => ['label' => 'Wicker plastik / rotan sintetis', 'category' => 'non-logam'],
            'produk-plastik'  => ['label' => 'Produk plastik', 'category' => 'non-logam'],
            'kertas-karton'   => ['label' => 'Kertas / karton', 'category' => 'non-logam'],
            'tekstil'         => ['label' => 'Tekstil / kain', 'category' => 'non-logam'],
            'busa'            => ['label' => 'Busa / foam', 'category' => 'non-logam'],
            'non-logam-lain'  => ['label' => 'Non-logam lainnya', 'category' => 'non-logam'],

            'elektronik'      => ['label' => 'Komponen elektronik', 'category' => 'industri'],
            'logam'           => ['label' => 'Komponen logam', 'category' => 'industri'],
            'industri-lain'   => ['label' => 'Industri presisi lainnya', 'category' => 'industri'],
        ];
    }
}

if (!function_exists('sg_v23_materials')) {
    function sg_v23_materials() {
        return [
            'plastic-standard'  => ['label' => 'Plastik Standar', 'wvtr' => 5.0],
            'plastic-barrier'   => ['label' => 'Plastik barrier standar (PE/PP)', 'wvtr' => 0.2],
            'aluminium-barrier' => ['label' => 'Aluminium foil / high barrier', 'wvtr' => 0.005],
            'paper-cardboard'   => ['label' => 'Kertas / karton', 'wvtr' => 100.0],
        ];
    }
}

if (!function_exists('sg_v23_abs_humidity')) {
    function sg_v23_abs_humidity($temp_c, $rh) {
        $es = 6.112 * exp((17.67 * $temp_c) / ($temp_c + 243.5));
        $e  = $es * ($rh / 100);
        return ($e * 216.7) / ($temp_c + 273.15); // gram/m³
    }
}

if (!function_exists('sg_v23_number')) {
    function sg_v23_number($key, $default = 0) {
        if (!isset($_POST[$key])) {
            return (float) $default;
        }
        $raw = sanitize_text_field(wp_unslash($_POST[$key]));
        if ($raw === '' || !is_numeric($raw)) {
            return (float) $default;
        }
        $value = (float) $raw;
        return is_finite($value) ? $value : (float) $default;
    }
}

if (!function_exists('sg_v23_text')) {
    function sg_v23_text($key, $default = '') {
        return isset($_POST[$key])
            ? sanitize_text_field(wp_unslash($_POST[$key]))
            : $default;
    }
}

if (!function_exists('sg_v23_fmt')) {
    function sg_v23_fmt($value, $decimals = 0) {
        return number_format((float) $value, (int) $decimals, ',', '.');
    }
}

if (!function_exists('sg_v23_fmt_auto')) {
    /** Angka 1 desimal tanpa nol berlebih: 25 -> "25", 30.5 -> "30,5". Cermin fmtAuto() di JS. */
    function sg_v23_fmt_auto($value) {
        return preg_replace('/,0$/', '', number_format((float) $value, 1, ',', ''));
    }
}

if (!function_exists('sg_v23_num_text')) {
    function sg_v23_num_text($key, $default = '0') {
        if (!isset($_POST[$key])) {
            return (string) $default;
        }
        $raw = sanitize_text_field(wp_unslash($_POST[$key]));
        if ($raw === '' || !is_numeric($raw)) {
            return (string) $default;
        }
        $value = (float) $raw;
        return is_finite($value) ? (string) $value : (string) $default;
    }
}

if (!function_exists('sg_v23_icon')) {
    function sg_v23_icon($name, $class = '') {
        $paths = [
            'cube'    => '<path d="M12 3 4 7.5v9L12 21l8-4.5v-9L12 3Z"/><path d="M4 7.5 12 12l8-4.5M12 12v9"/>',
            'box'     => '<path d="M3 8h18v12H3z"/><path d="M3 8l2-4h14l2 4M12 8v12"/>',
            'leaf'    => '<path d="M5 19c0-8 5-13 14-14 0 9-4 14-11 14H5Z"/><path d="M5 19c2-4 5-6 9-8"/>',
            'chip'    => '<rect x="7" y="7" width="10" height="10" rx="1.5"/><path d="M4 10h3M4 14h3M17 10h3M17 14h3M10 4v3M14 4v3M10 17v3M14 17v3"/>',
            'ruler'   => '<path d="m3 17 14-14 4 4L7 21l-4-4Z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/>',
            'drop'    => '<path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11Z"/><path d="M9.5 15a2.5 2.5 0 0 0 2.5 2.5"/>',
            'target'  => '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/>',
            'calendar'=> '<rect x="4" y="6" width="16" height="14" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>',
            'layers'  => '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5M3 17l9 5 9-5"/>',
            'calc'    => '<rect x="6" y="3" width="12" height="18" rx="2"/><path d="M9 7h6M9 11h.01M12 11h.01M15 11h.01M9 14h.01M12 14h.01M15 14h.01M9 17h.01M15 17h.01"/>',
            'check'   => '<path d="m5 12 5 5 9-10"/>',
            'shield'  => '<path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
            'bolt'    => '<path d="M13 2 5 14h6l-1 8 8-12h-6l1-8Z"/>',
            'bars'    => '<path d="M5 20V10M12 20V4M19 20v-7"/>',
            'headset' => '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><path d="M4 14h3v6H5a1 1 0 0 1-1-1v-5ZM20 14h-3v6h2a1 1 0 0 0 1-1v-5Z"/>',
            'bulb'    => '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3 11c.6.5 1 1.2 1 2h4c0-.8.4-1.5 1-2a6 6 0 0 0-3-11Z"/>',
            'info'    => '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
            'globe'   => '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
            'gauge'   => '<path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 14 4-5"/>',
            'arrow'   => '<path d="m9 6 6 6-6 6"/>',
        ];
        if (!isset($paths[$name])) {
            return '';
        }
        $cls = trim('sg23-ico ' . $class);
        return '<svg class="' . esc_attr($cls) . '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' . $paths[$name] . '</svg>';
    }
}

if (!function_exists('sg_v23_svg_sachet')) {
    function sg_v23_svg_sachet($compact = false) {
        $cls = $compact ? 'sg23-sachet-svg is-compact' : 'sg23-sachet-svg';
        return '<svg class="' . esc_attr($cls) . '" viewBox="0 0 88 106" fill="none" aria-hidden="true">'
            . '<rect x="14" y="8" width="60" height="90" rx="8" fill="#FFFFFF" stroke="#8EB8E5" stroke-width="2.2"/>'
            . '<path d="M14 20H74M14 86H74" stroke="#B7D4F2" stroke-width="1.6" stroke-dasharray="3 2"/>'
            . '<rect x="20" y="25" width="48" height="24" rx="4" fill="#EAF4FF"/>'
            . '<text x="44" y="35" text-anchor="middle" fill="#0B5EC2" font-size="8.5" font-weight="800" font-family="sans-serif">SILICA</text>'
            . '<text x="44" y="45" text-anchor="middle" fill="#0B5EC2" font-size="8.5" font-weight="800" font-family="sans-serif">GEL</text>'
            . '<circle cx="28" cy="61" r="3.4" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="38" cy="59" r="3.8" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="49" cy="61" r="3.4" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="59" cy="59" r="3.5" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="25" cy="71" r="3.6" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="35" cy="70" r="3.3" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="45" cy="72" r="3.7" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="55" cy="70" r="3.4" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '<circle cx="64" cy="72" r="3.2" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
            . '</svg>';
    }
}

if (!function_exists('sg_v23_svg_ship')) {
    function sg_v23_svg_ship() {
        return '<svg class="sg23-ship-svg" viewBox="0 0 120 76" fill="none" aria-hidden="true">'
            . '<rect x="0" y="0" width="120" height="76" rx="10" fill="#DCECFB"/>'
            . '<path d="M0 49C22 45 42 53 60 49C78 45 98 53 120 49V76H0V49Z" fill="#7AB3E6"/>'
            . '<path d="M0 55C25 51 45 59 65 55C85 51 103 58 120 55V76H0V55Z" fill="#3B87CE"/>'
            . '<rect x="26" y="25" width="14" height="14" rx="2" fill="#3A89D4"/>'
            . '<rect x="42" y="25" width="14" height="14" rx="2" fill="#E56B52"/>'
            . '<rect x="58" y="25" width="14" height="14" rx="2" fill="#2CA37B"/>'
            . '<rect x="34" y="13" width="14" height="11" rx="2" fill="#F2B830"/>'
            . '<rect x="50" y="13" width="14" height="11" rx="2" fill="#4D9BE6"/>'
            . '<rect x="76" y="16" width="16" height="23" rx="2" fill="#FFFFFF" stroke="#9CBCE0" stroke-width="1.5"/>'
            . '<rect x="80" y="10" width="6" height="6" rx="1" fill="#D9534F"/>'
            . '<path d="M14 39H104L94 52H22L14 39Z" fill="#173A63"/>'
            . '</svg>';
    }
}

if (!function_exists('sg_v23_calculate')) {
    function sg_v23_calculate() {
        $product = sg_v23_text('sg23_product', 'silica');
        if (!in_array($product, ['silica', 'desiccant'], true)) {
            $product = 'silica';
        }

        $commodities = sg_v23_commodity_rules();
        $commodity_key = sg_v23_text('sg23_commodity', 'beras');
        if (!isset($commodities[$commodity_key])) {
            $commodity_key = 'beras';
        }
        $commodity = $commodities[$commodity_key];

        $category_factors = [
            'hasil-bumi' => 2.5,
            'non-logam'  => 1.5,
            'industri'   => 1.0,
        ];
        $commodity_factor = isset($category_factors[$commodity['category']])
            ? $category_factors[$commodity['category']]
            : 1.0;

        if ($product === 'silica') {
            $method = sg_v23_text('sg23_method', 'dimension');
            if (!in_array($method, ['dimension', 'volume'], true)) {
                $method = 'dimension';
            }

            $quantity = sg_v23_number('sg23_quantity', 1);
            $duration = sg_v23_number('sg23_duration', 30);
            if ($quantity < 1 || $quantity > 100000 || floor($quantity) != $quantity) {
                return ['error' => 'Jumlah media harus berupa bilangan bulat antara 1–100.000 unit.'];
            }
            if ($duration < 1 || $duration > 3650 || floor($duration) != $duration) {
                return ['error' => 'Durasi penyimpanan harus berupa bilangan bulat antara 1–3.650 hari.'];
            }

            $length = $width = $height = null;
            if ($method === 'dimension') {
                $length = sg_v23_number('sg23_length', 30);
                $width  = sg_v23_number('sg23_width', 20);
                $height = sg_v23_number('sg23_height', 15);
                if ($length <= 0 || $width <= 0 || $height <= 0 || $length > 2000 || $width > 2000 || $height > 2000) {
                    return ['error' => 'Panjang, lebar, dan tinggi harus lebih dari 0 cm dan maksimal 2.000 cm.'];
                }
                $volume_per_package = ($length * $width * $height) / 1000; // liter
                $surface_per_package = 2 * ($length * $width + $length * $height + $width * $height) / 10000; // m²
            } else {
                $volume_per_package = sg_v23_number('sg23_volume', 9); // liter
                if ($volume_per_package <= 0 || $volume_per_package > 1000000) {
                    return ['error' => 'Volume ruang kosong media harus lebih dari 0 liter dan maksimal 1.000.000 liter.'];
                }
                $volume_m3 = $volume_per_package / 1000;
                $surface_per_package = 6 * pow($volume_m3, 2 / 3);
            }

            // Volume Barang/Komoditi per media (liter). Pengguna mengisi total volume
            // barang per media; tidak ada kolom jumlah barang.
            $cargo_volume_per_package = sg_v23_number('sg23_cargo_volume', 0);
            if ($cargo_volume_per_package < 0) {
                return ['error' => 'Volume barang/komoditi tidak boleh bernilai negatif.'];
            }
            if ($cargo_volume_per_package >= $volume_per_package) {
                return ['error' => 'Volume barang/komoditi harus lebih kecil dari volume ruang kosong media (' . sg_v23_fmt($volume_per_package, 2) . ' liter).'];
            }

            // Headspace per media = Volume Ruang Kosong per media - volume barang per media
            $headspace_per_package_l = $volume_per_package - $cargo_volume_per_package;

            $materials = sg_v23_materials();
            $material_key = sg_v23_text('sg23_material', 'plastic-standard');
            if (!isset($materials[$material_key])) {
                $material_key = 'plastic-standard';
            }
            $material = $materials[$material_key];

            $total_volume_l    = $volume_per_package * $quantity;
            $total_cargo_l     = $cargo_volume_per_package * $quantity;
            $total_headspace_l = $headspace_per_package_l * $quantity;
            $total_surface_m2  = $surface_per_package * $quantity;

            // Suhu ruang, kelembapan awal, & kelembapan diinginkan diisi pengguna
            // (default 25 °C, 60% RH awal, 40% RH target).
            $temp = sg_v23_number('sg23_temp', 25);
            if ($temp < -20 || $temp > 60) {
                return ['error' => 'Suhu harus antara -20 dan 60 °C.'];
            }
            $ambient_rh = sg_v23_number('sg23_ambient_rh', 60);
            if ($ambient_rh < 1 || $ambient_rh > 99) {
                return ['error' => 'Kelembapan awal harus antara 1% dan 99%.'];
            }
            $target_rh = sg_v23_number('sg23_target_rh', 40);
            if ($target_rh < 1 || $target_rh > 99) {
                return ['error' => 'Kelembapan yang diinginkan harus antara 1% dan 99%.'];
            }
            if ($ambient_rh <= $target_rh) {
                return ['error' => 'Kelembapan awal harus lebih besar dari kelembapan yang diinginkan.'];
            }
            // Faktor keamanan: hanya 1,5x / 2x / 2,5x / 3x; nilai lain kembali ke default 2x.
            $safety_factor = sg_v23_number('sg23_safety_factor', 2.0);
            if (!in_array($safety_factor, [1.5, 2.0, 2.5, 3.0], true)) {
                $safety_factor = 2.0;
            }
            $ah_ambient = sg_v23_abs_humidity($temp, $ambient_rh);
            $ah_target  = sg_v23_abs_humidity($temp, $target_rh);

            // Beban kelembapan awal dihitung dari TOTAL VOLUME HEADSPACE (liter / 1.000 = m³)
            $initial_moisture_g = max(0, ($ah_ambient - $ah_target) * ($total_headspace_l / 1000));
            $ingress_moisture_g = $material['wvtr'] * $total_surface_m2 * $duration;
            $total_moisture_g   = ($initial_moisture_g + $ingress_moisture_g) * $commodity_factor;

            $adsorption_capacity = 0.25;
            $silica_required_g = ($total_moisture_g / $adsorption_capacity) * $safety_factor;
            $sachet_size_g = ($silica_required_g < 50) ? 10 : 50;
            $sachet_count = (int) ceil($silica_required_g / $sachet_size_g);

            return [
                'type' => 'silica',
                'commodity_label' => $commodity['label'],
                'category' => $commodity['category'],
                'commodity_factor' => $commodity_factor,
                'method' => $method,
                'length' => $length,
                'width' => $width,
                'height' => $height,
                'volume_per_package' => $volume_per_package,
                'cargo_volume_per_package' => $cargo_volume_per_package,
                'headspace_per_package_l' => $headspace_per_package_l,
                'total_volume_l' => $total_volume_l,
                'total_cargo_l' => $total_cargo_l,
                'total_headspace_l' => $total_headspace_l,
                'surface_per_package' => $surface_per_package,
                'total_surface_m2' => $total_surface_m2,
                'quantity' => $quantity,
                'duration' => $duration,
                'material_label' => $material['label'],
                'wvtr' => $material['wvtr'],
                'temp' => $temp,
                'ambient_rh' => $ambient_rh,
                'target_rh' => $target_rh,
                'ah_ambient' => $ah_ambient,
                'ah_target' => $ah_target,
                'initial_moisture_g' => $initial_moisture_g,
                'ingress_moisture_g' => $ingress_moisture_g,
                'total_moisture_g' => $total_moisture_g,
                'adsorption_capacity' => $adsorption_capacity,
                'safety_factor' => $safety_factor,
                'silica_required_g' => $silica_required_g,
                'sachet_size_g' => $sachet_size_g,
                'sachet_count' => $sachet_count,
            ];
        }

        // MASTERDRY / Container Desiccant
        $allowed_capacities = [33, 67, 76];
        $container_capacity = sg_v23_number('sg23_container_capacity', 33);
        if (!in_array((int) $container_capacity, $allowed_capacities, true)) {
            $container_capacity = 33;
        }
        $cargo_cbm = sg_v23_number('sg23_cargo_cbm', 20);
        $container_count = sg_v23_number('sg23_container_count', 1);
        $duration = sg_v23_number('sg23_container_duration', 30);

        if ($cargo_cbm < 0 || $cargo_cbm >= $container_capacity) {
            return ['error' => 'Volume barang/komoditi harus ≥ 0 dan lebih kecil dari kapasitas ruang kontainer (' . sg_v23_fmt($container_capacity, 0) . ' CBM).'];
        }
        if ($container_count < 1 || $container_count > 1000 || floor($container_count) != $container_count) {
            return ['error' => 'Jumlah kontainer harus berupa bilangan bulat antara 1–1.000 unit.'];
        }
        if ($duration < 1 || $duration > 3650 || floor($duration) != $duration) {
            return ['error' => 'Durasi perjalanan harus berupa bilangan bulat antara 1–3.650 hari.'];
        }

        // Volume Headspace = Kapasitas Kontainer - Volume Barang/Komoditi
        $headspace_per_container = $container_capacity - $cargo_cbm;
        $total_headspace_cbm = $headspace_per_container * $container_count;

        $temp = 32;
        $ambient_rh = 85;
        $target_rh = 40;
        $safety_factor = 2.0;
        $base_rate_g_cbm_30d = 500;
        $ah_ambient = sg_v23_abs_humidity($temp, $ambient_rh);
        $ah_target  = sg_v23_abs_humidity($temp, $target_rh);

        $initial_moisture_g = max(0, ($ah_ambient - $ah_target) * $total_headspace_cbm * $commodity_factor);
        $duration_factor = $duration / 30;
        $ingress_moisture_g = $base_rate_g_cbm_30d * $total_headspace_cbm * $duration_factor;
        $total_moisture_g = $initial_moisture_g + $ingress_moisture_g;
        $desiccant_required_g = $total_moisture_g * $safety_factor;
        $unit_weight_g = 2000;
        $unit_count = (int) ceil($desiccant_required_g / $unit_weight_g);

        return [
            'type' => 'desiccant',
            'commodity_label' => $commodity['label'],
            'category' => $commodity['category'],
            'commodity_factor' => $commodity_factor,
            'container_capacity' => $container_capacity,
            'cargo_cbm' => $cargo_cbm,
            'container_count' => $container_count,
            'headspace_per_container' => $headspace_per_container,
            'total_headspace_cbm' => $total_headspace_cbm,
            'duration' => $duration,
            'temp' => $temp,
            'ambient_rh' => $ambient_rh,
            'target_rh' => $target_rh,
            'ah_ambient' => $ah_ambient,
            'ah_target' => $ah_target,
            'base_rate' => $base_rate_g_cbm_30d,
            'initial_moisture_g' => $initial_moisture_g,
            'ingress_moisture_g' => $ingress_moisture_g,
            'total_moisture_g' => $total_moisture_g,
            'safety_factor' => $safety_factor,
            'desiccant_required_g' => $desiccant_required_g,
            'unit_weight_g' => $unit_weight_g,
            'unit_count' => $unit_count,
        ];
    }
}

if (!function_exists('sg_v23_result_html')) {
    function sg_v23_result_html($data, $is_example = false) {
        if (!empty($data['error'])) {
            return '<div class="sg23-error" role="alert"><strong>Periksa kembali data input.</strong><span>' . esc_html($data['error']) . '</span></div>';
        }

        if ($data['type'] === 'silica') {
            $main_value = sg_v23_fmt($data['silica_required_g'], 0);
            $unit = 'gram';
            $subline = '(≈ ' . sg_v23_fmt($data['sachet_count'], 0) . ' kantong @ ' . sg_v23_fmt($data['sachet_size_g'], 0) . ' gram)';
            $details = [
                ['cube', 'Volume Ruang Kosong', sg_v23_fmt($data['total_volume_l'], 0) . ' L <span class="sg23-dim">(' . sg_v23_fmt($data['quantity'], 0) . ' media · ' . sg_v23_fmt($data['total_volume_l'] * 1000, 0) . ' cm³)</span>'],
                ['ruler', 'Volume Barang/Komoditi', sg_v23_fmt($data['total_cargo_l'], 2) . ' L'],
                ['drop', 'Volume Headspace', sg_v23_fmt($data['total_headspace_l'], 2) . ' L <span class="sg23-dim">(' . sg_v23_fmt($data['total_headspace_l'] / 1000, 3) . ' m³)</span>'],
                ['layers', 'Total Luas Permukaan', sg_v23_fmt($data['total_surface_m2'] * 10000, 0) . ' cm²'],
                ['gauge', 'Kelembapan Awal / Target', sg_v23_fmt_auto($data['ambient_rh']) . '% → ' . sg_v23_fmt_auto($data['target_rh']) . '% (' . sg_v23_fmt_auto($data['temp']) . '°C)'],
                ['info', 'Jenis Barang/Komoditas', esc_html($data['commodity_label'])],
                ['shield', 'Faktor Keamanan', sg_v23_fmt($data['safety_factor'], 1) . 'x'],
            ];
            $title = 'Kebutuhan Silica Gel';
            $note_text = 'Untuk hasil optimal, gunakan silica gel dengan kapasitas adsorpsi <strong>minimal ' . sg_v23_fmt($data['adsorption_capacity'] * 100, 0) . '%</strong> dari beratnya. Perhitungan kelembapan awal berbasis <strong>volume headspace</strong>.';
            $hero_visual = sg_v23_svg_sachet(false);
            $class = 'sg23-result--silica';
        } else {
            $main_value = sg_v23_fmt($data['desiccant_required_g'] / 1000, 2);
            $unit = 'Kg';
            $subline = '(≈ ' . sg_v23_fmt($data['unit_count'], 0) . ' unit MasterDry @ 2 Kg)';
            $details = [
                ['cube', 'Volume Ruang Kosong', sg_v23_fmt($data['container_capacity'] * $data['container_count'], 0) . ' CBM <span class="sg23-dim">(' . sg_v23_fmt($data['container_capacity'], 0) . ' CBM × ' . sg_v23_fmt($data['container_count'], 0) . ')</span>'],
                ['ruler', 'Volume Barang/Komoditi', sg_v23_fmt($data['cargo_cbm'] * $data['container_count'], 2) . ' CBM'],
                ['drop', 'Volume Headspace', sg_v23_fmt($data['total_headspace_cbm'], 2) . ' CBM'],
                ['gauge', 'Kelembapan Awal / Target', $data['ambient_rh'] . '% → ' . $data['target_rh'] . '% (' . $data['temp'] . '°C)'],
                ['info', 'Jenis Barang/Komoditas', esc_html($data['commodity_label'])],
                ['shield', 'Faktor Keamanan', sg_v23_fmt($data['safety_factor'], 1) . 'x'],
            ];
            $title = 'Kebutuhan Container Desiccant';
            $note_text = 'Estimasi awal pemasangan: <strong>' . sg_v23_fmt($data['unit_count'], 0) . ' unit MasterDry @ 2 Kg</strong>. Perhitungan berbasis <strong>volume headspace</strong> (kapasitas dikurangi volume muatan).';
            $hero_visual = sg_v23_svg_ship();
            $class = 'sg23-result--masterdry';
        }

        $html  = '<section class="sg23-result-card ' . esc_attr($class) . '" id="sg23-result" aria-live="polite">';
        $html .= '<div class="sg23-result-heading"><span class="sg23-check" aria-hidden="true">' . sg_v23_icon('check') . '</span><h3>' . ($is_example ? 'Contoh Hasil Perhitungan' : 'Hasil Perhitungan') . '</h3></div>';
        if ($is_example) {
            $html .= '<p class="sg23-example-tag">Data default ditampilkan sebagai contoh. Ubah input lalu tekan <b>Hitung Kebutuhan</b>.</p>';
        }
        $html .= '<div class="sg23-result-hero">';
        $html .= '<div class="sg23-result-product-icon" aria-hidden="true">' . $hero_visual . '</div>';
        $html .= '<div class="sg23-result-number"><span>' . esc_html($title) . '</span><strong>' . esc_html($main_value) . ' <small>' . esc_html($unit) . '</small></strong><b>' . esc_html($subline) . '</b></div>';
        $html .= '</div>';
        $html .= '<div class="sg23-detail-card"><h4>' . sg_v23_icon('info', 'sg23-info-badge') . ' Rincian Perhitungan</h4><dl>';
        foreach ($details as $row) {
            $html .= '<div><dt>' . sg_v23_icon($row[0], 'sg23-row-ico') . '<span>' . esc_html($row[1]) . '</span></dt><dd>' . $row[2] . '</dd></div>';
        }
        $html .= '</dl></div>';
        $html .= '<div class="sg23-note">' . sg_v23_icon('bulb', 'sg23-bulb') . '<div><strong>Catatan Penting</strong><p>' . $note_text . '</p></div></div>';
        $html .= '</section>';
        return $html;
    }
}

if (!function_exists('sg_v23_render_calculator')) {
    function sg_v23_render_calculator() {
        $submitted = isset($_POST['sg23_submit']);
        $result = null;
        $is_example = false;
        if ($submitted) {
            $nonce = isset($_POST['sg23_nonce']) ? sanitize_text_field(wp_unslash($_POST['sg23_nonce'])) : '';
            if (!$nonce || !wp_verify_nonce($nonce, 'sg23_calculate')) {
                $result = ['error' => 'Sesi formulir tidak valid atau telah kedaluwarsa. Muat ulang halaman dan coba kembali.'];
            } else {
                $result = sg_v23_calculate();
            }
        } else {
            // Contoh perhitungan dari nilai default agar panel hasil tidak kosong.
            $original_post = $_POST;
            $_POST = [
                'sg23_product' => sg_v23_text('sg23_product', 'silica'),
                'sg23_commodity' => sg_v23_text('sg23_commodity', 'beras'),
                'sg23_method' => sg_v23_text('sg23_method', 'dimension'),
            ];
            $result = sg_v23_calculate();
            $is_example = empty($result['error']);
            $_POST = $original_post;
        }

        $product = sg_v23_text('sg23_product', 'silica');
        if (!in_array($product, ['silica', 'desiccant'], true)) {
            $product = 'silica';
        }
        $commodity = sg_v23_text('sg23_commodity', 'beras');
        $commodities = sg_v23_commodity_rules();
        if (!isset($commodities[$commodity])) {
            $commodity = 'beras';
        }
        $active_category = $commodities[$commodity]['category'];
        $method = sg_v23_text('sg23_method', 'dimension');
        if (!in_array($method, ['dimension', 'volume'], true)) {
            $method = 'dimension';
        }
        $materials = sg_v23_materials();
        $selected_material = sg_v23_text('sg23_material', 'plastic-standard');
        if (!isset($materials[$selected_material])) {
            $selected_material = 'plastic-standard';
        }
        $capacity = sg_v23_text('sg23_container_capacity', '33');
        if (!in_array($capacity, ['33', '67', '76'], true)) {
            $capacity = '33';
        }

        $categories = [
            'hasil-bumi' => ['icon' => 'leaf', 'label' => 'Hasil Bumi', 'sub' => '(pertanian)'],
            'non-logam'  => ['icon' => 'cube', 'label' => 'Non-Logam', 'sub' => '(plastik, kertas)'],
            'industri'   => ['icon' => 'chip', 'label' => 'Industri', 'sub' => '(elektronik, dll)'],
        ];

        ob_start();
        ?>
        <div class="sg23-calculator <?php echo $submitted ? 'has-result' : 'is-example'; ?>" data-sg23-root>
            <header class="sg23-header">
                <div class="sg23-brand">
                    <div class="sg23-logo" aria-hidden="true">
                        <svg viewBox="0 0 64 64" role="img" focusable="false">
                            <path d="M32 4C25 16 10 30 10 43a22 22 0 0 0 44 0C54 30 39 16 32 4Z" fill="#0B75DF"/>
                            <path d="M20 42c2-6 7-10 12-13-1 8-3 14-10 17" fill="#FFFFFF" opacity=".82"/>
                            <circle cx="41" cy="47" r="5" fill="#FFFFFF" opacity=".88"/>
                            <circle cx="50" cy="22" r="7" fill="#3AA7F2"/>
                        </svg>
                    </div>
                    <div>
                        <strong>SILICAGEL.ID</strong>
                        <small>Desiccant Solution for Better Protection</small>
                    </div>
                </div>
                <div class="sg23-header-divider" aria-hidden="true"></div>
                <div class="sg23-heading">
                    <h2>Kalkulator Desiccanto &amp; MasterDry</h2>
                    <p>Hitung kebutuhan silica gel atau container desiccant secara akurat dan efisien</p>
                </div>
                <div class="sg23-trust">
                    <span aria-hidden="true"><?php echo sg_v23_icon('check'); ?></span>
                    <b>Akurat · Terpercaya · Profesional</b>
                </div>
            </header>

            <form method="post" class="sg23-form" action="" data-sg23-form>
                <?php wp_nonce_field('sg23_calculate', 'sg23_nonce'); ?>
                <input type="hidden" name="sg23_submit" value="1">
                <input type="hidden" name="sg23_product" value="<?php echo esc_attr($product); ?>" data-sg23-product-input>

                <div class="sg23-product-switch" role="group" aria-label="Pilih jenis kalkulator">
                    <button type="button" class="sg23-product-option <?php echo $product === 'silica' ? 'is-active' : ''; ?>" data-sg23-product="silica" aria-pressed="<?php echo $product === 'silica' ? 'true' : 'false'; ?>">
                        <span class="sg23-product-visual" aria-hidden="true"><?php echo sg_v23_svg_sachet(true); ?></span>
                        <span class="sg23-product-copy">
                            <strong>DESICCANTO – Silica Gel</strong>
                            <small>Untuk kemasan, produk, dan penyimpanan jangka pendek–menengah</small>
                        </span>
                        <span class="sg23-selected-mark" aria-hidden="true"><?php echo sg_v23_icon('check'); ?></span>
                    </button>
                    <button type="button" class="sg23-product-option <?php echo $product === 'desiccant' ? 'is-active' : ''; ?>" data-sg23-product="desiccant" aria-pressed="<?php echo $product === 'desiccant' ? 'true' : 'false'; ?>">
                        <span class="sg23-product-visual" aria-hidden="true"><?php echo sg_v23_svg_ship(); ?></span>
                        <span class="sg23-product-copy">
                            <strong>MASTERDRY – Container Desiccant</strong>
                            <small>Untuk pengiriman laut, kontainer, dan penyimpanan skala besar</small>
                        </span>
                        <span class="sg23-selected-mark" aria-hidden="true"><?php echo sg_v23_icon('check'); ?></span>
                    </button>
                </div>

                <div class="sg23-workspace">
                    <section class="sg23-input-panel">
                        <div class="sg23-panel-title">
                            <span class="sg23-cube-icon" aria-hidden="true"><?php echo sg_v23_icon('cube'); ?></span>
                            <h3>Data Komoditas &amp; Media Penyimpanan</h3>
                        </div>

                        <div class="sg23-field-block">
                            <label class="sg23-field-label">Jenis Komoditas</label>
                            <div class="sg23-category-grid" role="group" aria-label="Kategori komoditas">
                                <?php foreach ($categories as $cat_key => $cat) : ?>
                                    <button type="button" data-sg23-category="<?php echo esc_attr($cat_key); ?>" class="sg23-category <?php echo $active_category === $cat_key ? 'is-active' : ''; ?>" aria-pressed="<?php echo $active_category === $cat_key ? 'true' : 'false'; ?>">
                                        <span class="sg23-cat-ico" aria-hidden="true"><?php echo sg_v23_icon($cat['icon']); ?></span>
                                        <span>
                                            <b><?php echo esc_html($cat['label']); ?></b>
                                            <small><?php echo esc_html($cat['sub']); ?></small>
                                        </span>
                                    </button>
                                <?php endforeach; ?>
                            </div>
                        </div>

                        <div class="sg23-field-block">
                            <label class="sg23-field-label" for="sg23_commodity">Produk Spesifik</label>
                            <div class="sg23-select-wrap">
                                <span class="sg23-select-leading" aria-hidden="true"><?php echo sg_v23_icon('leaf'); ?></span>
                                <select name="sg23_commodity" id="sg23_commodity" class="sg23-control sg23-control--leading" data-sg23-commodity>
                                    <?php foreach ($categories as $cat_key => $cat) : ?>
                                        <optgroup label="<?php echo esc_attr($cat['label']); ?>" data-sg23-group="<?php echo esc_attr($cat_key); ?>">
                                            <?php foreach ($commodities as $key => $item) : if ($item['category'] !== $cat_key) continue; ?>
                                                <option value="<?php echo esc_attr($key); ?>" <?php selected($commodity, $key); ?>><?php echo esc_html($item['label']); ?></option>
                                            <?php endforeach; ?>
                                        </optgroup>
                                    <?php endforeach; ?>
                                </select>
                            </div>
                        </div>

                        <div class="sg23-panel-subtitle">
                            <span class="sg23-cube-icon sg23-cube-icon--sm" aria-hidden="true"><?php echo sg_v23_icon('box'); ?></span>
                            <h4 data-sg23-detail-title><?php echo $product === 'silica' ? 'Detail Media &amp; Barang/Komoditas' : 'Detail Kontainer'; ?></h4>
                        </div>

                        <div class="sg23-product-fields" data-sg23-silica-fields <?php echo $product === 'desiccant' ? 'hidden' : ''; ?>>
                            <div class="sg23-dim-row">
                                <div class="sg23-method-col">
                                    <label class="sg23-field-label">Metode Input</label>
                                    <div class="sg23-method-switch" role="radiogroup" aria-label="Metode input dimensi atau volume">
                                        <label class="sg23-method-opt">
                                            <input type="radio" name="sg23_method" value="dimension" <?php checked($method, 'dimension'); ?>>
                                            <span><?php echo sg_v23_icon('cube'); ?> Dimensi</span>
                                        </label>
                                        <label class="sg23-method-opt">
                                            <input type="radio" name="sg23_method" value="volume" <?php checked($method, 'volume'); ?>>
                                            <span><?php echo sg_v23_icon('drop'); ?> Volume</span>
                                        </label>
                                    </div>
                                </div>

                                <div class="sg23-dims-col" data-sg23-dimensions <?php echo $method === 'volume' ? 'hidden' : ''; ?>>
                                    <div class="sg23-dims-three">
                                    <div>
                                        <label for="sg23_length">Panjang (cm)</label>
                                        <input class="sg23-control sg23-num" id="sg23_length" name="sg23_length" type="number" min="0.1" max="2000" step="0.1" value="<?php echo esc_attr(sg_v23_num_text('sg23_length', '30')); ?>" inputmode="decimal">
                                    </div>
                                    <div>
                                        <label for="sg23_width">Lebar (cm)</label>
                                        <input class="sg23-control sg23-num" id="sg23_width" name="sg23_width" type="number" min="0.1" max="2000" step="0.1" value="<?php echo esc_attr(sg_v23_num_text('sg23_width', '20')); ?>" inputmode="decimal">
                                    </div>
                                    <div>
                                        <label for="sg23_height">Tinggi (cm)</label>
                                        <input class="sg23-control sg23-num" id="sg23_height" name="sg23_height" type="number" min="0.1" max="2000" step="0.1" value="<?php echo esc_attr(sg_v23_num_text('sg23_height', '15')); ?>" inputmode="decimal">
                                    </div>
                                    </div>
                                </div>

                                <div class="sg23-vol-col" data-sg23-volume <?php echo $method === 'dimension' ? 'hidden' : ''; ?>>
                                    <label for="sg23_volume">Volume Ruang Kosong</label>
                                    <div class="sg23-input-suffix">
                                        <input class="sg23-control sg23-num" id="sg23_volume" name="sg23_volume" type="number" min="0.1" max="1000000" step="0.1" value="<?php echo esc_attr(sg_v23_num_text('sg23_volume', '9')); ?>" inputmode="decimal">
                                        <span class="sg23-suffix-unit">liter</span>
                                    </div>
                                </div>
                            </div>

                            <div class="sg23-bottom-row">
                                <div class="sg23-field-block">
                                    <label for="sg23_quantity">Jumlah Media</label>
                                    <div class="sg23-input-prefix">
                                        <span aria-hidden="true"><?php echo sg_v23_icon('box'); ?></span>
                                        <input class="sg23-control sg23-num" id="sg23_quantity" name="sg23_quantity" type="number" min="1" max="100000" step="1" value="<?php echo esc_attr(sg_v23_num_text('sg23_quantity', '1')); ?>" inputmode="numeric">
                                    </div>
                                </div>

                                <div class="sg23-field-block">
                                    <label for="sg23_duration">Durasi Penyimpanan</label>
                                    <div class="sg23-input-suffix sg23-input-suffix--prefix">
                                        <span class="sg23-suffix-prefix" aria-hidden="true"><?php echo sg_v23_icon('calendar'); ?></span>
                                        <input class="sg23-control sg23-num" id="sg23_duration" name="sg23_duration" type="number" min="1" max="3650" step="1" value="<?php echo esc_attr(sg_v23_num_text('sg23_duration', '30')); ?>" inputmode="numeric">
                                        <span class="sg23-suffix-unit">hari</span>
                                    </div>
                                </div>

                                <div class="sg23-field-block">
                                    <label for="sg23_material">Material Media</label>
                                    <div class="sg23-select-wrap">
                                        <span class="sg23-select-leading" aria-hidden="true"><?php echo sg_v23_icon('layers'); ?></span>
                                        <select class="sg23-control sg23-select--leading" id="sg23_material" name="sg23_material">
                                            <?php foreach ($materials as $m_key => $m) : ?>
                                                <option value="<?php echo esc_attr($m_key); ?>" <?php selected($selected_material, $m_key); ?>><?php echo esc_html($m['label']); ?></option>
                                            <?php endforeach; ?>
                                        </select>
                                    </div>
                                </div>
                            </div>

                            <div class="sg23-cargo-block">
                                <div class="sg23-cargo-fields">
                                    <div class="sg23-field-block">
                                        <label for="sg23_cargo_volume">Volume Barang/Komoditi</label>
                                        <div class="sg23-input-suffix sg23-input-suffix--prefix">
                                            <span class="sg23-suffix-prefix" aria-hidden="true"><?php echo sg_v23_icon('ruler'); ?></span>
                                            <input class="sg23-control sg23-num" id="sg23_cargo_volume" name="sg23_cargo_volume" type="number" min="0" step="0.01" value="<?php echo esc_attr(sg_v23_num_text('sg23_cargo_volume', '0')); ?>" inputmode="decimal">
                                            <span class="sg23-suffix-unit">liter</span>
                                        </div>
                                    </div>

                                    <div class="sg23-field-block">
                                        <label for="sg23_ambient_rh">Kelembapan Awal</label>
                                        <div class="sg23-input-suffix sg23-input-suffix--prefix">
                                            <span class="sg23-suffix-prefix" aria-hidden="true"><?php echo sg_v23_icon('drop'); ?></span>
                                            <input class="sg23-control sg23-num" id="sg23_ambient_rh" name="sg23_ambient_rh" type="number" min="1" max="99" step="1" value="<?php echo esc_attr(sg_v23_num_text('sg23_ambient_rh', '60')); ?>" inputmode="numeric">
                                            <span class="sg23-suffix-unit">%</span>
                                        </div>
                                    </div>

                                    <div class="sg23-field-block">
                                        <label for="sg23_target_rh">Kelembapan Diinginkan</label>
                                        <div class="sg23-input-suffix sg23-input-suffix--prefix">
                                            <span class="sg23-suffix-prefix" aria-hidden="true"><?php echo sg_v23_icon('target'); ?></span>
                                            <input class="sg23-control sg23-num" id="sg23_target_rh" name="sg23_target_rh" type="number" min="1" max="99" step="1" value="<?php echo esc_attr(sg_v23_num_text('sg23_target_rh', '40')); ?>" inputmode="numeric">
                                            <span class="sg23-suffix-unit">%</span>
                                        </div>
                                    </div>
                                </div>
                                <small class="sg23-help">Headspace = Volume Ruang Kosong − Volume Barang/Komoditi. Isi <strong>0</strong> jika menghitung kapasitas ruang kosong penuh.</small>
                            </div>

                            <div class="sg23-env-row">
                                <div class="sg23-field-block">
                                    <label for="sg23_temp">Suhu</label>
                                    <div class="sg23-input-suffix sg23-input-suffix--prefix">
                                        <span class="sg23-suffix-prefix" aria-hidden="true"><?php echo sg_v23_icon('gauge'); ?></span>
                                        <input class="sg23-control sg23-num" id="sg23_temp" name="sg23_temp" type="number" min="-20" max="60" step="0.1" value="<?php echo esc_attr(sg_v23_num_text('sg23_temp', '25')); ?>" inputmode="decimal">
                                        <span class="sg23-suffix-unit">°C</span>
                                    </div>
                                </div>

                                <div class="sg23-field-block">
                                    <label for="sg23_safety_factor">Faktor Keamanan</label>
                                    <div class="sg23-select-wrap">
                                        <span class="sg23-select-leading" aria-hidden="true"><?php echo sg_v23_icon('shield'); ?></span>
                                        <select class="sg23-control sg23-select--leading" id="sg23_safety_factor" name="sg23_safety_factor">
                                            <?php foreach (['1.5' => '1,5x', '2' => '2x', '2.5' => '2,5x', '3' => '3x'] as $sf_value => $sf_label) : ?>
                                                <option value="<?php echo esc_attr($sf_value); ?>" <?php selected(sg_v23_num_text('sg23_safety_factor', '2'), (string) $sf_value); ?>><?php echo esc_html($sf_label); ?></option>
                                            <?php endforeach; ?>
                                        </select>
                                    </div>
                                </div>
                            </div>
                            <small class="sg23-help">Suhu mengikuti suhu ruang penyimpanan di lokasi Anda (default 25 °C). <strong>Kelembapan Awal</strong> adalah perkiraan RH udara ruangan sebelum penyimpanan (default 60%); <strong>Kelembapan Diinginkan</strong> adalah target akhir di dalam media dan harus lebih kecil dari Kelembapan Awal (keduanya diisi di baris Volume Barang/Komoditi). <strong>Faktor Keamanan</strong> 2x disarankan untuk penyimpanan umum.</small>
                        </div>

                        <div class="sg23-product-fields" data-sg23-masterdry-fields <?php echo $product === 'silica' ? 'hidden' : ''; ?>>
                            <div class="sg23-md-grid">
                                <div class="sg23-field-block">
                                    <label for="sg23_container_capacity">Kapasitas Ruang Kontainer</label>
                                    <div class="sg23-select-wrap">
                                        <span class="sg23-select-leading" aria-hidden="true"><?php echo sg_v23_icon('cube'); ?></span>
                                        <select class="sg23-control sg23-select--leading" id="sg23_container_capacity" name="sg23_container_capacity">
                                            <option value="33" <?php selected($capacity, '33'); ?>>20 Feet Standard · 33 CBM</option>
                                            <option value="67" <?php selected($capacity, '67'); ?>>40 Feet Standard · 67 CBM</option>
                                            <option value="76" <?php selected($capacity, '76'); ?>>40 Feet High Cube · 76 CBM</option>
                                        </select>
                                    </div>
                                </div>
                                <div class="sg23-field-block">
                                    <label for="sg23_cargo_cbm">Volume Barang/Komoditi (CBM per kontainer)</label>
                                    <div class="sg23-input-suffix">
                                        <input class="sg23-control" id="sg23_cargo_cbm" name="sg23_cargo_cbm" type="number" min="0" step="0.1" value="<?php echo esc_attr(sg_v23_num_text('sg23_cargo_cbm', '20')); ?>" inputmode="decimal">
                                        <span class="sg23-suffix-unit">CBM</span>
                                    </div>
                                    <small class="sg23-help">Headspace = Kapasitas Kontainer − Volume Barang/Komoditi.</small>
                                </div>
                                <div class="sg23-field-block">
                                    <label for="sg23_container_count">Jumlah Kontainer</label>
                                    <div class="sg23-input-prefix">
                                        <span aria-hidden="true"><?php echo sg_v23_icon('box'); ?></span>
                                        <input class="sg23-control" id="sg23_container_count" name="sg23_container_count" type="number" min="1" max="1000" step="1" value="<?php echo esc_attr(sg_v23_num_text('sg23_container_count', '1')); ?>" inputmode="numeric">
                                    </div>
                                </div>
                                <div class="sg23-field-block">
                                    <label for="sg23_container_duration">Durasi Perjalanan</label>
                                    <div class="sg23-input-suffix sg23-input-suffix--prefix">
                                        <span class="sg23-suffix-prefix" aria-hidden="true"><?php echo sg_v23_icon('calendar'); ?></span>
                                        <input class="sg23-control" id="sg23_container_duration" name="sg23_container_duration" type="number" min="1" max="3650" step="1" value="<?php echo esc_attr(sg_v23_num_text('sg23_container_duration', '30')); ?>" inputmode="numeric">
                                        <span class="sg23-suffix-unit">hari</span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <button type="submit" class="sg23-submit">
                            <span class="sg23-submit-ico" aria-hidden="true"><?php echo sg_v23_icon('calc'); ?></span>
                            <span>Hitung Kebutuhan</span>
                            <b aria-hidden="true"><?php echo sg_v23_icon('arrow'); ?></b>
                        </button>
                    </section>

                    <aside class="sg23-output-panel">
                        <?php echo sg_v23_result_html($result, $is_example); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>
                    </aside>
                </div>
            </form>

            <footer class="sg23-benefits">
                <div>
                    <span class="sg23-benefit-icon sg23-shield" aria-hidden="true"><?php echo sg_v23_icon('shield'); ?></span>
                    <p><b>Formula Akurat</b><small>Berbasis standar fisikokimia</small></p>
                </div>
                <div>
                    <span class="sg23-benefit-icon sg23-bolt" aria-hidden="true"><?php echo sg_v23_icon('bolt'); ?></span>
                    <p><b>Perhitungan Cepat</b><small>Hasil dalam hitungan detik</small></p>
                </div>
                <div>
                    <span class="sg23-benefit-icon sg23-chart" aria-hidden="true"><?php echo sg_v23_icon('bars'); ?></span>
                    <p><b>Aman &amp; Andal</b><small>Untuk berbagai industri</small></p>
                </div>
                <div>
                    <span class="sg23-benefit-icon sg23-headset" aria-hidden="true"><?php echo sg_v23_icon('headset'); ?></span>
                    <p><b>Butuh Bantuan?</b><small>Hubungi tim kami</small></p>
                </div>
            </footer>
            <p class="sg23-disclaimer">Kalkulator memberikan estimasi awal, bukan jaminan performa. Hasil aktual dipengaruhi kondisi produk, kemasan, lingkungan, proses penyimpanan, dan spesifikasi desiccant. Konsultasikan kebutuhan khusus kepada tim teknis DESICCANTO.</p>
        </div>
        <?php
        return ob_get_clean();
    }
}

if (!function_exists('sg_v23_assets')) {
    function sg_v23_assets() {
        ob_start();
        ?>
<style id="sg23-style">
.sg23-calculator,.sg23-calculator *{box-sizing:border-box}
.sg23-calculator{
  --sg-blue:#0b75df;--sg-blue2:#0758bd;--sg-blue-deep:#0a4ea6;
  --sg-ink:#112954;--sg-ink2:#243f66;--sg-muted:#5d708a;--sg-line:#c9daee;
  --sg-green:#179c66;--sg-green-dk:#146f46;--sg-green-bg:#e3f6ea;--sg-green-line:#a7dcc2;
  --sg-amber-bg:#fbf6df;--sg-amber-line:#ebe0a8;
  position:relative;max-width:1480px;margin:22px auto;padding:clamp(16px,2vw,26px) clamp(14px,2vw,26px) 14px;
  border:1px solid #dbe7f5;border-radius:24px;overflow:hidden;
  background:
    radial-gradient(900px 420px at 0% 0%,rgba(190,222,255,.55),transparent 62%),
    radial-gradient(700px 360px at 100% 100%,rgba(11,117,223,.16),transparent 60%),
    linear-gradient(170deg,#fbfdff 0%,#f3f8fd 48%,#e8f2fc 100%);
  box-shadow:0 22px 55px -18px rgba(17,41,84,.22);
  color:var(--sg-ink);
  font-family:inherit;font-size:14px;line-height:1.45;-webkit-font-smoothing:antialiased;
}
.sg23-calculator::before,.sg23-calculator::after{content:"";position:absolute;z-index:0;pointer-events:none;border-radius:50%}
.sg23-calculator::before{right:-140px;bottom:-170px;width:460px;height:360px;background:radial-gradient(closest-side,rgba(11,117,223,.26),transparent);transform:rotate(-14deg)}
.sg23-calculator::after{left:-160px;bottom:-190px;width:420px;height:320px;background:radial-gradient(closest-side,rgba(120,180,250,.3),transparent)}
.sg23-calculator>*{position:relative;z-index:1}
.sg23-ico{width:1em;height:1em;display:inline-block;vertical-align:-.14em;flex:0 0 auto}
.sg23-calculator [hidden]{display:none!important}

/* Header */
.sg23-header{display:flex;align-items:center;gap:16px;margin:0 0 16px;padding:2px 4px 0}
.sg23-brand{display:flex;align-items:center;gap:10px;flex:0 0 auto}
.sg23-logo{width:46px;height:46px;flex:0 0 46px}
.sg23-logo svg{width:100%;height:100%;display:block}
.sg23-brand strong{display:block;color:#0864c4;font-size:clamp(20px,2vw,27px);font-weight:900;letter-spacing:-.5px;line-height:1.02;white-space:nowrap}
.sg23-brand small{display:block;color:#2c4365;font-size:10.5px;margin-top:3px;white-space:nowrap}
.sg23-header-divider{width:2px;height:44px;background:#9cbfe6;border-radius:2px;flex:0 0 2px}
.sg23-heading{min-width:0;flex:1}
.sg23-heading h2{margin:0 0 3px;color:#0f2a55;font-size:clamp(19px,2.05vw,28px);font-weight:900;line-height:1.14;letter-spacing:-.4px}
.sg23-heading p{margin:0;color:#31496b;font-size:clamp(12px,1.1vw,14px);line-height:1.4}
.sg23-trust{display:inline-flex;align-items:center;gap:8px;padding:9px 14px 9px 10px;border:1px solid #cfe2f6;border-radius:999px;background:#fff;color:#123763;white-space:nowrap;font-size:12px;font-weight:700;box-shadow:0 4px 12px rgba(17,41,84,.06)}
.sg23-trust span{display:grid;place-items:center;width:24px;height:24px;border-radius:50%;background:linear-gradient(160deg,#22b573,#12925a);color:#fff;font-size:14px}

/* Product switch */
.sg23-product-switch{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:0 0 16px}
.sg23-product-option{position:relative;display:flex;align-items:center;gap:16px;min-height:clamp(100px,8.6vw,128px);padding:14px 50px 14px 14px;border:1px solid #d5e2f1;border-radius:16px;background:linear-gradient(180deg,#ffffff 0%,#f1f6fd 100%);text-align:left;color:var(--sg-ink);font:inherit;cursor:pointer;transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.sg23-product-option:hover{border-color:#86b6ea;transform:translateY(-1px);box-shadow:0 8px 18px rgba(17,41,84,.08)}
.sg23-product-option:focus-visible{outline:3px solid rgba(11,117,223,.35);outline-offset:2px}
.sg23-product-option.is-active{border:1px solid #0b75df;background:linear-gradient(105deg,#0d7fe9 0%,#0a66d6 48%,#0a5cc6 100%);color:#fff;box-shadow:0 12px 26px -8px rgba(9,110,220,.55)}
.sg23-product-visual{display:flex;align-items:center;justify-content:center;flex:0 0 clamp(100px,10.4vw,148px);height:clamp(70px,6.8vw,96px);border-radius:12px;background:#e8f2fd;overflow:hidden;border:1px solid rgba(11,117,223,.12)}
.sg23-product-option.is-active .sg23-product-visual{background:rgba(255,255,255,.16);border-color:rgba(255,255,255,.3)}
.sg23-sachet-svg{width:66px;height:80px;display:block}
.sg23-sachet-svg.is-compact{width:clamp(56px,5.6vw,76px);height:clamp(66px,6.6vw,90px)}
.sg23-ship-svg{width:100%;height:100%;display:block}
.sg23-product-copy{display:block;min-width:0;flex:1}
.sg23-product-copy strong{display:block;margin-bottom:4px;font-size:clamp(15px,1.35vw,18.5px);font-weight:900;line-height:1.2;letter-spacing:-.2px}
.sg23-product-copy small{display:block;color:inherit;opacity:.9;font-size:clamp(11.5px,1vw,13px);line-height:1.45}
.sg23-selected-mark{display:none;position:absolute;top:12px;right:13px;place-items:center;width:28px;height:28px;border-radius:50%;background:rgba(255,255,255,.18);color:#fff;font-size:15px;border:2px solid #fff;box-shadow:0 3px 8px rgba(4,40,96,.2)}
.sg23-selected-mark .sg23-ico{stroke-width:2.6}
.sg23-product-option.is-active .sg23-selected-mark{display:grid}

/* Workspace */
.sg23-workspace{display:grid;grid-template-columns:minmax(0,1.46fr) minmax(370px,.96fr);gap:16px;align-items:stretch}
.sg23-input-panel,.sg23-output-panel{min-width:0;border-radius:18px}
.sg23-input-panel{padding:clamp(16px,1.7vw,22px);border:1.5px solid #9cc4f0;background:linear-gradient(180deg,rgba(255,255,255,.94),rgba(250,253,255,.9));box-shadow:0 10px 26px -14px rgba(17,41,84,.25)}
.sg23-panel-title,.sg23-panel-subtitle{display:flex;align-items:center;gap:10px}
.sg23-panel-title{margin:0 0 12px}
.sg23-panel-title h3{margin:0;color:#0f2a55;font-size:clamp(17px,1.45vw,21px);font-weight:900;letter-spacing:-.2px}
.sg23-cube-icon{display:grid;place-items:center;flex:0 0 34px;width:34px;height:34px;border-radius:9px;background:#e2efff;color:#0b6fd8;font-size:19px}
.sg23-cube-icon--sm{flex:0 0 28px;width:28px;height:28px;font-size:15px;border-radius:8px}
.sg23-panel-subtitle{margin:14px 0 11px;padding-top:13px;border-top:1px solid #e1eaf5}
.sg23-panel-subtitle h4{margin:0;color:#0f2a55;font-size:16px;font-weight:900}

.sg23-field-block{min-width:0;margin:0 0 13px}
.sg23-field-label,.sg23-field-block>label,.sg23-dims-three label,.sg23-vol-col label{display:block;margin:0 0 6px;color:#152c54;font-size:13px;font-weight:800}
.sg23-category-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.sg23-category{display:flex;align-items:center;gap:10px;min-width:0;min-height:56px;padding:8px 11px;border:1px solid #d3dfee;border-radius:12px;background:linear-gradient(180deg,#fff,#f4f8fd);color:#16294a;font:inherit;text-align:left;cursor:pointer;transition:.16s ease}
.sg23-category:hover{border-color:#8bbaed}
.sg23-category:focus-visible{outline:3px solid rgba(11,117,223,.32);outline-offset:2px}
.sg23-cat-ico{display:grid;place-items:center;flex:0 0 36px;width:36px;height:36px;border-radius:9px;background:#e3f3e7;color:#179c66;font-size:19px}
.sg23-category[data-sg23-category="non-logam"] .sg23-cat-ico{background:#e3effd;color:#0b75df}
.sg23-category[data-sg23-category="industri"] .sg23-cat-ico{background:#eceffa;color:#3c5aa6}
.sg23-category b{display:block;font-size:12.5px;font-weight:850;line-height:1.25}
.sg23-category small{display:block;color:inherit;opacity:.74;font-size:11px;line-height:1.25}
.sg23-category.is-active{border-color:#0b75df;background:linear-gradient(110deg,#1186f2,#075ec4);color:#fff;box-shadow:0 8px 16px -6px rgba(11,117,223,.5)}
.sg23-category.is-active .sg23-cat-ico{background:rgba(255,255,255,.2);color:#fff}
.sg23-category.is-active small{opacity:.86}

.sg23-select-wrap,.sg23-input-prefix{position:relative;display:flex;align-items:center}
.sg23-select-leading,.sg23-input-prefix>span{position:absolute;left:12px;display:grid;place-items:center;pointer-events:none;font-size:17px;line-height:1;color:#1e78d4}
.sg23-control{display:block;width:100%;min-width:0;height:42px;padding:8px 11px;border:1px solid #c6d5e6;border-radius:10px;background:#fff;color:#14294c;font:inherit;font-size:13.5px;font-weight:600;line-height:1.3;transition:border-color .16s,box-shadow .16s}
select.sg23-control{padding-right:34px;appearance:none;-webkit-appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23243f66' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 11px center;background-size:15px}
.sg23-control--leading,.sg23-select--leading,.sg23-input-prefix .sg23-control{padding-left:36px}
.sg23-control:hover{border-color:#9dbde2}
.sg23-control:focus{outline:0;border-color:#0b75df;box-shadow:0 0 0 3px rgba(11,117,223,.16)}
input[type=number].sg23-control::-webkit-outer-spin-button,input[type=number].sg23-control::-webkit-inner-spin-button{opacity:.55}

.sg23-dim-row{display:grid;grid-template-columns:auto minmax(0,1fr);gap:12px;align-items:end;margin:0 0 12px}
.sg23-method-col{min-width:0}
.sg23-dims-col,.sg23-vol-col{min-width:0}
.sg23-method-switch{display:inline-flex;flex:0 0 auto;border:1px solid #c6d5e6;border-radius:11px;overflow:hidden;background:#eff4fb;height:42px;padding:3px;gap:3px}
.sg23-method-opt{display:flex;margin:0;cursor:pointer}
.sg23-method-opt input{position:absolute;opacity:0;pointer-events:none}
.sg23-method-opt span{display:inline-flex;align-items:center;gap:6px;padding:0 14px;height:100%;border-radius:8px;font-size:12.5px;font-weight:800;color:#2a4166;transition:.15s ease}
.sg23-method-opt input:checked+span{background:linear-gradient(110deg,#1186f2,#075ec4);color:#fff;box-shadow:0 4px 10px -4px rgba(11,117,223,.6)}
.sg23-method-opt input:focus-visible+span{outline:2px solid #0b75df;outline-offset:1px}
.sg23-vol-col label{margin-bottom:6px}

.sg23-dims-three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0}
.sg23-dims-three>div,.sg23-bottom-row>div{min-width:0}
.sg23-bottom-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;align-items:start}
.sg23-env-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-items:start;margin:14px 0 0;padding-top:13px;border-top:1px dashed #dbe5f1}
.sg23-env-row .sg23-field-block{margin:0}
.sg23-env-row+.sg23-help{margin-top:8px}
.sg23-md-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2px 12px;align-items:start}
.sg23-bottom-row .sg23-field-block{margin:0}
.sg23-input-suffix{display:flex;align-items:center;height:42px;border:1px solid #c6d5e6;border-radius:10px;background:#fff;overflow:hidden;transition:border-color .16s,box-shadow .16s}
.sg23-input-suffix:focus-within{border-color:#0b75df;box-shadow:0 0 0 3px rgba(11,117,223,.16)}
.sg23-suffix-prefix{display:grid;place-items:center;padding:0 0 0 11px;font-size:16px;line-height:1;color:#1e78d4}
.sg23-input-suffix .sg23-control{border:0;height:100%;padding:8px 8px;box-shadow:none!important;border-radius:0;background:transparent}
.sg23-suffix-unit{display:grid;place-items:center;height:100%;padding:0 11px;background:#edf3fa;border-left:1px solid #d3dfee;color:#1c3660;font-size:12.5px;font-weight:800;white-space:nowrap}
.sg23-cargo-block{margin:14px 0 0;padding-top:13px;border-top:1px dashed #dbe5f1}
.sg23-cargo-fields{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;align-items:start}
.sg23-cargo-fields .sg23-field-block{display:grid;grid-row:span 2;grid-template-rows:subgrid;margin:0}
.sg23-cargo-block>.sg23-help{margin-top:8px}
.sg23-help{display:block;margin-top:6px;color:#5f7591;font-size:11.5px;line-height:1.5}
.sg23-help strong{color:#213c66}

.sg23-submit{display:flex;align-items:center;justify-content:center;gap:10px;width:100%;height:52px;margin:16px 0 0;padding:10px 18px;border:0;border-radius:12px;background:linear-gradient(95deg,#1186f2 0%,#0a68d9 50%,#0757bb 100%);color:#fff;font:inherit;font-size:16px;font-weight:850;letter-spacing:.1px;cursor:pointer;box-shadow:0 12px 24px -10px rgba(11,117,223,.75),inset 0 1px 0 rgba(255,255,255,.25);transition:transform .16s ease,filter .16s ease,box-shadow .16s ease}
.sg23-submit:hover{filter:brightness(1.05);transform:translateY(-1px);box-shadow:0 16px 28px -10px rgba(11,117,223,.8)}
.sg23-submit:active{transform:translateY(1px)}
.sg23-submit:focus-visible{outline:3px solid rgba(11,117,223,.4);outline-offset:3px}
.sg23-submit-ico{display:grid;place-items:center;font-size:20px}
.sg23-submit b{display:grid;place-items:center;font-size:19px;font-weight:700;line-height:1;margin-left:2px}
.sg23-submit b .sg23-ico{stroke-width:2.6}

/* Output */
.sg23-output-panel{padding:clamp(14px,1.5vw,20px);border:1.5px solid var(--sg-green-line);background:linear-gradient(165deg,#dff6e8 0%,#d3f1e0 45%,#e6f8ef 100%);box-shadow:0 10px 26px -14px rgba(23,156,102,.45);display:flex;flex-direction:column}
.sg23-result-card{display:flex;flex-direction:column;gap:12px;height:100%}
.sg23-result-heading{display:flex;align-items:center;gap:10px}
.sg23-check{display:grid;place-items:center;width:34px;height:34px;flex:0 0 34px;border-radius:50%;background:linear-gradient(160deg,#22b573,#12925a);color:#fff;font-size:18px;box-shadow:0 4px 10px -3px rgba(18,146,90,.6)}
.sg23-check .sg23-ico{stroke-width:2.8}
.sg23-result-heading h3{margin:0;color:var(--sg-green-dk);font-size:clamp(18px,1.55vw,21px);font-weight:900;letter-spacing:-.2px}
.sg23-example-tag{margin:-2px 0 0;padding:8px 12px;border:1px dashed #9fd4bb;border-radius:10px;background:rgba(255,255,255,.55);color:#1d5e42;font-size:12px;line-height:1.45}
.sg23-example-tag b{font-weight:850}
.sg23-result-hero{display:flex;align-items:center;gap:14px;padding:14px;border:1px solid #bfe4d0;border-radius:15px;background:linear-gradient(180deg,#ffffff,#f5fbf7);box-shadow:0 6px 16px -10px rgba(17,41,84,.3)}
.sg23-result-product-icon{display:grid;place-items:center;flex:0 0 86px;height:100px;border:1px solid #c9def4;border-radius:12px;background:linear-gradient(180deg,#ffffff,#e9f3fd);overflow:hidden}
.sg23-result-product-icon .sg23-sachet-svg{width:68px;height:84px}
.sg23-result-number{min-width:0;flex:1}
.sg23-result-number>span{display:block;color:#16305a;font-size:13.5px;font-weight:800;margin-bottom:2px}
.sg23-result-number>strong{display:block;color:#0b6fdc;font-size:clamp(30px,3.1vw,44px);font-weight:900;letter-spacing:-1.2px;line-height:1.06;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.sg23-result-number>strong small{font-size:.5em;font-weight:850;letter-spacing:-.3px;margin-left:2px}
.sg23-result-number>b{display:block;margin-top:5px;color:#1c3558;font-size:12.5px;font-weight:750}

.sg23-detail-card{padding:14px 15px 12px;border:1px solid #bfe4d0;border-radius:15px;background:linear-gradient(180deg,#ffffff,#f7fcf9);box-shadow:0 6px 16px -12px rgba(17,41,84,.3)}
.sg23-detail-card h4{display:flex;align-items:center;gap:7px;margin:0 0 9px;color:#156b45;font-size:14.5px;font-weight:900}
.sg23-info-badge{display:inline-grid;place-items:center;flex:0 0 18px;width:18px;height:18px;border-radius:50%;background:#1e78d4;color:#fff;font-size:12px}
.sg23-info-badge .sg23-ico{stroke-width:2.4}
.sg23-detail-card dl{margin:0;display:grid;gap:2px}
.sg23-detail-card dl>div{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);align-items:center;gap:8px;padding:6px 2px;border-radius:8px;font-size:12.5px;line-height:1.35}
.sg23-detail-card dl>div+div{border-top:1px solid #e6f1ea}
.sg23-detail-card dt{display:flex;align-items:center;gap:8px;min-width:0;color:#25405f;font-weight:700}
.sg23-row-ico{display:grid;place-items:center;flex:0 0 18px;width:18px;height:18px;border-radius:6px;background:#e2effd;color:#0b6fd8;font-size:12px}
.sg23-detail-card dl>div:nth-child(4n+2) .sg23-row-ico{background:#e0f4e9;color:#12925a}
.sg23-detail-card dl>div:nth-child(4n+3) .sg23-row-ico{background:#e9ecfb;color:#3c5aa6}
.sg23-detail-card dl>div:nth-child(4n+4) .sg23-row-ico{background:#fdf1d6;color:#b07712}
.sg23-detail-card dt span{min-width:0;overflow-wrap:anywhere}
.sg23-detail-card dd{margin:0;display:flex;align-items:baseline;gap:6px;color:#0f2a55;font-weight:850;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.sg23-detail-card dd::before{content:":";color:#7c93ad;font-weight:700;flex:0 0 auto}
.sg23-detail-card dd .sg23-dim{color:#4b6382;font-weight:600;font-size:.94em}

.sg23-note{display:flex;align-items:flex-start;gap:10px;margin-top:auto;padding:12px 14px;border:1px solid var(--sg-amber-line);border-radius:13px;background:linear-gradient(180deg,#fdfaea,#f8f2d6)}
.sg23-bulb{display:grid;place-items:center;flex:0 0 26px;width:26px;height:26px;border-radius:8px;background:#fff4c9;color:#c08a12;font-size:16px}
.sg23-note strong{display:block;color:#5c4a12;font-size:12.5px;font-weight:900;margin-bottom:2px}
.sg23-note p{margin:0;color:#3f4a33;font-size:12px;line-height:1.5}
.sg23-note p strong{display:inline;color:#3f4a33;font-weight:850}

.sg23-error{padding:14px 15px;border:1px solid #f0b6b6;border-radius:13px;background:#fff4f4;color:#962020;font-size:13px;line-height:1.5}
.sg23-error strong{display:block;margin-bottom:4px;font-weight:900}
.sg23-error span{display:block}

/* Benefits */
.sg23-benefits{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:16px 0 0}
.sg23-benefits>div{display:flex;align-items:center;gap:11px;padding:11px 14px;border:1px solid #d2e0f0;border-radius:13px;background:linear-gradient(180deg,rgba(255,255,255,.96),rgba(240,246,253,.92));box-shadow:0 6px 14px -10px rgba(17,41,84,.35)}
.sg23-benefit-icon{display:grid;place-items:center;flex:0 0 38px;width:38px;height:38px;border-radius:10px;font-size:21px}
.sg23-shield{background:#e2eefd;color:#0b6fdc}
.sg23-bolt{background:#fff3cf;color:#e0a10e}
.sg23-chart{background:#dff5e9;color:#179c66}
.sg23-headset{background:#e4effd;color:#0b6fdc}
.sg23-benefits p{margin:0;min-width:0}
.sg23-benefits b{display:block;color:#0f2a55;font-size:13px;font-weight:850}
.sg23-benefits small{display:block;color:#5a6e88;font-size:11.5px;margin-top:2px;line-height:1.35}
.sg23-disclaimer{position:relative;margin:12px 4px 0;color:#5f7692;font-size:10.5px;line-height:1.55;text-align:center}

@media(max-width:1100px){
  .sg23-header{flex-wrap:wrap}
  .sg23-heading{flex:1 1 320px}
  .sg23-workspace{grid-template-columns:1fr}
  .sg23-trust{margin-left:auto}
}
@media(max-width:760px){
  .sg23-calculator{border-radius:18px;margin:12px auto;padding:14px 12px 12px}
  .sg23-header-divider{display:none}
  .sg23-trust{white-space:normal}
  .sg23-product-switch{grid-template-columns:1fr}
  .sg23-product-option{min-height:92px;padding:11px 42px 11px 12px}
  .sg23-product-visual{flex:0 0 84px;height:66px}
  .sg23-sachet-svg.is-compact{width:50px;height:62px}
  .sg23-category-grid{grid-template-columns:1fr}
  .sg23-dim-row,.sg23-md-grid{grid-template-columns:1fr}
  .sg23-dims-three,.sg23-bottom-row,.sg23-cargo-fields{grid-template-columns:1fr 1fr}
  .sg23-dims-three>div:last-child{grid-column:1/-1}
  .sg23-bottom-row .sg23-field-block:last-child,.sg23-cargo-fields .sg23-field-block:last-child{grid-column:1/-1}
  .sg23-benefits{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sg23-result-hero{gap:12px;padding:12px}
  .sg23-result-product-icon{flex:0 0 68px;height:84px}
  .sg23-result-product-icon .sg23-sachet-svg{width:54px;height:70px}
  .sg23-detail-card dl>div{grid-template-columns:1fr;gap:2px;padding:7px 2px}
  .sg23-detail-card dd{padding-left:26px}
}
@media(max-width:440px){
  .sg23-header{gap:8px 10px}
  .sg23-brand{flex:1 1 auto;min-width:0}
  .sg23-brand strong{font-size:20px}
  .sg23-brand small{white-space:normal;line-height:1.3}
  .sg23-logo{width:38px;height:38px;flex:0 0 38px}
  .sg23-dims-three,.sg23-bottom-row,.sg23-env-row{grid-template-columns:1fr}
  .sg23-dims-three>div:last-child,.sg23-bottom-row .sg23-field-block:last-child,.sg23-cargo-fields .sg23-field-block:last-child,.sg23-env-row .sg23-field-block:last-child{grid-column:auto}
  .sg23-benefits{grid-template-columns:1fr}
  .sg23-cargo-fields{grid-template-columns:1fr}
  .sg23-result-number>strong{font-size:30px}
}
@media(prefers-reduced-motion:reduce){
  .sg23-calculator *{transition:none!important;animation:none!important;scroll-behavior:auto!important}
}
</style>
        <?php
        return ob_get_clean();
    }
}

if (!function_exists('sg_v23_enqueue_script')) {
    /**
     * Muat mesin kalkulator dari CDN GitHub (deferred, di footer).
     * Bila CDN gagal dimuat, form tetap bisa disubmit dan dihitung PHP (fallback).
     */
    function sg_v23_enqueue_script() {
        wp_enqueue_script(
            'sg23-kalkulator',
            SG_V23_SCRIPT_URL,
            [],
            SG_V23_VERSION,
            ['in_footer' => true, 'strategy' => 'defer']
        );
    }
}

if (!function_exists('sg_v23_script_tag')) {
    /**
     * Tandai script kalkulator dengan data-no-defer="1" agar LiteSpeed Cache tidak
     * menunda pemuatannya sampai interaksi pertama pengunjung (LiteSpeed Delay JS).
     * Tanpa ini, klik pertama pada tombol Hitung bisa jatuh ke submit POST biasa
     * sebelum JS sempat dimuat. Script tetap defer (tidak memblokir render).
     */
    function sg_v23_script_tag($tag, $handle) {
        if ('sg23-kalkulator' === $handle && false === strpos($tag, 'data-no-defer')) {
            $tag = str_replace(' src=', ' data-no-defer="1" src=', $tag);
        }
        return $tag;
    }
    add_filter('script_loader_tag', 'sg_v23_script_tag', 10, 2);
}

if (!function_exists('sg_v23_data')) {
    /**
     * Data komoditas & material untuk JS; sumbernya sama dengan yang dipakai PHP.
     * JSON_HEX_TAG dkk. mencegah penutupan tag </script> yang tidak disengaja.
     */
    function sg_v23_data() {
        $payload = [
            'commodities' => sg_v23_commodity_rules(),
            'materials'   => sg_v23_materials(),
        ];
        $json = wp_json_encode($payload, JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT);
        return '<script type="application/json" data-sg23-data>' . $json . '</script>';
    }
}

if (!function_exists('sg_v23_render_full')) {
    function sg_v23_render_full() {
        static $rendered = false;
        if ($rendered) {
            return '';
        }
        $rendered = true;
        sg_v23_enqueue_script();
        return sg_v23_assets() . sg_v23_render_calculator() . sg_v23_data();
    }
}

if (!defined('SG_V23_AUTO_PAGE')) {
    // Slug halaman tempat kalkulator dipasang otomatis (tanpa shortcode).
    define('SG_V23_AUTO_PAGE', 'kalkulator-silica-gel-dan-desiccant');
}

if (!function_exists('sg_v23_auto_insert')) {
    /**
     * Auto Insert: sisipkan kalkulator ke konten halaman kalkulator tanpa shortcode.
     * Filter the_content berjalan setelah do_shortcode (prioritas 11), jadi bila
     * halaman masih memakai [kalkulator_desiccanto_v23] dan shortcode-nya berhasil,
     * konten sudah memuat penanda "sg23-calculator" dan filter ini tidak menambah
     * apa pun. Hanya jalan di loop utama halaman (bukan admin/REST/arsip).
     * Posisi: tepat sebelum heading FAQ (posisi kalkulator sejak v2.3); bila
     * heading itu tidak ditemukan, kalkulator ditaruh di akhir konten.
     */
    function sg_v23_auto_insert($content) {
        if (is_admin() || !is_singular('page') || !in_the_loop() || !is_main_query()) {
            return $content;
        }
        if (!is_page(SG_V23_AUTO_PAGE)) {
            return $content;
        }
        if (false !== strpos($content, 'sg23-calculator')) {
            return $content;
        }
        $calc = sg_v23_render_full();
        if ('' === $calc) {
            return $content;
        }
        $pos = strpos($content, 'id="h-pertanyaan-umum');
        if (false !== $pos) {
            $start = strrpos(substr($content, 0, $pos), '<h2');
            if (false !== $start) {
                return substr($content, 0, $start) . $calc . substr($content, $start);
            }
        }
        return $content . $calc;
    }
    add_filter('the_content', 'sg_v23_auto_insert', 20);
}

add_shortcode('kalkulator_desiccanto_v23', 'sg_v23_render_full');
