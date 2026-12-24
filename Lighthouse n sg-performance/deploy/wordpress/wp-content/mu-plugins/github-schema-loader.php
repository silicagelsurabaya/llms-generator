<?php
/**
 * Plugin Name: GitHub Centralized JSON-LD & LLMs Loader
 * Description: Menghapus JSON-LD lama (SEOPress PRO/tema) & memuat schema terpusat dari GitHub Actions untuk SEMUA halaman, termasuk /price-list-products/.
 *
 * Perubahan dari versi lama:
 * - Pengecualian /price-list-products/ dihapus, jadi halaman itu juga memakai
 *   entri schemas.json dari GitHub (7 node Product lengkap).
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

        $scheme = is_ssl() ? 'https' : 'http';
        $host   = strtolower($_SERVER['HTTP_HOST'] ?? 'silicagel.id');
        if (strpos($host, 'www.') === 0) {
            $host = substr($host, 4);
        }
        $path = strtok($_SERVER['REQUEST_URI'] ?? '/', '?');
        $path = rtrim($path, '/') . '/';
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
