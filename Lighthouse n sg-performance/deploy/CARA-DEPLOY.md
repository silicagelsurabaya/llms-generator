# Cara deploy JSON-LD, LLMS, Optimasi Core Web Vitals, dan Kalkulator v2.5.0 silicagel.id

> **Update v2.5.0 (khusus tab Silica Gel):** judul panel jadi "Data Komoditas &
> Media Penyimpanan", subjudul "Detail Media & Barang/Komoditas", label jadi
> "Jumlah Media" dan "Material Media". Input: **Volume Barang/Komoditi** (liter, diisi
> per media), **Kelembapan Awal** (% RH udara ruangan, default 60, harus lebih
> besar dari target), **Kelembapan Diinginkan** (% RH target di dalam media,
> default 40) — ketiganya satu baris, dengan teks "Headspace = Volume Ruang
> Kosong − Volume Barang/Komoditi. Isi 0 jika menghitung kapasitas ruang kosong
> penuh." di bawahnya — lalu **Suhu** (°C) dan **Faktor Keamanan**
> (1,5x / 2x / 2,5x / 3x, default **2x**) di baris bawah. Tidak ada kolom
> Jumlah Barang: Volume Barang diisi total volume barang per media.
> **Jumlah Media default 1** (sebelumnya 100); Volume Ruang Kosong diisi per
> media lalu dikalikan Jumlah Media; headspace = Volume Ruang Kosong media −
> volume barang media. Contoh: 1 media 9 L, barang 5 L → headspace 4 L,
> silica 779,183 g. Rincian hasil menampilkan "Jenis Barang/Komoditas" berisi
> nama komoditas saja (mis. Beras), tanpa angka faktor; faktornya tetap dipakai
> di rumus (hasil bumi 2,5; non-logam 1,5; industri 1,0).
> Karena kalkulator live dipasang sebagai HTML statis + JS dari jsDelivr, update
> dilakukan dengan **dua langkah bersamaan**:
> 1. Di repo GitHub `silicagelsurabaya/kalkulator`: ganti `sg-kalkulator.js` dengan
>    versi v2.5.0 dari `kalkulator-repo/` (plus `tests/` & fixture baru bila mau),
>    commit ke `main`, lalu buka
>    `https://purge.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js`.
> 2. Di WordPress halaman 491: ganti **seluruh isi** blok **HTML Kustom** dengan
>    `deploy/wordpress/wpcode/kalkulator-static.html` yang baru (salin dari preview,
>    tab `kalkulator-static.html`), lalu LiteSpeed → Toolbox → Purge All.
> JS v2.5.0 masih jalan dengan HTML lama (input yang tidak ada memakai default
> 25 °C / 60% / 40% / 2x / Jumlah Media 1), tapi label baru dan field baru baru
> terlihat setelah HTML diganti.

Semua file yang perlu diunggah ada di folder `deploy/` ini, dan versi teks
gabungannya ada di `deploy/SEMUA-FILE.txt` (bisa dibuka lalu di-copy per bagian).

## Isi paket

- `generate_llms.py` — generator lama yang dipulihkan: mengisi `llms.txt` dan
  `llms-full.txt` (auto-heal mojibake/duplikat/JSON-LD, butuh `GEMINI_API_KEY`).
  Di repo GitHub file ini sekarang hanya 3 byte (tertimpa pada commit
  16 Des 03:06), jadi workflow tidak pernah memperbarui kedua file llms lagi.
- `build_schemas.py` — pengambil data WP REST API (halaman, artikel, kategori)
  yang memanggil `save_schemas_json()` untuk menulis `schemas.json`.
- `schema_builder.py` — pembuat schema JSON-LD per URL (versi yang sudah benar).
- `warm_cache.py` — penyapu cache: mengambil semua URL dari sitemap lalu
  me-request 2 putaran (putaran 1 membentuk cache LiteSpeed di origin, putaran 2
  memastikan edge HCDN sudah HIT). Dijalankan workflow setelah commit.
- `.lighthouserc.json` + `.github/workflows/lighthouse.yml` — audit Lighthouse
  CI otomatis (mobile) untuk 3 URL: LCP, FCP, TBT, CLS, Speed Index, TTI, dan
  TTFB (`server-response-time`). Jalan tiap Senin + manual + saat file ini
  di-commit. Hasil: artifact `lighthouse-report` di tab Actions.
