<?php
/**
 * Plugin Name: SG Performance — Preload LCP & Resource Hints
 * Description: Optimasi Core Web Vitals tanpa mengubah tema: preload gambar LCP (featured image) dengan srcset yang sama seperti <img>, plus preconnect ke host pihak ketiga yang dipakai situs.
 *
 * Kenapa ini membantu:
 * - Gambar LCP beranda (banner) baru ditemukan browser di tengah HTML (±16 KB
 *   setelah </head>). Dengan <link rel="preload" as="image" imagesrcset=...
 *   imagesizes=...> di awal <head>, browser mulai mengunduh gambar bersamaan
 *   dengan parsing HTML -> LCP lebih cepat.
 * - preconnect hemat DNS+TLS untuk GTM, AdSense, dan Ahrefs yang dimuat
 *   LiteSpeed secara deferred -> TBT/INP sedikit lebih ringan.
 *
 * Catatan: skrip pihak ketiga (GTM, AdSense, Ahrefs, Sign in with Google) sudah
 * diubah LiteSpeed menjadi type="litespeed/javascript" (deferred), jadi tidak
 * perlu di-defer lagi di sini.
 */

if (!defined('ABSPATH')) {
    exit;
}

/**
 * Preconnect ke host pihak ketiga yang ada di hampir semua halaman.
 * Dipasang lewat filter bawaan WordPress (wp_resource_hints).
 */
add_filter('wp_resource_hints', function ($hints, $relation_type) {
    if ('preconnect' !== $relation_type) {
        return $hints;
    }
    $hosts = [
        'https://www.googletagmanager.com',
        'https://pagead2.googlesyndication.com',
        'https://analytics.ahrefs.com',
    ];
    foreach ($hosts as $href) {
        $hints[] = ['href' => $href];
    }
    return $hints;
}, 10, 2);

/**
 * Preload gambar unggulan (featured image) halaman/artikel sebagai LCP.
 * Atribut imagesrcset/imagesizes diambil dari fungsi WordPress yang sama
 * dengan yang dipakai tema, jadi browser memilih file yang sama dengan <img>
 * (tidak mengunduh dua kali). Hanya untuk halaman singular yang punya
 * featured image; halaman arsip/kategori tidak diubah.
 */
function sg_perf_preload_lcp_image() {
    if (!is_singular()) {
        return;
    }
    $post_id = get_queried_object_id();
    if (!$post_id || !has_post_thumbnail($post_id)) {
        return;
    }
    $attachment_id = get_post_thumbnail_id($post_id);
    $src           = wp_get_attachment_image_src($attachment_id, 'full');
    if (!$src || empty($src[0])) {
        return;
    }

    $attrs = ' href="' . esc_url($src[0]) . '"';
    $srcset = wp_get_attachment_image_srcset($attachment_id, 'full');
    if ($srcset) {
        $attrs .= ' imagesrcset="' . esc_attr($srcset) . '"';
    }
    $sizes = wp_get_attachment_image_sizes($attachment_id, 'full');
    if ($sizes) {
        $attrs .= ' imagesizes="' . esc_attr($sizes) . '"';
    }
    echo '<link rel="preload" as="image"' . $attrs . ' fetchpriority="high" />' . "\n";
}
add_action('wp_head', 'sg_perf_preload_lcp_image', 1);

/**
 * Gambar yang bukan LCP (tanpa fetchpriority=high) diberi decoding async agar
 * decode gambar tidak menahan main thread. Atribut loading tidak diubah agar
 * gambar pertama di konten artikel tetap dimuat eager oleh WordPress.
 */
add_filter('wp_get_attachment_image_attributes', function ($attr, $attachment, $size) {
    if (isset($attr['fetchpriority']) && 'high' === $attr['fetchpriority']) {
        return $attr;
    }
    $attr['decoding'] = 'async';
    return $attr;
}, 10, 3);
