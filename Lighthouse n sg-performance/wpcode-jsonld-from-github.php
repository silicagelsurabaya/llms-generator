<?php
/**
 * CETAK JSON-LD DARI schemas.json (GitHub) — WPCode PHP Snippet
 *
 * Cara kerja:
 * - Halaman WordPress TIDAK menyimpan schema sendiri. Setiap kali wp_head jalan,
 *   snippet mengambil schemas.json dari GitHub (raw), memilih entri yang URL-nya
 *   cocok dengan halaman saat ini, lalu mencetak <script type="application/ld+json">.
 * - schemas.json di-cache 10 menit di transient; bila GitHub gagal dihubungi,
 *   dipakai salinan terakhir yang berhasil (option sg_jsonld_last_good).
 * - Setelah GitHub Action selesai commit, schema baru tayang paling lambat
 *   SG_JSONLD_CACHE_TTL + purge cache halaman (LiteSpeed).
 *
 * PENTING: matikan snippet/plugin lama yang juga mencetak JSON-LD schema.org
 * (kalau tidak, akan ada dua blok JSON-LD untuk URL yang sama).
 *
 * Instalasi:
 * 1. SG_JSONLD_RAW_URL sudah diisi untuk repo silicagelsurabaya/llms-generator
 *    (raw.githubusercontent.com/silicagelsurabaya/llms-generator/main/schemas.json).
 * 2. WPCode > Add Snippet > PHP Snippet, salin file ini TANPA baris <?php,
 *    aktifkan (Auto Insert > Site Wide Header).
 * 3. Hapus/unpublish snippet lama yang mencetak JSON-LD statis.
 * 4. Purge LiteSpeed Cache, lalu cek view-source: hanya boleh ada satu blok ld+json.
 */

if ( ! defined( 'SG_JSONLD_RAW_URL' ) ) {
	define( 'SG_JSONLD_RAW_URL', 'https://raw.githubusercontent.com/silicagelsurabaya/llms-generator/main/schemas.json' );
}
if ( ! defined( 'SG_JSONLD_CACHE_TTL' ) ) {
	define( 'SG_JSONLD_CACHE_TTL', 10 * MINUTE_IN_SECONDS );
}
if ( ! defined( 'SG_JSONLD_TRANSIENT' ) ) {
	define( 'SG_JSONLD_TRANSIENT', 'sg_jsonld_schemas_v1' );
}

/** Samakan bentuk URL: huruf kecil, tanpa query, selalu diakhiri "/". */
function sg_jsonld_norm( $url ) {
	$p = wp_parse_url( trim( (string) $url ) );
	if ( empty( $p['host'] ) ) {
		return '';
	}
	$path = isset( $p['path'] ) && '' !== $p['path'] ? $p['path'] : '/';
	if ( '/' !== substr( $path, -1 ) ) {
		$path .= '/';
	}
	$scheme = isset( $p['scheme'] ) ? strtolower( $p['scheme'] ) : 'https';
	return $scheme . '://' . strtolower( $p['host'] ) . $path;
}

/** URL halaman yang sedang dibuka (beranda, artikel/halaman, kategori, produk). */
function sg_jsonld_current_url() {
	if ( is_front_page() || is_home() ) {
		return home_url( '/' );
	}
	if ( is_singular() ) {
		return get_permalink();
	}
	if ( is_category() || is_tag() || is_tax() ) {
		$term = get_queried_object();
		if ( $term && ! is_wp_error( $term ) ) {
			$link = get_term_link( $term );
			if ( ! is_wp_error( $link ) ) {
				return $link;
			}
		}
	}
	return '';
}

/** Peta URL -> schema dari GitHub, dengan cache + fallback salinan terakhir. */
function sg_jsonld_schemas() {
	$cached = get_transient( SG_JSONLD_TRANSIENT );
	if ( is_array( $cached ) && ! empty( $cached ) ) {
		return $cached;
	}
	$fallback = get_option( 'sg_jsonld_last_good' );
	$fallback = is_array( $fallback ) ? $fallback : array();

	$res = wp_remote_get(
		SG_JSONLD_RAW_URL,
		array(
			'timeout' => 5,
			'headers' => array( 'Accept' => 'application/json' ),
		)
	);
	if ( is_wp_error( $res ) || 200 !== (int) wp_remote_retrieve_response_code( $res ) ) {
		return $fallback;
	}
	$map = json_decode( wp_remote_retrieve_body( $res ), true );
	if ( ! is_array( $map ) || empty( $map ) ) {
		return $fallback;
	}

	$normalized = array();
	foreach ( $map as $url => $schema ) {
		$key = sg_jsonld_norm( $url );
		if ( $key && is_array( $schema ) && isset( $schema['@context'], $schema['@graph'] ) ) {
			$normalized[ $key ] = $schema;
		}
	}
	if ( empty( $normalized ) ) {
		return $fallback;
	}

	set_transient( SG_JSONLD_TRANSIENT, $normalized, SG_JSONLD_CACHE_TTL );
	update_option( 'sg_jsonld_last_good', $normalized, false );
	return $normalized;
}

/** Cetak JSON-LD yang cocok dengan halaman saat ini. */
function sg_jsonld_print() {
	// Jangan cetak di feed, REST, atau halaman 404.
	if ( is_feed() || is_404() ) {
		return;
	}
	$url = sg_jsonld_norm( sg_jsonld_current_url() );
	if ( ! $url ) {
		return;
	}
	$map = sg_jsonld_schemas();
	if ( empty( $map[ $url ] ) ) {
		return;
	}
	echo "\n<!-- JSON-LD: schemas.json (GitHub) -->\n";
	echo '<script type="application/ld+json">' . wp_json_encode( $map[ $url ], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . "</script>\n";
}
add_action( 'wp_head', 'sg_jsonld_print', 5 );

/**
 * Kosongkan cache schema (dipanggil manual setelah commit GitHub bila ingin
 * langsung tayang tanpa menunggu 10 menit):
 *   wp eval "delete_transient( SG_JSONLD_TRANSIENT );"
 * atau tambahkan ?sg_schema_refresh=1 saat login sebagai admin.
 */
function sg_jsonld_maybe_refresh() {
	if ( isset( $_GET['sg_schema_refresh'] ) && current_user_can( 'manage_options' ) ) {
		delete_transient( SG_JSONLD_TRANSIENT );
	}
}
add_action( 'init', 'sg_jsonld_maybe_refresh', 1 );