- `sg-performance.php` — mu-plugin optimasi: preload gambar LCP (featured
  image) dengan imagesrcset/imagesizes yang sama dengan `<img>`, preconnect ke
  GTM/AdSense/Ahrefs, decoding async untuk gambar non-LCP.
- `kalkulator-repo/` (BARU) — isi repo GitHub terpisah `silicagelsurabaya/kalkulator`
  (publik): `sg-kalkulator.js` — mesin hitung + render hasil kalkulator Desiccanto
  & MasterDry — plus tes paritas, `.gitignore`, README, dan workflow tes. File ini
  disajikan lewat CDN jsDelivr
  (`https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js`).
  Rumus, validasi, pesan error, dan HTML hasil identik dengan PHP v2.5.0.
  (Versi 2.5.0 menambah input Volume Barang/Komoditi (liter, per media), Kelembapan Awal, Kelembapan Diinginkan, Suhu, dan Faktor Keamanan untuk tab Silica Gel; Volume Ruang Kosong diisi per media lalu dikali Jumlah Media, Jumlah Media default 1.)
  Tidak perlu `.env` atau secret apa pun di repo ini (tanpa `GEMINI_API_KEY`).
- `kalkulator-desiccanto-v2.5.0.php` (WordPress/WPCode, GANTI versi sebelumnya) — HTML +
  CSS kalkulator tetap di WordPress; snippet hanya meng-enqueue JS dari CDN dan
  mengirim data komoditas/material. Submit dihitung di browser, bukan POST ke
  Hostinger. Perhitungan PHP (nonce + `sg_v23_calculate`) tetap ada sebagai
  fallback bila JS/CDN gagal dimuat. File yang sama tersedia sebagai mu-plugin
  `wordpress/wp-content/mu-plugins/sg-kalkulator.php` (cara termudah — lihat B2).
- `github-schema-loader.php` — mu-plugin JSON-LD/LLMS: tanpa pengecualian
  `/price-list-products/`, cache divalidasi + ditulis atomik, dan **anti-lonjakan
  TTFB**: cache kedaluwarsa tetap dilayani (stale) sementara pembaruan dari
  GitHub dijadwalkan lewat WP-Cron (tidak menahan request halaman).

## A. Ke repo GitHub `silicagelsurabaya/llms-generator` (branch `main`)

| File di folder ini | Di repo GitHub |
| --- | --- |
| `github-repo/generate_llms.py` | `generate_llms.py` (GANTI yang 3 byte) |
| `github-repo/build_schemas.py` | `build_schemas.py` (BARU) |
| `github-repo/schema_builder.py` | `schema_builder.py` (GANTI) |
| `github-repo/warm_cache.py` | `warm_cache.py` (GANTI; 2 putaran + log `X-HCDN-Cache-Status`) |
| `github-repo/.lighthouserc.json` | `.lighthouserc.json` (BARU) |
| `github-repo/.github/workflows/llms-generator.yml` | `.github/workflows/llms-generator.yml` (BARU) |
| `github-repo/.github/workflows/lighthouse.yml` | `.github/workflows/lighthouse.yml` (BARU) |
| `github-repo/tests/test_schema_builder.py` | `tests/test_schema_builder.py` (BARU) |
| `github-repo/tests/test_build_schemas.py` | `tests/test_build_schemas.py` (BARU) |

Lalu HAPUS `.github/workflows/update-llms.yml` (workflow lama). Semua
kemampuannya sudah dipindah ke `llms-generator.yml` (cron 8 jam,
workflow_dispatch, install dependensi, `GEMINI_API_KEY`, regenerate llms +
schemas, commit otomatis). Pastikan secret `GEMINI_API_KEY` masih ada di
Settings > Secrets and variables > Actions.

Setelah commit ke `main`:
- Workflow **LLMS Generator & Auto-Heal** langsung jalan: tes -> `generate_llms.py`
  -> `build_schemas.py` -> validasi -> commit `llms-full.txt`, `llms.txt`,
  `schemas.json`.
- Workflow **Lighthouse Audit** langsung jalan sekali (karena file barunya
  di-commit), lalu tiap Senin 08:30 WIB. Lihat ringkasan skor di tab Actions
  dan unduh artifact `lighthouse-report`.

## A2. Ke repo GitHub baru `silicagelsurabaya/kalkulator` (publik, branch `main`)

Kalkulator dipisah dari `llms-generator` karena fungsinya berbeda dan siklus
rilisnya sendiri. Buat repo **publik** baru bernama `kalkulator` (tanpa README
bawaan juga tidak masalah), lalu unggah isi folder `kalkulator-repo/` ke root repo:

