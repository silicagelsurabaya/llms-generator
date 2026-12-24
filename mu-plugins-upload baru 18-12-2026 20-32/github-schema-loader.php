<?php
/**
 * Plugin Name: GitHub Centralized JSON-LD & LLMs Loader
 * Description: Menghapus JSON-LD lama (SEOPress PRO/tema) & memuat schema terpusat dari GitHub Actions untuk semua halaman, KECUALI /price-list-products/ yang JSON-LD-nya dikelola manual lewat WPCode.
 *
 * Perubahan dari versi lama:
 * - Pengecualian /price-list-products/ TETAP ADA: loader tidak menyentuh HTML
 *   halaman itu (JSON-LD manual dari WPCode dibiarkan apa adanya). Placeholder
 *   ItemList 6 produk tetap disimpan di file ini dan hanya disuntikkan bila
 *   halaman sama sekali belum punya application/ld+json (mis. snippet WPCode
 *   nonaktif) — jadi tidak pernah dobel.
 * - Cache ditulis atomik dan isinya divalidasi sebelum disimpan.
 * - TTFB aman: bila cache sudah kedaluwarsa (TTL 4 jam), file LAMA tetap
 *   dilayani dan pembaruan dari GitHub dijadwalkan lewat WP-Cron (tidak
 *   menahan request halaman). Fetch langsung hanya terjadi bila cache belum
 *   ada sama sekali, atau saat admin memaksa ?refresh_github=1.
 * - Host "www." dinormalkan agar cocok dengan kunci URL di schemas.json.
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!defined('SG_GITHUB_SYNC_TTL')) {
    define('SG_GITHUB_SYNC_TTL', 14400); // 4 jam
}

// 1. Matikan filter schema bawaan SEOPress & SEOPress PRO.
add_filter('seopress_schemas_auto_enable', '__return_false');
add_filter('seopress_pro_schemas_enable', '__return_false');
add_filter('seopress_schemas_json_ld_output', '__return_empty_string');

/**
 * Path yang JSON-LD-nya dikelola manual (bukan dari schemas.json GitHub).
 * /price-list-products/ memakai schema ItemList manual dari WPCode karena
 * daftar produk & harganya diatur manual, bukan hasil generate schema_builder.
 */
function sg_github_excluded_paths() {
    return (array) apply_filters('sg_github_excluded_paths', ['/price-list-products/']);
}

/**
 * Placeholder JSON-LD ItemList (6 produk) untuk /price-list-products/.
 * Hanya disuntikkan bila halaman belum punya application/ld+json sama sekali.
 */
