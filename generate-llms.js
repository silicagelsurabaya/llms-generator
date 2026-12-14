import fs from "fs";
import cheerio from "cheerio";

const BASE = "https://silicagel.id";

function fallbackDescription() {
  return "Informasi singkat mengenai silica gel, desiccant, dan solusi pengendalian kelembapan.";
}

async function fetchPage(url) {
  try {
    const res = await fetch(url);
    const html = await res.text();
    const $ = cheerio.load(html);

    const title = $("title").text().trim();
    let heading =
      $("h1").first().text().trim() ||
      $("h2").first().text().trim() ||
      title;

    const desc =
      $('meta[name="description"]').attr("content") ||
      fallbackDescription();

    return { url, title, heading, desc };
  } catch (err) {
    return {
      url,
      title: "Halaman",
      heading: "Halaman",
      desc: fallbackDescription()
    };
  }
}

async function main() {
  const pages = [
    BASE,
    `${BASE}/produk`,
    `${BASE}/tentang-kami`,
    `${BASE}/kontak`,
    `${BASE}/blog`
  ];

  let output = `# llms-full.txt
Generated at: ${new Date().toISOString()}
Website: SILICAGEL.ID

Ringkasan otomatis seluruh halaman situs.

---
`;

  for (const url of pages) {
    const data = await fetchPage(url);

    output += `## ${data.heading}
URL: ${url}

Deskripsi singkat: ${data.desc}

Judul fallback (title): ${data.title}

---
`;
  }

  fs.writeFileSync("llms-full.txt", output.trim());
  console.log("✔ llms-full.txt generated successfully.");
}

main();