| File di folder ini | Di repo `kalkulator` |
| --- | --- |
| `kalkulator-repo/sg-kalkulator.js` | `sg-kalkulator.js` |
| `kalkulator-repo/.gitignore` | `.gitignore` |
| `kalkulator-repo/README.md` | `README.md` |
| `kalkulator-repo/.github/workflows/test.yml` | `.github/workflows/test.yml` |
| `kalkulator-repo/tests/test_kalkulator_parity.py` | `tests/test_kalkulator_parity.py` |
| `kalkulator-repo/tests/kalkulator_parity_harness.mjs` | `tests/kalkulator_parity_harness.mjs` |
| `kalkulator-repo/tests/fixtures/kalkulator_cases.json` | `tests/fixtures/kalkulator_cases.json` |

Setelah commit ke `main`, workflow **Test Kalkulator** jalan (tes paritas, tanpa
secret). Cek juga URL CDN-nya sudah 200:
`https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js`.
Bila nama repo dipilih lain (mis. `kalkulator-silicagel`), ubah konstanta
`SG_V23_SCRIPT_URL` di snippet WordPress agar cocok — tidak ada tempat lain yang
menyimpan URL itu.

## B. Ke WordPress

### B1. Mu-plugin (`public_html/wp-content/mu-plugins/`)

1. Ganti `github-schema-loader.php` dengan versi di folder ini.
2. Tambahkan `sg-performance.php` (baru).

Keduanya hanya PHP biasa tanpa dependensi; mu-plugin otomatis aktif.

### B2. Kalkulator — pilih SALAH SATU cara

#### Cara A (disarankan, tanpa setting WPCode): mu-plugin

1. Unggah `deploy/wordpress/wp-content/mu-plugins/sg-kalkulator.php` ke
   `public_html/wp-content/mu-plugins/sg-kalkulator.php` (cPanel > File Manager >
   Upload — folder yang sama dengan `github-schema-loader.php`). Isinya sama
   persis dengan `kalkulator-desiccanto-v2.5.0.php`, **termasuk** baris `<?php`
   di awal — biarkan apa adanya. Mu-plugin selalu dijalankan WordPress.
2. Buka WPCode > Code Snippets lalu **nonaktifkan** snippet kalkulator (ID 2711)
   supaya tidak ada dua salinan. (Bila lupa dinonaktifkan pun tidak fatal —
   semua fungsi dibungkus `function_exists` — tapi jangan dobel.)
3. Halaman tidak perlu blok/shortcode apa pun; filter `the_content`
   (`sg_v23_auto_insert`) menyisipkan kalkulator sebelum heading FAQ di slug
   `kalkulator-silica-gel-dan-desiccant`.
4. LiteSpeed > Toolbox > Purge All, lalu uji halaman (langkah 4 di bawah).

#### Cara C (tanpa PHP): blok HTML Kustom / WPCode HTML Snippet

1. Ambil `deploy/wordpress/wpcode/kalkulator-static.html` (bisa di-copy dari halaman
   preview, tab `kalkulator-static.html`).
2. Di editor halaman kalkulator: tambahkan blok **HTML Kustom** (ketik `/html`)
   tepat sebelum heading FAQ, lalu tempel seluruh isinya. Selesai — tanpa WPCode,
   tanpa mu-plugin. Atau di WPCode: Add Snippet → Code Type **HTML Snippet** →
   tempel → Insert Method **Auto Insert** dengan lokasi khusus halaman
   "Kalkulator" (jangan Site Wide), atau mode **Shortcode** lalu pasang blok
   Shortcode `[wpcode id="ID"]` di halaman.
3. Jangan campur dengan Cara A/B (nonaktifkan snippet 2711 & hapus sg-kalkulator.php
   bila ada). LiteSpeed → Toolbox → Purge All.
4. Semua hitungan tetap di browser lewat `sg-kalkulator.js` (jsDelivr). Bedanya
   dengan versi PHP: tidak ada fallback POST PHP bila JS gagal dimuat. File ini
   dihasilkan `scripts/build_static_kalkulator.py` — jalankan ulang bila markup
   atau data kalkulator berubah.
5. **Update kalkulator live (HTML statis):** setiap kali PHP/JS berubah, unggah
   `sg-kalkulator.js` baru ke repo GitHub `kalkulator` + purge jsDelivr, lalu
   salin `kalkulator-static.html` baru dan **ganti seluruh isi** blok HTML Kustom
   (jangan hanya menambah sebagian). Terakhir LiteSpeed → Toolbox → Purge All.

