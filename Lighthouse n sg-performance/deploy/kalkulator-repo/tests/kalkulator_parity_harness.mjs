// Harness paritas JS vs PHP untuk kalkulator (dipanggil tests/test_kalkulator_parity.py).
// Pemakaian: node|bun tests/kalkulator_parity_harness.mjs <tests/fixtures/kalkulator_cases.json>
// Keluaran: JSON { total, failures: [string] } ke stdout; exit 1 bila ada selisih.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const fixturePath = process.argv[2] || path.join(here, 'fixtures', 'kalkulator_cases.json');
// Lokasi sg-kalkulator.js: di repo llms-generator ada di calculator/, di repo
// kalkulator ada di root. Arg ke-3 (opsional) menimpa lokasi ini.
const calcCandidates = [
  path.join(here, '..', 'calculator', 'sg-kalkulator.js'),
  path.join(here, '..', 'sg-kalkulator.js'),
];
const calcPath = process.argv[3] || calcCandidates.find((p) => fs.existsSync(p)) || calcCandidates[0];

await import(pathToFileURL(calcPath).href);
const { calculate, resultHtml, fmt, absHumidity } = globalThis.SG23Calc || {};
const fixture = JSON.parse(fs.readFileSync(fixturePath, 'utf8'));
const failures = [];
let total = 0;

function cmp(pathName, js, php) {
  if (typeof js === 'number' && typeof php === 'number') {
    if (!(Math.abs(js - php) <= 1e-9 * Math.max(1, Math.abs(php)))) failures.push(`${pathName}: JS=${js} PHP=${php}`);
    return;
  }
  if (js === null || php === null || typeof js !== 'object' || typeof php !== 'object') {
    if (js !== php) failures.push(`${pathName}: JS=${JSON.stringify(js)} PHP=${JSON.stringify(php)}`);
    return;
  }
  const keys = new Set([...Object.keys(js), ...Object.keys(php)]);
  for (const k of keys) cmp(`${pathName}.${k}`, js[k], php[k]);
}

if (typeof globalThis.SG23Calc !== 'object') {
  failures.push('window.SG23Calc tidak terdefinisi setelah file JS dimuat');
} else {
  for (const [name, post] of Object.entries(fixture.cases)) {
    total++;
    const expected = fixture.expected[name];
    const gotCalc = calculate(post, fixture.data);
    cmp(`${name}.calc`, gotCalc, expected.calc);
    const gotHtml = resultHtml(gotCalc, false);
    if (gotHtml !== expected.html) failures.push(`${name}.html: HTML hasil berbeda dari PHP (JS ${gotHtml.length} B, PHP ${expected.html.length} B)`);
  }
  total++;
  const example = resultHtml(calculate(fixture.example.input, fixture.data), true);
  if (example !== fixture.example.html) failures.push('example.html: contoh hasil awal berbeda dari PHP');
  // Cek format angka & kelembapan absolut (sama dengan number_format PHP id-ID).
  if (fmt(60812.16, 2) !== '60.812,16') failures.push('fmt(60812.16, 2) = ' + fmt(60812.16, 2));
  if (fmt(1234.5, 0) !== '1.235') failures.push('fmt(1234.5, 0) = ' + fmt(1234.5, 0));
  if (Math.abs(absHumidity(25, 60) - 13.812818222138883) > 1e-9) failures.push('absHumidity(25, 60) berbeda');
}

process.stdout.write(JSON.stringify({ total, failures }));
process.exit(failures.length ? 1 : 0);