function sg_github_price_list_placeholder() {
    static $json = null;
    if ($json === null) {
        $json = <<<'JSON'
{
  "@context": "https://schema.org",
  "@type": "ItemList",
  "name": "Price List Products DESICCANTO - Silica Gel & Desiccant",
  "url": "https://silicagel.id/price-list-products/",
  "numberOfItems": 6,
  "itemListElement": [
    {
      "@type": "ListItem",
      "position": 1,
      "item": {
        "@type": "Product",
        "name": "Silica Gel Natural (Small Sachet)",
        "url": "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/silica-gel-natural/",
        "image": "https://silicagel.id/wp-content/uploads/2026/08/natural-1gr-DESICCANTO1.webp",
        "description": "Silica Gel Natural ukuran 1 gram – 5 gram, kategori Food & Pharma Grade. Aman untuk makanan, herbal, dan obat. Minimal order 1 Kilogram / Bag.",
        "category": "Food & Pharma Grade",
        "brand": {
          "@type": "Brand",
          "name": "DESICCANTO"
        },
        "offers": {
          "@type": "Offer",
          "url": "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/silica-gel-natural/",
          "priceCurrency": "IDR",
          "price": 30000,
          "availability": "https://schema.org/InStock",
          "priceValidUntil": "2027-11-23",
          "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": 30000,
            "priceCurrency": "IDR",
            "unitText": "Bag (1 Kilogram)"
          }
        }
      }
    },
    {
      "@type": "ListItem",
      "position": 2,
      "item": {
        "@type": "Product",
        "name": "Silica Gel Blue (Non-Food Grade)",
        "url": "https://silicagel.id/category/silica-gel-products/silica-gel-non-foodgrade/silica-gel-blue/",
        "image": "https://silicagel.id/wp-content/uploads/2026/11/silica-gel-blue-Desiccanto.png",
        "description": "Silica Gel Blue ukuran 250gr – 500gr dan curah tanpa sachet, kategori Industrial & Electronics untuk elektronik, kamera, mesin, dan industri. Minimal order 1 Kilogram / Bag.",
        "category": "Industrial & Electronics",
        "brand": {
          "@type": "Brand",
          "name": "DESICCANTO"
        },
        "offers": {
          "@type": "Offer",
          "url": "https://silicagel.id/category/silica-gel-products/silica-gel-non-foodgrade/silica-gel-blue/",
          "priceCurrency": "IDR",
          "price": 59000,
          "availability": "https://schema.org/InStock",
          "priceValidUntil": "2027-11-23",
          "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": 59000,
            "priceCurrency": "IDR",
            "unitText": "Bag (1 Kilogram)"
          }
        }
      }
    },
    {
      "@type": "ListItem",
      "position": 3,
      "item": {
        "@type": "Product",
        "name": "Silica Gel White (Sachet)",
        "url": "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/silica-gel-white/",
        "image": "https://silicagel.id/wp-content/uploads/2026/08/silica-gel-white-product-by-DESICCANTO-500x500-1.webp",
        "description": "Silica Gel White Food Grade tersedia ukuran 2g, 5g, 10g, 25g, 50g, 100g, dan curah. Minimal order 1 Kilogram / Bag.",
        "category": "Food Grade",
        "brand": {
          "@type": "Brand",
          "name": "DESICCANTO"
        },
        "offers": {
          "@type": "AggregateOffer",
          "url": "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/silica-gel-white/",
          "priceCurrency": "IDR",
          "lowPrice": 65000,
          "offerCount": 7,
          "availability": "https://schema.org/InStock",
          "priceValidUntil": "2027-11-23"
        }
      }
    },
    {
      "@type": "ListItem",
      "position": 4,
      "item": {
        "@type": "Product",
        "name": "Silica Gel Oxyfree 1gr",
        "url": "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/silica-gel-oxyfree/",
        "image": "https://silicagel.id/wp-content/uploads/2026/08/silica-gel-oxyfree-DESICCANTO.webp",
        "description": "Silica Gel Oxyfree kemasan 1 Kg/Bag, khusus untuk mencegah bau tengik pada makanan berminyak dan makanan kering. Minimal order 1 Bag.",
        "category": "Silica gel anti bau tengik",
        "brand": {
          "@type": "Brand",
          "name": "DESICCANTO"
        },
        "offers": {
          "@type": "Offer",
          "url": "https://silicagel.id/category/silica-gel-products/silica-gel-foodgrade/silica-gel-oxyfree/",
          "priceCurrency": "IDR",
          "price": 75000,
          "availability": "https://schema.org/InStock",
          "priceValidUntil": "2027-11-23",
          "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": 75000,
            "priceCurrency": "IDR",
            "unitText": "Bag"
          }
        }
      }
    },
    {
      "@type": "ListItem",
      "position": 5,
      "item": {
        "@type": "Product",
        "name": "Magic Dry Dehumidifier Box",
        "url": "https://silicagel.id/category/desiccant-products/desiccant-serap-lembab-ruangan/",
        "image": "https://silicagel.id/wp-content/uploads/2026/08/magic-dry.webp",
        "description": "Magic Dry Dehumidifier Box berat 500 gram, kategori Household khusus untuk menyerap kelembapan ruangan, lemari, dan gudang. Minimal order 1 buah.",
        "category": "Household",
        "brand": {
          "@type": "Brand",
          "name": "DESICCANTO"
        },
        "offers": {
          "@type": "Offer",
          "url": "https://silicagel.id/category/desiccant-products/desiccant-serap-lembab-ruangan/",
          "priceCurrency": "IDR",
          "price": 35000,
          "availability": "https://schema.org/InStock",
          "priceValidUntil": "2027-11-23",
          "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": 35000,
            "priceCurrency": "IDR",
            "unitText": "buah"
          }
        }
      }
    },
    {
      "@type": "ListItem",
      "position": 6,
      "item": {
        "@type": "Product",
        "name": "Masterdry Container Desiccant",
        "url": "https://silicagel.id/category/desiccant-products/container-desiccant/",
        "image": "https://silicagel.id/wp-content/uploads/2026/09/MTD-1000.webp",
        "description": "Masterdry Container Desiccant kategori Premium Export dengan daya serap tinggi anti-bocor untuk perlindungan kargo ekspor. Minimal order 1 Box.",
        "category": "Premium Export",
        "brand": {
          "@type": "Brand",
          "name": "DESICCANTO"
        },
        "offers": {
          "@type": "Offer",
          "url": "https://silicagel.id/category/desiccant-products/container-desiccant/",
          "priceCurrency": "IDR",
          "price": 30000,
          "availability": "https://schema.org/InStock",
          "priceValidUntil": "2027-11-23",
          "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": 30000,
            "priceCurrency": "IDR",
            "unitText": "Bag"
          }
        }
      }
    }
  ]
}
JSON;
    }
    return $json;
}