#### Cara B (alternatif): WPCode

1. Buka WPCode > Code Snippets, cari snippet kalkulator lama
   (`[kalkulator_desiccanto_v23]`, v2.3.3), lalu ganti isinya dengan file
   `wordpress/wpcode/kalkulator-desiccanto-v2.5.0-wpcode.txt` (isi snippet
   TANPA baris `<?php`; file `.php` di folder yang sama adalah versi utuh untuk
   arsip). Simpan & pastikan snippet tetap aktif.
   **Penting — Insert Method:** pilih **Auto Insert** (lokasi *Frontend Only*
   atau *Site Wide*), **bukan** *Shortcode*. Snippet ini hanya mendaftarkan
   shortcode lewat `add_shortcode()` dan tidak meng-echo apa pun; pada mode
   *Shortcode*, WPCode baru menjalankannya saat shortcode miliknya sendiri
   (`[wpcode id="..."]`) dirender, jadi `[kalkulator_desiccanto_v23]` tidak
   pernah terdaftar dan kalkulator tidak muncul. Kosongkan juga field
   *Shortcode Attributes* (jangan isi nama shortcode di situ). Di halaman lain
   snippet Auto Insert tidak menampilkan apa-apa; JS baru di-enqueue di dalam
   callback shortcode.
2. Pasang kalkulator di halaman <https://silicagel.id/kalkulator-silica-gel-dan-desiccant/>
   — pilih **salah satu**:
   - **Tanpa shortcode (disarankan, cocok dengan Auto Insert):** kosongkan saja
     bagian tengah halaman (hapus blok lama). Snippet menyisipkan kalkulator
     sendiri lewat filter `the_content` (`sg_v23_auto_insert`) tepat sebelum
     heading FAQ, hanya di halaman dengan slug `SG_V23_AUTO_PAGE`
     (`kalkulator-silica-gel-dan-desiccant`) pada loop utama. Tidak dobel:
     bila konten sudah memuat `sg23-calculator` (mis. dari shortcode), filter
     tidak menambah apa pun, dan render kedua dalam satu request mengembalikan
     string kosong.
   - **Dengan shortcode:** blok Shortcode berisi `[kalkulator_desiccanto_v23]`
     — **bukan** `[wpcode id="2711" ...]`. Shortcode WPCode hanya menjalankan
     isi snippet; snippet ini tidak mencetak apa pun (hanya mendaftarkan
     fungsi/shortcode), jadi halaman jadi kosong. Itu yang terjadi bila di
     halaman tertempel shortcode dari tombol Copy di layar WPCode.
   Jangan pernah memasang shortcode WPCode dan shortcode kalkulator sekaligus.
   Halaman live (dicek 18 Des 10:45 WIB): blok `masterdry-calculator` dan teks
   `[wpcode ...]` sudah terhapus, tetapi HTML halaman masih bersih total dari
   `sg23-*` / `data-sg23-data` / script jsDelivr — artinya snippet WPCode 2711
   belum/tidak tereksekusi (khas mode *Shortcode* tanpa shortcode di halaman).
   Gunakan Cara A (mu-plugin) atau pastikan setelan WPCode di Cara B benar.
3. Tidak ada file JS yang perlu diunggah ke WordPress: skrip diambil dari CDN
   GitHub (repo `kalkulator`, langkah A2). Pastikan langkah A2 sudah di-commit
   ke `main` sebelum halaman diuji. Tidak perlu deploy ke Hostinger.
4. Uji di halaman: (a) hasil contoh muncul saat halaman dibuka, (b) ubah Jumlah
   Kemasan lalu klik **Hitung Kebutuhan** -> angka berubah tanpa reload, (c) klik
   **MasterDry** -> panel berubah ke Detail Kontainer dan hasilnya dalam Kg,
   (d) isi Volume Barang >= Volume Ruang Kosong -> muncul pesan error.
   Lihat view-source: ada `<script type="application/json" data-sg23-data>` dan
   `<script ... src="https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js" data-no-defer="1">`
   (tag script membawa `data-no-defer="1"` supaya LiteSpeed Delay JS tidak
   menundanya sampai interaksi pertama; tetap `defer` sehingga tidak render-blocking).

## C. Setelah keduanya selesai

