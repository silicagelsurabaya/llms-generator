// Server pratinjau: menampilkan file repo kalkulator + snippet WPCode dengan tombol Copy.
// Jalankan: bun run preview/kalkulator-files/server.js  (port dari $PORT, default 3000)
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.resolve(import.meta.dir, "..", "..");
const DEPLOY = path.join(ROOT, "deploy");

// Daftar putih: kunci URL -> path relatif terhadap folder deploy/. Hanya file ini yang boleh dibaca.
const FILES = {
  "sg-kalkulator.js": "kalkulator-repo/sg-kalkulator.js",
  "README.md": "kalkulator-repo/README.md",
  ".gitignore": "kalkulator-repo/.gitignore",
  "tests/test_kalkulator_parity.py": "kalkulator-repo/tests/test_kalkulator_parity.py",
  "tests/kalkulator_parity_harness.mjs": "kalkulator-repo/tests/kalkulator_parity_harness.mjs",
  "tests/fixtures/kalkulator_cases.json": "kalkulator-repo/tests/fixtures/kalkulator_cases.json",
  ".github/workflows/test.yml": "kalkulator-repo/.github/workflows/test.yml",
  "kalkulator-desiccanto-v2.5.0-wpcode.txt": "wordpress/wpcode/kalkulator-desiccanto-v2.5.0-wpcode.txt",
  "sg-kalkulator.php": "wordpress/wp-content/mu-plugins/sg-kalkulator.php",
  "kalkulator-static.html": "wordpress/wpcode/kalkulator-static.html",
};
const PORT = Number(process.env.PORT || 3000);
const htmlPath = path.join(import.meta.dir, "index.html");

const server = Bun.serve({
  hostname: "0.0.0.0",
  port: PORT,
  async fetch(req) {
    const url = new URL(req.url);
    if (url.pathname === "/api/file") {
      const name = url.searchParams.get("path") || "";
      const rel = Object.prototype.hasOwnProperty.call(FILES, name) ? FILES[name] : null;
      if (!rel) return new Response("not allowed", { status: 404 });
      const body = fs.readFileSync(path.join(DEPLOY, rel));
      return new Response(body, {
        headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
      });
    }
    if (url.pathname === "/assets/sg-kalkulator.js") {
      // Hanya untuk pratinjau: salinan lokal file yang sama dengan yang ada di jsDelivr.
      const js = fs.readFileSync(path.join(DEPLOY, "kalkulator-repo", "sg-kalkulator.js"));
      return new Response(js, { headers: { "content-type": "application/javascript; charset=utf-8", "cache-control": "no-store" } });
    }
    if (url.pathname === "/cek-live") {
      // Debug lokal: ambil HTML live halaman kalkulator, lalu arahkan script jsDelivr ke salinan lokal
      // (Chromium pratinjau memblokir request eksternal) supaya bisa diuji di browser.
      const r = await fetch("https://silicagel.id/kalkulator-silica-gel-dan-desiccant/?cb=" + Date.now(), {
        headers: { "user-agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/131.0 Safari/537.36" },
      });
      if (!r.ok) return new Response("live fetch gagal: HTTP " + r.status, { status: 502 });
      let html = await r.text();
      html = html.replace(/https:\/\/cdn\.jsdelivr\.net\/gh\/silicagelsurabaya\/kalkulator@main\/sg-kalkulator\.js/g, "/assets/sg-kalkulator.js");
      return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
    }
    if (url.pathname === "/demo-html") {
      // Demo: kalkulator-static.html ditempel di tengah halaman (seperti blok HTML Kustom).
      // Pratinjau ini memblokir request eksternal, jadi untuk demo saja script jsDelivr
      // dialihkan ke salinan lokal (isi sama dengan calculator/sg-kalkulator.js).
      const calc = fs.readFileSync(path.join(DEPLOY, FILES["kalkulator-static.html"]), "utf8")
        .replace(/https:\/\/cdn\.jsdelivr\.net\/gh\/silicagelsurabaya\/kalkulator@main\/sg-kalkulator\.js/g, "/assets/sg-kalkulator.js");
      const demo = `<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Demo kalkulator HTML statis (tanpa PHP)</title>
<style>body{margin:0;background:#f4f7fb;color:#112954;font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:24px 16px 56px}.wrap h2{font-size:24px;margin:28px 0 10px}.note{background:#fff;border:1px solid #d5e2f0;border-radius:10px;padding:10px 14px;font-size:14px}</style>
</head><body><div class="wrap">
<p class="note">Simulasi halaman WordPress: konten artikel, lalu kalkulator statis (tanpa PHP), lalu FAQ.</p>
<h2>Kalkulator Silica Gel dan Desiccant</h2>
<p>Isi paragraf sebelum kalkulator. Semua hitungan berjalan di browser memakai sg-kalkulator.js dari CDN jsDelivr.</p>
${calc}
<h2>Pertanyaan Umum (FAQ Singkat)</h2>
<p>Paragraf setelah kalkulator.</p>
</div></body></html>`;
      return new Response(demo, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
    }
    if (url.pathname === "/" || url.pathname === "/index.html") {
      return new Response(Bun.file(htmlPath), { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
    }
    return new Response("not found", { status: 404 });
  },
});
console.log("kalkulator files preview on :" + server.port + " (" + Object.keys(FILES).length + " file)");
