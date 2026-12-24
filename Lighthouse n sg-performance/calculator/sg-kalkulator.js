/*!
 * SG Kalkulator Desiccanto & MasterDry — logika client-side (v2.5.0)
 * v2.5.0: tab Silica Gel — input Volume Barang/Komoditi (liter, per media),
 * Kelembapan Awal (%), Kelembapan Diinginkan (%), Suhu (°C), Faktor Keamanan
 * (1,5x/2x/2,5x/3x, default 2x); subjudul "Detail Media & Barang/Komoditas",
 * label "Jumlah Media", "Material Media". Jumlah Media default 1. Harus sama
 * dengan kalkulator-desiccanto-v2.5.0.php.
 * Dipasang di WordPress lewat shortcode [kalkulator_desiccanto_v23] (snippet
 * kalkulator-desiccanto-v2.5.0.php). File ini di-host di repo GitHub terpisah
 * silicagelsurabaya/kalkulator (root repo) dan disajikan lewat CDN jsDelivr:
 * https://cdn.jsdelivr.net/gh/silicagelsurabaya/kalkulator@main/sg-kalkulator.js
 * Semua perhitungan berjalan di browser pengunjung; tidak ada POST ke WordPress,
 * jadi server Hostinger hanya melayani HTML yang sudah di-cache LiteSpeed.
 * Jangan menaruh API key atau data rahasia di file ini — isinya publik.
 *
 * Rumus, validasi, pesan error, dan HTML hasil harus identik dengan
 * sg_v23_calculate() / sg_v23_result_html() di PHP (dipakai sebagai fallback
 * bila JS gagal dimuat). Tes paritas: tests/test_kalkulator_parity.py.
 */