1. Login admin WordPress, buka `https://silicagel.id/?refresh_github=1`
   (memaksa ambil `schemas.json` terbaru; tanpa ini cache 4 jam).
2. Purge LiteSpeed Cache (LiteSpeed Cache > Toolbox > Purge All) — halaman lama
   termasuk `/llms.txt` versi 9 Des masih tersimpan di cache.
3. Cek view-source:
   - `/` -> ada `rel="preload" as="image" ... fetchpriority="high"` untuk banner,
     `Organization.logo` = `.../2026/12/140x140-silicagel-id.webp`, tanpa BreadcrumbList.
   - `/silica-gel-white/` -> `TechArticle`, TIDAK ada `Product`.
   - `/price-list-products/` -> 7 node `Product` (bukan `ItemList`).
   - Hanya SATU blok `<script type="application/ld+json">`.
   - `https://silicagel.id/llms.txt` -> 65 entri (bukan 51).

## D. Catatan performa (dari pengukuran 17 Des)

- HTML beranda 144 KB (32 KB terkompresi), `<head>` 65 KB dengan 53 KB CSS
  inline. Gambar LCP (banner 1024x1024, 59 KB; 768w = 31 KB, 650w = 23 KB)
  baru ditemukan di 56% HTML -> preload di `sg-performance.php` membantu LCP.
- GTM, AdSense, Ahrefs, Sign in with Google sudah diubah LiteSpeed menjadi
  `type="litespeed/javascript"` (deferred), jadi bukan render-blocking lagi.
- TTFB normal 0,12–0,31 dtk, tetapi sempat 9–12 dtk saat cache halaman meleset
  (LiteSpeed regenerate + mu-plugin lama menunggu fetch GitHub sampai 15 dtk).
  Versi mu-plugin baru melayani cache lama dan menjadwalkan refresh via cron.
- `x-hcdn-cache-status: MISS` BUKAN kerusakan: edge HCDN (mis. `kul-edge4/5/6`)
  menyimpan cache HTML dan aset sendiri-sendiri, jadi permintaan pertama ke
  tiap edge selalu MISS lalu berikutnya HIT (`age: 0-2`, `x-litespeed-cache: hit`).
  Yang membuat MISS berulang: purge LiteSpeed (origin `miss`, upstream 0,2 dtk),
  URL dengan query unik (`?utm_source=...`), dan cookie login (`BYPASS`).
  Perbaikannya: jangan purge tanpa perlu, pakai URL bersih, dan panaskan cache
  lewat `warm_cache.py` (sudah jadi langkah workflow setelah commit).
- Sejak Kalkulator v2.4.0 (kini v2.5.0): beban hitung pindah ke browser pengunjung sehingga submit
  tidak lagi me-render ulang halaman di Hostinger (sebelumnya POST + LiteSpeed
  miss + render PHP berat; halaman kalkulator sempat 14,9 dtk saat cache miss).
  HTML + CSS (±20 KB) tetap di WordPress, JS ±21 KB (gzip ±7 KB) dari jsDelivr.
  Catatan: branch `@main` di jsDelivr di-cache sampai ±12 jam. Setelah
  memperbarui `sg-kalkulator.js`, picu purge di
  `https://purge.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js`
  dan naikkan `SG_V23_VERSION` di snippet; atau buat tag (mis. `v2.4.1`) lalu
  pakai `@v2.4.1` di `SG_V23_SCRIPT_URL` supaya cache-nya permanen.
  Bila jsDelivr gagal dimuat, submit form otomatis jatuh ke perhitungan PHP
  (fallback) — hasilnya sama.
- `/llms.txt` & `/llms-full.txt` berstatus `x-hcdn-cache-status: DYNAMIC` (tidak
  di-cache HCDN karena dikeluarkan PHP di hook `init`), jadi selalu diteruskan
  ke origin; ini wajar untuk file kecil. Saat dicek, isi cache-nya masih versi
  9 Des (51 entri) — setelah mu-plugin baru aktif dan `?refresh_github=1`,
  pastikan isinya sudah 65 entri.
- Jika Lighthouse di GitHub Actions gagal dengan HTTP 403 (bot protection HCDN
  memblokir IP datacenter), allowlist IP GitHub Actions di Hostinger atau
  gunakan PageSpeed Insights API dengan API key.
- Setelah `schemas.json` baru tayang, mu-plugin menghapus 4 item `ItemList` lama;
  bila masih ada `ld+json` lain (mis. dari WPCode di `/price-list-products/`),
  matikan snippet tersebut.