/**
 * Validasi isi file sebelum disimpan ke cache.
 * File .json harus objek JSON berisi minimal satu entri dengan "@graph".
 */
function sg_github_cache_is_valid($filename, $body) {
    if (!is_string($body) || trim($body) === '') {
        return false;
    }
    if (substr($filename, -5) !== '.json') {
        return true;
    }
    $data = json_decode($body, true);
    if (!is_array($data) || empty($data)) {
        return false;
    }
    foreach ($data as $schema) {
        if (is_array($schema) && isset($schema['@context'], $schema['@graph'])) {
            return true;
        }
    }
    return false;
}

/** Path file cache untuk sebuah nama file dari GitHub (direktori dibuat bila perlu). */
function sg_github_cache_path($filename) {
    $upload_dir = wp_upload_dir();
    $cache_dir  = $upload_dir['basedir'] . '/github-sync-cache';
    if (!file_exists($cache_dir)) {
        wp_mkdir_p($cache_dir);
    }
    return $cache_dir . '/' . basename($filename);
}

/**
 * Ambil file dari GitHub lalu simpan ke cache secara atomik.
 * Return true bila cache berhasil diperbarui.
 */
function sg_github_fetch_to_cache($filename, $timeout = 8) {
    $raw_url  = 'https://' . 'raw' . '.githubusercontent' . '.com/silicagelsurabaya/llms-generator/main/' . rawurlencode(basename($filename));
    $response = wp_remote_get($raw_url, ['timeout' => $timeout]);
    $code     = is_wp_error($response) ? $response->get_error_message() : wp_remote_retrieve_response_code($response);
    if (!headers_sent()) {
        header('X-GitHub-Sync-Status: ' . $code);
    }
    if (is_wp_error($response) || (int) $code !== 200) {
        return false;
    }
    $body = wp_remote_retrieve_body($response);
    if (!sg_github_cache_is_valid($filename, $body)) {
        return false;
    }
    $local_file = sg_github_cache_path($filename);
    $tmp        = $local_file . '.tmp-' . getmypid();
    if (file_put_contents($tmp, $body) === false) {
        return false;
    }
    if (!@rename($tmp, $local_file)) {
        @unlink($tmp);
        return false;
    }
    return true;
}

/**
 * Isi file cache dari GitHub. Cache yang sudah kedaluwarsa TIDAK di-fetch di
 * dalam request: file lama dikirim apa adanya, pembaruan dijadwalkan lewat
 * WP-Cron (non-blocking) supaya TTFB tidak melonjak saat GitHub lambat.
 */