(function (global) {
  'use strict';

  var ICONS = {
    cube: '<path d="M12 3 4 7.5v9L12 21l8-4.5v-9L12 3Z"/><path d="M4 7.5 12 12l8-4.5M12 12v9"/>',
    ruler: '<path d="m3 17 14-14 4 4L7 21l-4-4Z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/>',
    drop: '<path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11Z"/><path d="M9.5 15a2.5 2.5 0 0 0 2.5 2.5"/>',
    target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5M3 17l9 5 9-5"/>',
    check: '<path d="m5 12 5 5 9-10"/>',
    shield: '<path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
    bulb: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3 11c.6.5 1 1.2 1 2h4c0-.8.4-1.5 1-2a6 6 0 0 0-3-11Z"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
    gauge: '<path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 14 4-5"/>',
    leaf: '<path d="M5 19c0-8 5-13 14-14 0 9-4 14-11 14H5Z"/><path d="M5 19c2-4 5-6 9-8"/>',
    chip: '<rect x="7" y="7" width="10" height="10" rx="1.5"/><path d="M4 10h3M4 14h3M17 10h3M17 14h3M10 4v3M14 4v3M10 17v3M14 17v3"/>'
  };

  var SACHET_SVG = '<svg class="sg23-sachet-svg" viewBox="0 0 88 106" fill="none" aria-hidden="true">'
    + '<rect x="14" y="8" width="60" height="90" rx="8" fill="#FFFFFF" stroke="#8EB8E5" stroke-width="2.2"/>'
    + '<path d="M14 20H74M14 86H74" stroke="#B7D4F2" stroke-width="1.6" stroke-dasharray="3 2"/>'
    + '<rect x="20" y="25" width="48" height="24" rx="4" fill="#EAF4FF"/>'
    + '<text x="44" y="35" text-anchor="middle" fill="#0B5EC2" font-size="8.5" font-weight="800" font-family="sans-serif">SILICA</text>'
    + '<text x="44" y="45" text-anchor="middle" fill="#0B5EC2" font-size="8.5" font-weight="800" font-family="sans-serif">GEL</text>'
    + '<circle cx="28" cy="61" r="3.4" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="38" cy="59" r="3.8" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="49" cy="61" r="3.4" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="59" cy="59" r="3.5" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="25" cy="71" r="3.6" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="35" cy="70" r="3.3" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="45" cy="72" r="3.7" fill="#EBF4FF" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="55" cy="70" r="3.4" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '<circle cx="64" cy="72" r="3.2" fill="#D5E7FA" stroke="#9EC2E8" stroke-width="1.1"/>'
    + '</svg>';

  var SHIP_SVG = '<svg class="sg23-ship-svg" viewBox="0 0 120 76" fill="none" aria-hidden="true">'
    + '<rect x="0" y="0" width="120" height="76" rx="10" fill="#DCECFB"/>'
    + '<path d="M0 49C22 45 42 53 60 49C78 45 98 53 120 49V76H0V49Z" fill="#7AB3E6"/>'
    + '<path d="M0 55C25 51 45 59 65 55C85 51 103 58 120 55V76H0V55Z" fill="#3B87CE"/>'
    + '<rect x="26" y="25" width="14" height="14" rx="2" fill="#3A89D4"/>'
    + '<rect x="42" y="25" width="14" height="14" rx="2" fill="#E56B52"/>'
    + '<rect x="58" y="25" width="14" height="14" rx="2" fill="#2CA37B"/>'
    + '<rect x="34" y="13" width="14" height="11" rx="2" fill="#F2B830"/>'
    + '<rect x="50" y="13" width="14" height="11" rx="2" fill="#4D9BE6"/>'
    + '<rect x="76" y="16" width="16" height="23" rx="2" fill="#FFFFFF" stroke="#9CBCE0" stroke-width="1.5"/>'
    + '<rect x="80" y="10" width="6" height="6" rx="1" fill="#D9534F"/>'
    + '<path d="M14 39H104L94 52H22L14 39Z" fill="#173A63"/>'
    + '</svg>';

  function icon(name, cls) {
    var p = ICONS[name];
    if (!p) return '';
    var c = ('sg23-ico ' + (cls || '')).trim();
    return '<svg class="' + escAttr(c) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
      + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + p + '</svg>';
  }

  function escHtml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#039;');
  }
  function escAttr(s) { return escHtml(s); }

  var nfCache = {};
  /** Mirip number_format($value, $decimals, ',', '.') di PHP. */
  function fmt(value, decimals) {
    var d = Math.max(0, Math.min(20, parseInt(decimals, 10) || 0));
    var v = Number(value);
    if (!isFinite(v)) v = 0;
    if (!nfCache[d]) {
      nfCache[d] = new Intl.NumberFormat('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: true });
    }
    return nfCache[d].format(v);
  }

  /** Angka 1 desimal tanpa nol berlebih: 25 -> '25', 30.5 -> '30,5'. Cermin sg_v23_fmt_auto(). */
  function fmtAuto(value) {
    return fmt(value, 1).replace(/,0$/, '');
  }

  function absHumidity(tempC, rh) {
    var es = 6.112 * Math.exp((17.67 * tempC) / (tempC + 243.5));
    var e = es * (rh / 100);
    return (e * 216.7) / (tempC + 273.15);
  }

  function readText(input, key, def) {
    var v = input[key];
    if (v === undefined || v === null) return def;
    return String(v).replace(/<[^>]*>/g, '').trim();
  }

  function isNumeric(raw) {
    if (raw === '' || raw === null || raw === undefined) return false;
    return isFinite(Number(raw));
  }

  function readNumber(input, key, def) {
    var v = input[key];
    if (v === undefined || v === null) return Number(def);
    var raw = String(v).replace(/<[^>]*>/g, '').trim();
    if (raw === '' || !isNumeric(raw)) return Number(def);
    var n = Number(raw);
    return isFinite(n) ? n : Number(def);
  }

  var CATEGORY_FACTORS = { 'hasil-bumi': 2.5, 'non-logam': 1.5, 'industri': 1.0 };

  /** Cermin sg_v23_calculate(). input = objek nilai form, data = {commodities, materials}. */
  function calculate(input, data) {
    input = input || {};
    data = data || {};
    var commodities = data.commodities || {};
    var materials = data.materials || {};

    var product = readText(input, 'sg23_product', 'silica');
    if (product !== 'silica' && product !== 'desiccant') product = 'silica';

    var commodityKey = readText(input, 'sg23_commodity', 'beras');
    if (!Object.prototype.hasOwnProperty.call(commodities, commodityKey)) commodityKey = 'beras';
    var commodity = commodities[commodityKey] || { label: 'Beras', category: 'hasil-bumi' };
    var commodityFactor = Object.prototype.hasOwnProperty.call(CATEGORY_FACTORS, commodity.category)
      ? CATEGORY_FACTORS[commodity.category] : 1.0;

    if (product === 'silica') {
      var method = readText(input, 'sg23_method', 'dimension');
      if (method !== 'dimension' && method !== 'volume') method = 'dimension';

      var quantity = readNumber(input, 'sg23_quantity', 1);
      var duration = readNumber(input, 'sg23_duration', 30);
      if (quantity < 1 || quantity > 100000 || Math.floor(quantity) !== quantity) {
        return { error: 'Jumlah media harus berupa bilangan bulat antara 1–100.000 unit.' };
      }
      if (duration < 1 || duration > 3650 || Math.floor(duration) !== duration) {
        return { error: 'Durasi penyimpanan harus berupa bilangan bulat antara 1–3.650 hari.' };
      }

      var length = null, width = null, height = null;
      var volumePerPackage, surfacePerPackage;
      if (method === 'dimension') {
        length = readNumber(input, 'sg23_length', 30);
        width = readNumber(input, 'sg23_width', 20);
        height = readNumber(input, 'sg23_height', 15);
        if (length <= 0 || width <= 0 || height <= 0 || length > 2000 || width > 2000 || height > 2000) {
          return { error: 'Panjang, lebar, dan tinggi harus lebih dari 0 cm dan maksimal 2.000 cm.' };
        }
        volumePerPackage = (length * width * height) / 1000; // liter
        surfacePerPackage = 2 * (length * width + length * height + width * height) / 10000; // m²
      } else {
        volumePerPackage = readNumber(input, 'sg23_volume', 9); // liter
        if (volumePerPackage <= 0 || volumePerPackage > 1000000) {
          return { error: 'Volume ruang kosong media harus lebih dari 0 liter dan maksimal 1.000.000 liter.' };
        }
        var volumeM3 = volumePerPackage / 1000;
        surfacePerPackage = 6 * Math.pow(volumeM3, 2 / 3);
      }

      // Volume Barang/Komoditi per media (liter). Pengguna mengisi total volume
      // barang per media; tidak ada kolom jumlah barang.
      var cargoVolumePerPackage = readNumber(input, 'sg23_cargo_volume', 0);
      if (cargoVolumePerPackage < 0) {
        return { error: 'Volume barang/komoditi tidak boleh bernilai negatif.' };
      }
      if (cargoVolumePerPackage >= volumePerPackage) {
        return { error: 'Volume barang/komoditi harus lebih kecil dari volume ruang kosong media (' + fmt(volumePerPackage, 2) + ' liter).' };
      }

      // Headspace per media = Volume Ruang Kosong per media - volume barang per media
      var headspacePerPackageL = volumePerPackage - cargoVolumePerPackage;

      var materialKey = readText(input, 'sg23_material', 'plastic-standard');
      if (!Object.prototype.hasOwnProperty.call(materials, materialKey)) materialKey = 'plastic-standard';
      var material = materials[materialKey] || { label: 'Plastik Standar', wvtr: 5.0 };

      var totalVolumeL = volumePerPackage * quantity;
      var totalCargoL = cargoVolumePerPackage * quantity;
      var totalHeadspaceL = headspacePerPackageL * quantity;
      var totalSurfaceM2 = surfacePerPackage * quantity;

      // Suhu ruang, kelembapan awal, & kelembapan diinginkan diisi pengguna
      // (default 25 °C, 60% RH awal, 40% RH target).
      var temp = readNumber(input, 'sg23_temp', 25);
      if (temp < -20 || temp > 60) {
        return { error: 'Suhu harus antara -20 dan 60 °C.' };
      }
      var ambientRh = readNumber(input, 'sg23_ambient_rh', 60);
      if (ambientRh < 1 || ambientRh > 99) {
        return { error: 'Kelembapan awal harus antara 1% dan 99%.' };
      }
      var targetRh = readNumber(input, 'sg23_target_rh', 40);
      if (targetRh < 1 || targetRh > 99) {
        return { error: 'Kelembapan yang diinginkan harus antara 1% dan 99%.' };
      }
      if (ambientRh <= targetRh) {
        return { error: 'Kelembapan awal harus lebih besar dari kelembapan yang diinginkan.' };
      }
      // Faktor keamanan: hanya 1,5x / 2x / 2,5x / 3x; nilai lain kembali ke default 2x.
      var safetyFactor = readNumber(input, 'sg23_safety_factor', 2);
      if ([1.5, 2, 2.5, 3].indexOf(safetyFactor) === -1) safetyFactor = 2;
      var adsorptionCapacity = 0.25;
      var ahAmbient = absHumidity(temp, ambientRh);
      var ahTarget = absHumidity(temp, targetRh);

      var initialMoistureG = Math.max(0, (ahAmbient - ahTarget) * (totalHeadspaceL / 1000));
      var ingressMoistureG = material.wvtr * totalSurfaceM2 * duration;
      var totalMoistureG = (initialMoistureG + ingressMoistureG) * commodityFactor;

      var silicaRequiredG = (totalMoistureG / adsorptionCapacity) * safetyFactor;
      var sachetSizeG = silicaRequiredG < 50 ? 10 : 50;
      var sachetCount = Math.ceil(silicaRequiredG / sachetSizeG);

      return {
        type: 'silica',
        commodity_label: commodity.label,
        category: commodity.category,
        commodity_factor: commodityFactor,
        method: method,
        length: length,
        width: width,
        height: height,
        volume_per_package: volumePerPackage,
        cargo_volume_per_package: cargoVolumePerPackage,
        headspace_per_package_l: headspacePerPackageL,
        total_volume_l: totalVolumeL,
        total_cargo_l: totalCargoL,
        total_headspace_l: totalHeadspaceL,
        surface_per_package: surfacePerPackage,
        total_surface_m2: totalSurfaceM2,
        quantity: quantity,
        duration: duration,
        material_label: material.label,
        wvtr: material.wvtr,
        temp: temp,
        ambient_rh: ambientRh,
        target_rh: targetRh,
        ah_ambient: ahAmbient,
        ah_target: ahTarget,
        initial_moisture_g: initialMoistureG,
        ingress_moisture_g: ingressMoistureG,
        total_moisture_g: totalMoistureG,
        adsorption_capacity: adsorptionCapacity,
        safety_factor: safetyFactor,
        silica_required_g: silicaRequiredG,
        sachet_size_g: sachetSizeG,
        sachet_count: sachetCount
      };
    }

    // MASTERDRY / Container Desiccant
    var allowedCapacities = [33, 67, 76];
    var containerCapacity = readNumber(input, 'sg23_container_capacity', 33);
    if (allowedCapacities.indexOf(Math.trunc(containerCapacity)) === -1) containerCapacity = 33;
    var cargoCbm = readNumber(input, 'sg23_cargo_cbm', 20);
    var containerCount = readNumber(input, 'sg23_container_count', 1);
    duration = readNumber(input, 'sg23_container_duration', 30);

    if (cargoCbm < 0 || cargoCbm >= containerCapacity) {
      return { error: 'Volume barang/komoditi harus ≥ 0 dan lebih kecil dari kapasitas ruang kontainer (' + fmt(containerCapacity, 0) + ' CBM).' };
    }
    if (containerCount < 1 || containerCount > 1000 || Math.floor(containerCount) !== containerCount) {
      return { error: 'Jumlah kontainer harus berupa bilangan bulat antara 1–1.000 unit.' };
    }
    if (duration < 1 || duration > 3650 || Math.floor(duration) !== duration) {
      return { error: 'Durasi perjalanan harus berupa bilangan bulat antara 1–3.650 hari.' };
    }

    var headspacePerContainer = containerCapacity - cargoCbm;
    var totalHeadspaceCbm = headspacePerContainer * containerCount;

    var dTemp = 32, dAmbientRh = 85, dTargetRh = 40, dSafetyFactor = 2.0, baseRate = 500;
    var dAhAmbient = absHumidity(dTemp, dAmbientRh);
    var dAhTarget = absHumidity(dTemp, dTargetRh);

    var dInitial = Math.max(0, (dAhAmbient - dAhTarget) * totalHeadspaceCbm * commodityFactor);
    var durationFactor = duration / 30;
    var dIngress = baseRate * totalHeadspaceCbm * durationFactor;
    var dTotal = dInitial + dIngress;
    var desiccantRequiredG = dTotal * dSafetyFactor;
    var unitWeightG = 2000;
    var unitCount = Math.ceil(desiccantRequiredG / unitWeightG);

    return {
      type: 'desiccant',
      commodity_label: commodity.label,
      category: commodity.category,
      commodity_factor: commodityFactor,
      container_capacity: containerCapacity,
      cargo_cbm: cargoCbm,
      container_count: containerCount,
      headspace_per_container: headspacePerContainer,
      total_headspace_cbm: totalHeadspaceCbm,
      duration: duration,
      temp: dTemp,
      ambient_rh: dAmbientRh,
      target_rh: dTargetRh,
      ah_ambient: dAhAmbient,
      ah_target: dAhTarget,
      base_rate: baseRate,
      initial_moisture_g: dInitial,
      ingress_moisture_g: dIngress,
      total_moisture_g: dTotal,
      safety_factor: dSafetyFactor,
      desiccant_required_g: desiccantRequiredG,
      unit_weight_g: unitWeightG,
      unit_count: unitCount
    };
  }

  /** Cermin sg_v23_result_html(). */
  function resultHtml(data, isExample) {
    if (data && data.error) {
      return '<div class="sg23-error" role="alert"><strong>Periksa kembali data input.</strong><span>' + escHtml(data.error) + '</span></div>';
    }

    var mainValue, unit, subline, details, title, noteText, heroVisual, cls;
    if (data.type === 'silica') {
      mainValue = fmt(data.silica_required_g, 0);
      unit = 'gram';
      subline = '(≈ ' + fmt(data.sachet_count, 0) + ' kantong @ ' + fmt(data.sachet_size_g, 0) + ' gram)';
      details = [
        ['cube', 'Volume Ruang Kosong', fmt(data.total_volume_l, 0) + ' L <span class="sg23-dim">(' + fmt(data.quantity, 0) + ' media · ' + fmt(data.total_volume_l * 1000, 0) + ' cm³)</span>'],
        ['ruler', 'Volume Barang/Komoditi', fmt(data.total_cargo_l, 2) + ' L'],
        ['drop', 'Volume Headspace', fmt(data.total_headspace_l, 2) + ' L <span class="sg23-dim">(' + fmt(data.total_headspace_l / 1000, 3) + ' m³)</span>'],
        ['layers', 'Total Luas Permukaan', fmt(data.total_surface_m2 * 10000, 0) + ' cm²'],
        ['gauge', 'Kelembapan Awal / Target', fmtAuto(data.ambient_rh) + '% → ' + fmtAuto(data.target_rh) + '% (' + fmtAuto(data.temp) + '°C)'],
        ['info', 'Jenis Barang/Komoditas', escHtml(data.commodity_label)],
        ['shield', 'Faktor Keamanan', fmt(data.safety_factor, 1) + 'x']
      ];
      title = 'Kebutuhan Silica Gel';
      noteText = 'Untuk hasil optimal, gunakan silica gel dengan kapasitas adsorpsi <strong>minimal ' + fmt(data.adsorption_capacity * 100, 0) + '%</strong> dari beratnya. Perhitungan kelembapan awal berbasis <strong>volume headspace</strong>.';
      heroVisual = SACHET_SVG;
      cls = 'sg23-result--silica';
    } else {
      mainValue = fmt(data.desiccant_required_g / 1000, 2);
      unit = 'Kg';
      subline = '(≈ ' + fmt(data.unit_count, 0) + ' unit MasterDry @ 2 Kg)';
      details = [
        ['cube', 'Volume Ruang Kosong', fmt(data.container_capacity * data.container_count, 0) + ' CBM <span class="sg23-dim">(' + fmt(data.container_capacity, 0) + ' CBM × ' + fmt(data.container_count, 0) + ')</span>'],
        ['ruler', 'Volume Barang/Komoditi', fmt(data.cargo_cbm * data.container_count, 2) + ' CBM'],
        ['drop', 'Volume Headspace', fmt(data.total_headspace_cbm, 2) + ' CBM'],
        ['gauge', 'Kelembapan Awal / Target', data.ambient_rh + '% → ' + data.target_rh + '% (' + data.temp + '°C)'],
        ['info', 'Jenis Barang/Komoditas', escHtml(data.commodity_label)],
        ['shield', 'Faktor Keamanan', fmt(data.safety_factor, 1) + 'x']
      ];
      title = 'Kebutuhan Container Desiccant';
      noteText = 'Estimasi awal pemasangan: <strong>' + fmt(data.unit_count, 0) + ' unit MasterDry @ 2 Kg</strong>. Perhitungan berbasis <strong>volume headspace</strong> (kapasitas dikurangi volume muatan).';
      heroVisual = SHIP_SVG;
      cls = 'sg23-result--masterdry';
    }

    var html = '<section class="sg23-result-card ' + escAttr(cls) + '" id="sg23-result" aria-live="polite">';
    html += '<div class="sg23-result-heading"><span class="sg23-check" aria-hidden="true">' + icon('check') + '</span><h3>' + (isExample ? 'Contoh Hasil Perhitungan' : 'Hasil Perhitungan') + '</h3></div>';
    if (isExample) {
      html += '<p class="sg23-example-tag">Data default ditampilkan sebagai contoh. Ubah input lalu tekan <b>Hitung Kebutuhan</b>.</p>';
    }
    html += '<div class="sg23-result-hero">';
    html += '<div class="sg23-result-product-icon" aria-hidden="true">' + heroVisual + '</div>';
    html += '<div class="sg23-result-number"><span>' + escHtml(title) + '</span><strong>' + escHtml(mainValue) + ' <small>' + escHtml(unit) + '</small></strong><b>' + escHtml(subline) + '</b></div>';
    html += '</div>';
    html += '<div class="sg23-detail-card"><h4>' + icon('info', 'sg23-info-badge') + ' Rincian Perhitungan</h4><dl>';
    for (var i = 0; i < details.length; i++) {
      var row = details[i];
      html += '<div><dt>' + icon(row[0], 'sg23-row-ico') + '<span>' + escHtml(row[1]) + '</span></dt><dd>' + row[2] + '</dd></div>';
    }
    html += '</dl></div>';
    html += '<div class="sg23-note">' + icon('bulb', 'sg23-bulb') + '<div><strong>Catatan Penting</strong><p>' + noteText + '</p></div></div>';
    html += '</section>';
    return html;
  }

  global.SG23Calc = {
    calculate: calculate,
    resultHtml: resultHtml,
    fmt: fmt,
    absHumidity: absHumidity,
    ICONS: ICONS,
    SACHET_SVG: SACHET_SVG,
    SHIP_SVG: SHIP_SVG
  };

  // ===================== UI (browser saja) =====================
  if (typeof document === 'undefined') return;

  function init() {
    var roots = document.querySelectorAll('.sg23-calculator[data-sg23-root]');
    var root = roots.length ? roots[roots.length - 1] : null;
    if (!root || root.getAttribute('data-sg23-ready') === '1') return;

    var dataEl = document.querySelector('script[data-sg23-data]');
    var data = null;
    try { data = dataEl ? JSON.parse(dataEl.textContent) : null; } catch (e) { data = null; }
    if (!data || !data.commodities || !data.materials) return; // biarkan fallback PHP bekerja
    root.setAttribute('data-sg23-ready', '1');

    var productInput = root.querySelector('[data-sg23-product-input]');
    var silicaFields = root.querySelector('[data-sg23-silica-fields]');
    var masterFields = root.querySelector('[data-sg23-masterdry-fields]');
    var detailTitle = root.querySelector('[data-sg23-detail-title]');
    var categoryButtons = root.querySelectorAll('[data-sg23-category]');
    var commoditySelect = root.querySelector('[data-sg23-commodity]');
    var catIcons = { 'hasil-bumi': 'leaf', 'non-logam': 'cube', 'industri': 'chip' };

    function iconSvg(name) {
      var p = ICONS[name] || '';
      return '<svg class="sg23-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + p + '</svg>';
    }

    function filterCommodity(category) {
      if (!commoditySelect) return;
      var opts = commoditySelect.querySelectorAll('option');
      var firstMatch = null;
      Array.prototype.forEach.call(opts, function (opt) {
        var isMatch = opt.getAttribute('data-sg23-cat') === category;
        opt.hidden = !isMatch;
        opt.disabled = !isMatch;
        if (isMatch && !firstMatch) firstMatch = opt;
      });
      var current = commoditySelect.options[commoditySelect.selectedIndex];
      if (!current || current.disabled) {
        if (firstMatch) commoditySelect.value = firstMatch.value;
      }
      var wrap = commoditySelect.closest('.sg23-select-wrap');
      var leading = wrap ? wrap.querySelector('.sg23-select-leading') : null;
      if (leading) leading.innerHTML = iconSvg(catIcons[category] || 'leaf');
    }

    function selectCategory(category, chooseFirst) {
      categoryButtons.forEach(function (btn) {
        var active = btn.getAttribute('data-sg23-category') === category;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      filterCommodity(category);
      if (chooseFirst && commoditySelect) {
        var first = commoditySelect.querySelector('option[data-sg23-cat="' + category + '"]:not([disabled])');
        if (first) commoditySelect.value = first.value;
      }
    }

    function switchProduct(product) {
      if (product !== 'silica' && product !== 'desiccant') product = 'silica';
      if (productInput) productInput.value = product;
      root.querySelectorAll('[data-sg23-product]').forEach(function (btn) {
        var active = btn.getAttribute('data-sg23-product') === product;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      if (silicaFields) silicaFields.hidden = product !== 'silica';
      if (masterFields) masterFields.hidden = product !== 'desiccant';
      if (detailTitle) detailTitle.textContent = product === 'silica' ? 'Detail Media & Barang/Komoditas' : 'Detail Kontainer';
    }

    // Tandai kategori pada setiap option agar penyaringan bekerja.
    if (commoditySelect) {
      var groups = commoditySelect.querySelectorAll('optgroup[data-sg23-group]');
      Array.prototype.forEach.call(groups, function (group) {
        var cat = group.getAttribute('data-sg23-group');
        Array.prototype.forEach.call(group.querySelectorAll('option'), function (opt) {
          opt.setAttribute('data-sg23-cat', cat);
        });
      });
      var initial = commoditySelect.options[commoditySelect.selectedIndex];
      var initCat = (initial && initial.getAttribute('data-sg23-cat')) || 'hasil-bumi';
      selectCategory(initCat, false);
    }
    categoryButtons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        selectCategory(btn.getAttribute('data-sg23-category'), true);
      });
    });
    if (commoditySelect) {
      commoditySelect.addEventListener('change', function () {
        var opt = commoditySelect.options[commoditySelect.selectedIndex];
        if (opt && opt.getAttribute('data-sg23-cat')) selectCategory(opt.getAttribute('data-sg23-cat'), false);
      });
    }

    root.querySelectorAll('[data-sg23-product]').forEach(function (btn) {
      btn.addEventListener('click', function () { switchProduct(btn.getAttribute('data-sg23-product')); });
    });
    switchProduct((productInput && productInput.value) || 'silica');

    var dimsBox = root.querySelector('[data-sg23-dimensions]');
    var volBox = root.querySelector('[data-sg23-volume]');
    function syncMethod() {
      var checked = root.querySelector('input[name="sg23_method"]:checked');
      var isDimension = !checked || checked.value === 'dimension';
      if (dimsBox) dimsBox.hidden = !isDimension;
      if (volBox) volBox.hidden = isDimension;
    }
    root.querySelectorAll('input[name="sg23_method"]').forEach(function (radio) {
      radio.addEventListener('change', syncMethod);
    });
    syncMethod();

    var form = root.querySelector('[data-sg23-form]');
    var output = root.querySelector('.sg23-output-panel');

    function readInputs() {
      var input = {};
      root.querySelectorAll('input[name], select[name]').forEach(function (el) {
        if (el.type === 'radio' && !el.checked) return;
        input[el.name] = el.value;
      });
      return input;
    }

    function render(isExample) {
      if (!output) return;
      var res = calculate(readInputs(), data);
      output.innerHTML = resultHtml(res, isExample);
      root.classList.toggle('is-example', !!isExample);
      root.classList.toggle('has-result', !isExample);
    }

    if (form) {
      // Validasi & pesan error dipegang JS (sama dengan PHP); matikan bubble HTML5.
      form.noValidate = true;
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        render(false);
        var result = root.querySelector('#sg23-result');
        if (result && window.matchMedia && window.matchMedia('(max-width: 1100px)').matches) {
          window.requestAnimationFrame(function () {
            result.scrollIntoView({ behavior: 'smooth', block: 'start' });
          });
        }
      });
    }

    // Ganti contoh hasil dari server dengan hasil hitungan JS (identik) supaya
    // tampilan awal dan hasil submit memakai jalur kode yang sama.
    if (root.classList.contains('is-example')) render(true);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(typeof window !== 'undefined' ? window : globalThis);
