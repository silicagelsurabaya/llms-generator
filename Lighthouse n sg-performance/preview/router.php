<?php
/**
 * Harness pratinjau lokal (BUKAN bagian dari snippet WordPress).
 * Menyediakan shim fungsi WordPress secukupnya agar file snippet dapat
 * dirender lewat server PHP bawaan: php -S 0.0.0.0:$PORT -t preview preview/router.php
 */

define('ABSPATH', __DIR__ . '/');

function sanitize_text_field($s) {
    return is_scalar($s) ? trim(strip_tags((string) $s)) : '';
}
function wp_unslash($v) {
    return is_array($v) ? array_map('wp_unslash', $v) : stripslashes((string) $v);
}
function esc_attr($s) {
    return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8');
}
function esc_html($s) {
    return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8');
}
function wp_nonce_field($action = -1, $name = '_wpnonce', $referer = true, $echo = true) {
    $field = '<input type="hidden" name="' . esc_attr($name) . '" value="preview-nonce-' . esc_attr($action) . '">';
    if ($echo) {
        echo $field;
    }
    return $field;
}
function wp_verify_nonce($nonce, $action = -1) {
    return $nonce === 'preview-nonce-' . $action;
}
function selected($selected, $current = true, $echo = true) {
    $r = ((string) $selected === (string) $current) ? ' selected="selected"' : '';
    if ($echo) {
        echo $r;
    }
    return $r;
}
function checked($checked, $current = true, $echo = true) {
    $r = ((string) $checked === (string) $current) ? ' checked="checked"' : '';
    if ($echo) {
        echo $r;
    }
    return $r;
}
function add_filter($hook, $callback, $priority = 10, $args = 1) {}
$GLOBALS['sg_preview_scripts'] = [];
function wp_enqueue_script($handle, $src = '', $deps = [], $ver = false, $args = []) {
    $GLOBALS['sg_preview_scripts'][$handle] = ['src' => $src, 'ver' => $ver, 'args' => $args];
}
function wp_json_encode($data, $flags = 0, $depth = 512) {
    return json_encode($data, $flags, $depth);
}

$GLOBALS['sg_preview_shortcodes'] = [];
function add_shortcode($tag, $callback) {
    $GLOBALS['sg_preview_shortcodes'][$tag] = $callback;
}

require __DIR__ . '/../kalkulator-desiccanto-v2.5.0.php';

$GLOBALS['sg_preview_errors'] = [];
set_error_handler(function ($severity, $message, $file, $line) {
    if (!(error_reporting() & $severity)) {
        return false;
    }
    $GLOBALS['sg_preview_errors'][] = $message . ' @ ' . basename($file) . ':' . $line;
    return true;
});

// Mode demo: ?demo=desiccant menampilkan kalkulator dalam pilihan MasterDry (tanpa submit).
if (isset($_GET['demo']) && $_GET['demo'] === 'desiccant') {
    $_POST['sg23_product'] = 'desiccant';
}

$shortcode_html = '';
if (isset($GLOBALS['sg_preview_shortcodes']['kalkulator_desiccanto_v23'])) {
    $shortcode_html = call_user_func($GLOBALS['sg_preview_shortcodes']['kalkulator_desiccanto_v23']);
}

header('Content-Type: text/html; charset=utf-8');
?><!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pratinjau Kalkulator Desiccanto &amp; MasterDry</title>
<style>
  html,body{margin:0;padding:0}
  body{
    background:#ffffff;
    color:#112954;
    font-family:"Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,"Liberation Sans",sans-serif;
    padding:8px 16px 0;
  }
  .sg-preview-bar{
    max-width:1400px;margin:0 auto 10px;padding:8px 14px;border-radius:10px;
    background:#0f2a55;color:#fff;font-size:12px;display:flex;gap:10px;align-items:center;justify-content:space-between;
  }
  .sg-preview-bar code{background:rgba(255,255,255,.14);padding:2px 6px;border-radius:5px}
  .sg-preview-bar a{color:#bfe0ff}
  .sg-preview-errors{
    max-width:1400px;margin:0 auto 10px;padding:10px 14px;border-radius:10px;
    background:#fff4f4;border:1px solid #f0b6b6;color:#962020;font-size:12px;white-space:pre-wrap;
  }
  @media(max-width:640px){ body{padding:6px 8px 0} }
</style>
</head>
<body>
<div class="sg-preview-bar">
  <span>Pratinjau lokal · shortcode <code>[kalkulator_desiccanto_v23]</code></span>
  <a href="?demo=desiccant">Lihat mode MasterDry</a>
</div>
<?php if (!empty($GLOBALS['sg_preview_errors'])) : ?>
  <div class="sg-preview-errors"><strong>PHP notice/warning:</strong>
<?php echo esc_html(implode("\n", array_unique($GLOBALS['sg_preview_errors']))); ?>
  </div>
<?php endif; ?>
<?php echo $shortcode_html; ?>
<?php foreach ($GLOBALS['sg_preview_scripts'] as $handle => $script) : ?>
<script src="<?php echo esc_attr($script['src']); ?>" defer></script>
<?php endforeach; ?>
</body>
</html>