function sg_get_github_cached_file($filename) {
    $local_file = sg_github_cache_path($filename);
    $has_cache  = file_exists($local_file) && filesize($local_file) > 0;
    $force      = isset($_GET['refresh_github']) && current_user_can('manage_options');

    if ($force) {
        sg_github_fetch_to_cache($filename, 15);
    } elseif ($has_cache) {
        if (time() - filemtime($local_file) > SG_GITHUB_SYNC_TTL
            && !wp_next_scheduled('sg_github_sync_file', [$filename])) {
            wp_schedule_single_event(time(), 'sg_github_sync_file', [$filename]);
        }
    } else {
        // Belum pernah ada cache: satu kali fetch langsung.
        sg_github_fetch_to_cache($filename, 8);
    }

    return file_exists($local_file) ? file_get_contents($local_file) : '';
}

// Pembaruan cache di latar belakang (dipicu WP-Cron).
add_action('sg_github_sync_file', function ($filename) {
    sg_github_fetch_to_cache($filename, 15);
});

// 2. Layani URL publik /llms.txt dan /llms-full.txt langsung dari cache GitHub.
add_action('init', function () {
    $path = trim(parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH), '/');
    if ($path === 'llms.txt' || $path === 'llms-full.txt') {
        $content = sg_get_github_cached_file($path);
        if (!empty($content)) {
            header('Content-Type: text/plain; charset=utf-8');
            header('X-Robots-Tag: noindex');
            echo $content;
            exit;
        }
    }
}, 1);

// 3. Sapu bersih seluruh tag JSON-LD lama dari output HTML & suntikkan 1 blok terpusat dari GitHub.
add_action('template_redirect', function () {
    if (is_admin() || wp_doing_ajax() || defined('REST_REQUEST')) {
        return;
    }

    ob_start(function ($html) {
        if (is_feed() || is_404()) {
            return $html;
        }

        $path = strtok($_SERVER['REQUEST_URI'] ?? '/', '?');
        $path = rtrim($path, '/') . '/';

        // Pengecualian /price-list-products/ (dan path lain dari filter): JSON-LD
        // halaman ini dikelola manual lewat WPCode. Loader tidak membuang maupun
        // menggantinya; placeholder ItemList hanya dipakai bila belum ada JSON-LD.
        if (in_array($path, sg_github_excluded_paths(), true)) {
            // Filter sg_github_price_list_fallback = false untuk mematikan placeholder.
            if (apply_filters('sg_github_price_list_fallback', true)
                && stripos($html, 'application/ld+json') === false) {
                $placeholder = "\n<!-- Placeholder JSON-LD ItemList price-list (JSON-LD manual dikelola via WPCode) -->\n<script type=\"application/ld+json\">\n" . sg_github_price_list_placeholder() . "\n</script>\n</head>";
                $html = preg_replace('/<\/head>/i', $placeholder, $html, 1);
            }
            return $html;
        }

        $scheme = is_ssl() ? 'https' : 'http';
        $host   = strtolower($_SERVER['HTTP_HOST'] ?? 'silicagel.id');
        if (strpos($host, 'www.') === 0) {
            $host = substr($host, 4);
        }
        $current_url = $scheme . '://' . $host . $path;

        $raw     = sg_get_github_cached_file('schemas.json');
        $schemas = $raw ? json_decode($raw, true) : [];

        // URL tidak ada di schemas.json: biarkan HTML apa adanya.
        if (!is_array($schemas) || empty($schemas) || !isset($schemas[$current_url])) {
            return $html;
        }

        // Hapus semua JSON-LD lama (SEOPress, WPCode, tema, plugin lain), lalu suntik yang terpusat.
        $html = preg_replace('/<script[^>]*type=["\']application\/ld\+json["\'][^>]*>.*?<\/script>\s*/is', '', $html);

        $json_ld  = wp_json_encode($schemas[$current_url], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
        $injected = "\n<!-- Centralized JSON-LD Schema via GitHub Actions -->\n<script type=\"application/ld+json\">\n" . $json_ld . "\n</script>\n</head>";

        return preg_replace('/<\/head>/i', $injected, $html, 1);
    });
}, 0);
