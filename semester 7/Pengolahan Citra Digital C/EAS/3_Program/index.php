<?php
// ==========================================
// BAGIAN LOGIKA (BACKEND)
// ==========================================
ini_set('memory_limit', '512M');
ini_set('max_execution_time', 300);

$pesan = "";
$file_terupload = "";
$file_hasil = "";

// Nilai default form
$mode = isset($_POST['mode']) ? $_POST['mode'] : 'clahe';
$amount = isset($_POST['amount']) ? (int)$_POST['amount'] : 50;
$radius = isset($_POST['radius']) ? (int)$_POST['radius'] : 3;
$threshold = isset($_POST['threshold']) ? (int)$_POST['threshold'] : 128;
$threshold_type = isset($_POST['threshold_type']) ? $_POST['threshold_type'] : 'binary';

// Nilai default form Segmentasi
$seg_method = isset($_POST['seg_method']) ? $_POST['seg_method'] : 'otsu';
$seg_clusters = isset($_POST['seg_clusters']) ? max(2, min(5, (int)$_POST['seg_clusters'])) : 3;
$seg_block_radius = isset($_POST['seg_block_radius']) ? max(1, min(15, (int)$_POST['seg_block_radius'])) : 5;
$seg_offset = isset($_POST['seg_offset']) ? max(-20, min(20, (int)$_POST['seg_offset'])) : 5;
$seg_edge_thresh = isset($_POST['seg_edge_thresh']) ? max(10, min(150, (int)$_POST['seg_edge_thresh'])) : 40;
$seg_output = isset($_POST['seg_output']) ? $_POST['seg_output'] : 'overlay';
$seg_meta = "";

/**
 * 1. Fungsi Penerapan CLAHE (Adaptive Area Contrast Enhancement)
 */
function apply_clahe(&$img, $amount, $radius) {
    // Sedikit boost kontras dasar
    imagefilter($img, IMG_FILTER_CONTRAST, -20);

    $w = imagesx($img);
    $h = imagesy($img);

    // Buat layer blur untuk estimasi frekuensi rendah
    $imgBlur = imagecreatetruecolor($w, $h);
    imagecopy($imgBlur, $img, 0, 0, 0, 0, $w, $h);

    for ($i = 0; $i < $radius; $i++) {
        imagefilter($imgBlur, IMG_FILTER_GAUSSIAN_BLUR);
    }

    $factor = $amount / 20;

    for ($y = 0; $y < $h; $y++) {
        for ($x = 0; $x < $w; $x++) {
            $rgbOrig = imagecolorat($img, $x, $y);
            $grayOrig = ($rgbOrig >> 16) & 0xFF;

            $rgbBlur = imagecolorat($imgBlur, $x, $y);
            $grayBlur = ($rgbBlur >> 16) & 0xFF;

            // Selisih frekuensi tinggi
            $diff = $grayOrig - $grayBlur;
            $newVal = (int)($grayOrig + ($diff * $factor));
            $newVal = max(0, min(255, $newVal));

            $newColor = imagecolorallocate($img, $newVal, $newVal, $newVal);
            imagesetpixel($img, $x, $y, $newColor);
        }
    }

    imagedestroy($imgBlur);
}

/**
 * 2. Fungsi Penerapan THRESHOLDING (Segmentasi Biner Ambang Batas)
 */
function apply_threshold(&$img, $threshold, $type = 'binary') {
    $w = imagesx($img);
    $h = imagesy($img);

    $white = imagecolorallocate($img, 255, 255, 255);
    $black = imagecolorallocate($img, 0, 0, 0);

    for ($y = 0; $y < $h; $y++) {
        for ($x = 0; $x < $w; $x++) {
            $rgb = imagecolorat($img, $x, $y);
            $gray = ($rgb >> 16) & 0xFF;

            if ($type === 'binary_inv') {
                // Inverted: Nilai >= threshold menjadi hitam (0), lainnya putih (255)
                $col = ($gray >= $threshold) ? $black : $white;
            } else {
                // Standar: Nilai >= threshold menjadi putih (255), lainnya hitam (0)
                $col = ($gray >= $threshold) ? $white : $black;
            }

            imagesetpixel($img, $x, $y, $col);
        }
    }
}

/**
 * 3. Helper: Hitung Histogram Grayscale (256 bin)
 */
function compute_histogram($img, $w, $h) {
    $hist = array_fill(0, 256, 0);
    for ($y = 0; $y < $h; $y++) {
        for ($x = 0; $x < $w; $x++) {
            $gray = (imagecolorat($img, $x, $y) >> 16) & 0xFF;
            $hist[$gray]++;
        }
    }
    return $hist;
}

/**
 * 4. Helper: Render Mask Biner dengan 3 Mode Visualisasi (mask, overlay, isolated)
 */
function render_binary_segmentation(&$img, $isForegroundFn, $output_type = 'overlay') {
    $w = imagesx($img);
    $h = imagesy($img);
    $fgCount = 0;

    if ($output_type === 'mask') {
        $white = imagecolorallocate($img, 255, 255, 255);
        $black = imagecolorallocate($img, 0, 0, 0);
        for ($y = 0; $y < $h; $y++) {
            for ($x = 0; $x < $w; $x++) {
                $gray = (imagecolorat($img, $x, $y) >> 16) & 0xFF;
                if ($isForegroundFn($x, $y, $gray)) {
                    imagesetpixel($img, $x, $y, $white);
                    $fgCount++;
                } else {
                    imagesetpixel($img, $x, $y, $black);
                }
            }
        }
    } else if ($output_type === 'isolated') {
        $black = imagecolorallocate($img, 0, 0, 0);
        for ($y = 0; $y < $h; $y++) {
            for ($x = 0; $x < $w; $x++) {
                $gray = (imagecolorat($img, $x, $y) >> 16) & 0xFF;
                if ($isForegroundFn($x, $y, $gray)) {
                    $fgCount++;
                } else {
                    imagesetpixel($img, $x, $y, $black);
                }
            }
        }
    } else {
        // 'overlay': Highlight area tersegmentasi dengan warna cyan-biru transparan di atas X-Ray
        $overlayLut = array();
        for ($g = 0; $g < 256; $g++) {
            $r = (int)($g * 0.45);
            $gr = (int)($g * 0.65 + 255 * 0.35);
            $b = (int)($g * 0.45 + 255 * 0.55);
            $overlayLut[$g] = imagecolorallocate($img, min(255, $r), min(255, $gr), min(255, $b));
        }
        for ($y = 0; $y < $h; $y++) {
            for ($x = 0; $x < $w; $x++) {
                $gray = (imagecolorat($img, $x, $y) >> 16) & 0xFF;
                if ($isForegroundFn($x, $y, $gray)) {
                    imagesetpixel($img, $x, $y, $overlayLut[$gray]);
                    $fgCount++;
                }
            }
        }
    }

    return ($w * $h > 0) ? round(($fgCount / ($w * $h)) * 100, 1) : 0;
}

/**
 * 5a. Segmentasi Otsu's Method (Otomatis)
 */
function apply_otsu_segmentation(&$img, $output_type = 'overlay', &$meta = "") {
    $w = imagesx($img);
    $h = imagesy($img);
    $total = $w * $h;
    $hist = compute_histogram($img, $w, $h);

    $sum = 0;
    for ($i = 0; $i < 256; $i++) {
        $sum += $i * $hist[$i];
    }

    $sumB = 0;
    $wB = 0;
    $maxVar = -1.0;
    $bestT = 128;

    for ($t = 0; $t < 256; $t++) {
        $wB += $hist[$t];
        if ($wB === 0) continue;
        $wF = $total - $wB;
        if ($wF === 0) break;

        $sumB += $t * $hist[$t];
        $mB = $sumB / $wB;
        $mF = ($sum - $sumB) / $wF;
        $varBetween = $wB * $wF * ($mB - $mF) * ($mB - $mF);

        if ($varBetween > $maxVar) {
            $maxVar = $varBetween;
            $bestT = $t;
        }
    }

    $fgPct = render_binary_segmentation($img, function($x, $y, $gray) use ($bestT) {
        return $gray >= $bestT;
    }, $output_type);

    $meta = "Otsu Threshold Otomatis: T = {$bestT} | Area Tersegmentasi: {$fgPct}%";
}

/**
 * 5b. Segmentasi K-Means Clustering (Berbasis Histogram)
 */
function apply_kmeans_segmentation(&$img, $k = 3, $output_type = 'overlay', &$meta = "") {
    $w = imagesx($img);
    $h = imagesy($img);
    $hist = compute_histogram($img, $w, $h);

    // Inisialisasi centroid merata 0..255
    $centroids = array();
    for ($c = 0; $c < $k; $c++) {
        $centroids[$c] = ($c + 0.5) * (255.0 / $k);
    }

    $labels = array_fill(0, 256, 0);
    for ($iter = 0; $iter < 20; $iter++) {
        $sumC = array_fill(0, $k, 0.0);
        $cntC = array_fill(0, $k, 0);

        for ($g = 0; $g < 256; $g++) {
            if ($hist[$g] === 0) continue;
            $bestC = 0;
            $bestDist = abs($g - $centroids[0]);
            for ($c = 1; $c < $k; $c++) {
                $dist = abs($g - $centroids[$c]);
                if ($dist < $bestDist) {
                    $bestDist = $dist;
                    $bestC = $c;
                }
            }
            $labels[$g] = $bestC;
            $sumC[$bestC] += $g * $hist[$g];
            $cntC[$bestC] += $hist[$g];
        }

        $changed = false;
        for ($c = 0; $c < $k; $c++) {
            if ($cntC[$c] > 0) {
                $newCentroid = $sumC[$c] / $cntC[$c];
                if (abs($newCentroid - $centroids[$c]) > 0.1) {
                    $changed = true;
                }
                $centroids[$c] = $newCentroid;
            }
        }
        if (!$changed) break;
    }

    // Urutkan centroid dari gelap ke terang agar konsisten
    asort($centroids);
    $sortedKeys = array_keys($centroids);
    $rankMap = array();
    $sortedCentroids = array();
    foreach ($sortedKeys as $rank => $origIdx) {
        $rankMap[$origIdx] = $rank;
        $sortedCentroids[] = round($centroids[$origIdx]);
    }

    // Warna klaster untuk overlay (maks 5 klaster: gelap -> terang)
    $palette = array(
        array(20, 24, 38),    // Klaster 0: Latar gelap
        array(59, 130, 246),  // Klaster 1: Biru (paru/jaringan)
        array(16, 185, 129),  // Klaster 2: Hijau (jaringan padat)
        array(245, 158, 11),  // Klaster 3: Kuning/Oranye (tulang lunak)
        array(239, 68, 68),   // Klaster 4: Merah (tulang padat)
    );

    $lutColor = array();
    for ($g = 0; $g < 256; $g++) {
        $rank = $rankMap[$labels[$g]];
        if ($output_type === 'mask') {
            $val = (int)$sortedCentroids[$rank];
            $lutColor[$g] = imagecolorallocate($img, $val, $val, $val);
        } else if ($output_type === 'isolated') {
            // Hanya pertahankan klaster paling terang (tulang/objek utama)
            if ($rank === $k - 1) {
                $lutColor[$g] = imagecolorallocate($img, $g, $g, $g);
            } else {
                $lutColor[$g] = imagecolorallocate($img, 0, 0, 0);
            }
        } else {
            // Overlay warna per klaster
            $p = $palette[$rank % count($palette)];
            $alpha = ($rank === 0) ? 0.15 : 0.45;
            $r = (int)($g * (1 - $alpha) + $p[0] * $alpha);
            $gr = (int)($g * (1 - $alpha) + $p[1] * $alpha);
            $b = (int)($g * (1 - $alpha) + $p[2] * $alpha);
            $lutColor[$g] = imagecolorallocate($img, min(255, $r), min(255, $gr), min(255, $b));
        }
    }

    for ($y = 0; $y < $h; $y++) {
        for ($x = 0; $x < $w; $x++) {
            $gray = (imagecolorat($img, $x, $y) >> 16) & 0xFF;
            imagesetpixel($img, $x, $y, $lutColor[$gray]);
        }
    }

    $meta = "K-Means (K={$k}) | Centroid Intensitas: [" . implode(', ', $sortedCentroids) . "]";
}

/**
 * 5c. Segmentasi Adaptive Mean Thresholding
 */
function apply_adaptive_segmentation(&$img, $block_radius = 5, $offset_c = 5, $output_type = 'overlay', &$meta = "") {
    $w = imagesx($img);
    $h = imagesy($img);

    $imgBlur = imagecreatetruecolor($w, $h);
    imagecopy($imgBlur, $img, 0, 0, 0, 0, $w, $h);
    for ($i = 0; $i < $block_radius; $i++) {
        imagefilter($imgBlur, IMG_FILTER_GAUSSIAN_BLUR);
    }

    $fgPct = render_binary_segmentation($img, function($x, $y, $gray) use ($imgBlur, $offset_c) {
        $localMean = (imagecolorat($imgBlur, $x, $y) >> 16) & 0xFF;
        return $gray >= ($localMean - $offset_c);
    }, $output_type);

    imagedestroy($imgBlur);
    $meta = "Adaptive Mean (Radius={$block_radius}, Offset C={$offset_c}) | Area Tersegmentasi: {$fgPct}%";
}

/**
 * 5d. Segmentasi Edge / Kontur (Sobel Gradient)
 */
function apply_edge_segmentation(&$img, $edge_thresh = 40, $output_type = 'overlay', &$meta = "") {
    $w = imagesx($img);
    $h = imagesy($img);

    $imgX = imagecreatetruecolor($w, $h);
    $imgY = imagecreatetruecolor($w, $h);
    imagecopy($imgX, $img, 0, 0, 0, 0, $w, $h);
    imagecopy($imgY, $img, 0, 0, 0, 0, $w, $h);

    $sobelX = array(
        array(-1, 0, 1),
        array(-2, 0, 2),
        array(-1, 0, 1)
    );
    $sobelY = array(
        array(-1, -2, -1),
        array(0, 0, 0),
        array(1, 2, 1)
    );

    // Offset 128 agar nilai gradien negatif tidak ter-clamp ke 0
    imageconvolution($imgX, $sobelX, 1, 128);
    imageconvolution($imgY, $sobelY, 1, 128);

    $fgPct = render_binary_segmentation($img, function($x, $y, $gray) use ($imgX, $imgY, $edge_thresh) {
        $gx = ((imagecolorat($imgX, $x, $y) >> 16) & 0xFF) - 128;
        $gy = ((imagecolorat($imgY, $x, $y) >> 16) & 0xFF) - 128;
        $mag = sqrt($gx * $gx + $gy * $gy);
        return $mag >= $edge_thresh;
    }, $output_type);

    imagedestroy($imgX);
    imagedestroy($imgY);
    $meta = "Sobel Edge Segmentation (Ambang Gradien={$edge_thresh}) | Kontur Terdeteksi: {$fgPct}%";
}

/**
 * Master Pipeline Segmentasi Citra
 */
function apply_segmentation(&$img, $seg_method, $seg_clusters, $seg_block_radius, $seg_offset, $seg_edge_thresh, $seg_output, &$meta = "") {
    switch ($seg_method) {
        case 'kmeans':
            apply_kmeans_segmentation($img, $seg_clusters, $seg_output, $meta);
            break;
        case 'adaptive':
            apply_adaptive_segmentation($img, $seg_block_radius, $seg_offset, $seg_output, $meta);
            break;
        case 'sobel':
            apply_edge_segmentation($img, $seg_edge_thresh, $seg_output, $meta);
            break;
        case 'otsu':
        default:
            apply_otsu_segmentation($img, $seg_output, $meta);
            break;
    }
}

/**
 * Master Pipeline Pemrosesan X-Ray
 */
function process_xray($source_path, $output_path, $mode, $amount, $radius, $threshold, $threshold_type, $seg_params = array(), &$meta = "") {
    $info = getimagesize($source_path);
    if (!$info) return false;
    $mime = $info['mime'];

    switch ($mime) {
        case 'image/jpeg': $img = imagecreatefromjpeg($source_path); break;
        case 'image/png':  $img = imagecreatefrompng($source_path); break;
        default: return false;
    }

    if (!$img) return false;

    $seg_method = isset($seg_params['method']) ? $seg_params['method'] : 'otsu';
    $seg_clusters = isset($seg_params['clusters']) ? (int)$seg_params['clusters'] : 3;
    $seg_block_radius = isset($seg_params['block_radius']) ? (int)$seg_params['block_radius'] : 5;
    $seg_offset = isset($seg_params['offset']) ? (int)$seg_params['offset'] : 5;
    $seg_edge_thresh = isset($seg_params['edge_thresh']) ? (int)$seg_params['edge_thresh'] : 40;
    $seg_output = isset($seg_params['output']) ? $seg_params['output'] : 'overlay';

    // Tahap 1: Grayscale konversi dasar
    imagefilter($img, IMG_FILTER_GRAYSCALE);

    // Tahap 2: Eksekusi berdasarkan mode pilihan pengguna
    if ($mode === 'clahe') {
        // HANYA CLAHE
        apply_clahe($img, $amount, $radius);
    } else if ($mode === 'threshold') {
        // HANYA THRESHOLDING
        apply_threshold($img, $threshold, $threshold_type);
    } else if ($mode === 'both') {
        // CLAHE DAN THRESHOLDING (CLAHE terlebih dahulu untuk memperjelas kontras, lalu disegmentasi)
        apply_clahe($img, $amount, $radius);
        apply_threshold($img, $threshold, $threshold_type);
    } else if ($mode === 'segmentation') {
        // HANYA SEGMENTASI
        apply_segmentation($img, $seg_method, $seg_clusters, $seg_block_radius, $seg_offset, $seg_edge_thresh, $seg_output, $meta);
    } else if ($mode === 'clahe_segmentation') {
        // CLAHE + SEGMENTASI
        apply_clahe($img, $amount, $radius);
        apply_segmentation($img, $seg_method, $seg_clusters, $seg_block_radius, $seg_offset, $seg_edge_thresh, $seg_output, $meta);
    } else {
        imagedestroy($img);
        return false;
    }

    // Tahap 3: Simpan hasil output
    imagejpeg($img, $output_path, 95);
    imagedestroy($img);
    return true;
}

// --- PILIHAN GAMBAR UJI BAWAAN (DEFAULT) ---
$default_sample = isset($_POST['default_sample']) ? $_POST['default_sample'] : 'test image/normal.jpeg';
if (!file_exists($default_sample)) {
    $default_sample = 'test image/normal.jpeg';
}

// --- PROSES UPLOAD & FORM SUBMIT ---
$seg_params = array(
    'method'       => $seg_method,
    'clusters'     => $seg_clusters,
    'block_radius' => $seg_block_radius,
    'offset'       => $seg_offset,
    'edge_thresh'  => $seg_edge_thresh,
    'output'       => $seg_output,
);

$mode_labels = array(
    'clahe'              => 'Hanya CLAHE',
    'threshold'          => 'Hanya Thresholding',
    'both'               => 'CLAHE + Thresholding',
    'segmentation'       => 'Hanya Segmentasi',
    'clahe_segmentation' => 'CLAHE + Segmentasi',
);
$nama_mode = isset($mode_labels[$mode]) ? $mode_labels[$mode] : $mode;

if (isset($_POST['submit'])) {
    $target_dir = "uploads/";
    if (!is_dir($target_dir)) mkdir($target_dir, 0777, true);

    $has_upload = !empty($_FILES["imageFile"]["name"]) && $_FILES["imageFile"]["error"] === UPLOAD_ERR_OK;

    if ($has_upload) {
        $nama_file = basename($_FILES["imageFile"]["name"]);
        $target_file = $target_dir . "orig_" . time() . "_" . $nama_file;
        $output_file = $target_dir . "proc_" . time() . "_" . $nama_file;

        $tipe_file = strtolower(pathinfo($nama_file, PATHINFO_EXTENSION));
        $ekstensi_ok = array("jpg", "jpeg", "png");

        if (in_array($tipe_file, $ekstensi_ok)) {
            if (move_uploaded_file($_FILES["imageFile"]["tmp_name"], $target_file)) {
                $file_terupload = $target_file;

                $sukses = process_xray($target_file, $output_file, $mode, $amount, $radius, $threshold, $threshold_type, $seg_params, $seg_meta);

                if ($sukses) {
                    $meta_info = $seg_meta ? "<br><small style='color:#15803d;'>Info: {$seg_meta}</small>" : "";
                    $pesan = "<div class='sukses'>Foto berhasil diproses menggunakan mode <b>{$nama_mode}</b>!{$meta_info}</div>";
                    $file_hasil = $output_file;
                } else {
                    $pesan = "<div class='gagal'>Gagal memproses gambar.</div>";
                }
            } else {
                $pesan = "<div class='gagal'>Gagal mengunggah file.</div>";
            }
        } else {
            $pesan = "<div class='gagal'>File wajib berformat JPG atau PNG.</div>";
        }
    } else {
        // PENGGUNA BELUM / TIDAK MENGUNGGAH GAMBAR -> GUNAKAN GAMBAR UJI BAWAAN
        $file_terupload = $default_sample;
        $sample_name = basename($default_sample);
        $output_file = $target_dir . "proc_" . time() . "_" . $sample_name;

        $sukses = process_xray($default_sample, $output_file, $mode, $amount, $radius, $threshold, $threshold_type, $seg_params, $seg_meta);

        if ($sukses) {
            $meta_info = $seg_meta ? "<br><small style='color:#15803d;'>Info: {$seg_meta}</small>" : "";
            $pesan = "<div class='sukses'>Menggunakan gambar uji bawaan (<b>{$sample_name}</b>), berhasil diproses dengan mode <b>{$nama_mode}</b>!{$meta_info}</div>";
            $file_hasil = $output_file;
        } else {
            $pesan = "<div class='gagal'>Gagal memproses gambar uji default.</div>";
        }
    }
} else {
    // KETIKA HALAMAN PERTAMA KALI DIBUKA (BELUM DISUBMIT)
    $file_terupload = $default_sample;
    $init_proc = "uploads/init_preview_" . basename($default_sample);
    if (file_exists($default_sample)) {
        if (!file_exists($init_proc)) {
            if (!is_dir("uploads/")) mkdir("uploads/", 0777, true);
            process_xray($default_sample, $init_proc, $mode, $amount, $radius, $threshold, $threshold_type, $seg_params, $seg_meta);
        }
        if (file_exists($init_proc)) {
            $file_hasil = $init_proc;
        }
    }
}
?>

<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>X-Ray Processor (CLAHE, Thresholding & Segmentation)</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #f0f2f5; padding: 20px; color: #333; }
        .container { background: white; padding: 30px; border-radius: 12px; max-width: 960px; margin: auto; box-shadow: 0 4px 20px rgba(0,0,0,0.08); }
        h2 { text-align: center; color: #1a202c; margin-top: 0; margin-bottom: 8px; }
        .subtitle { text-align: center; color: #64748b; font-size: 14px; margin-bottom: 25px; }
        .row { display: flex; gap: 25px; flex-wrap: wrap; }
        .col { flex: 1; min-width: 320px; }

        /* Mode Selection Cards */
        .section-label { font-weight: bold; display: block; margin-bottom: 8px; color: #334155; font-size: 14px; text-transform: uppercase; letter-spacing: 0.5px; }
        .mode-container { display: grid; grid-template-columns: repeat(auto-fit, minmax(125px, 1fr)); gap: 10px; margin-bottom: 20px; }
        .mode-card { flex: 1; border: 2px solid #e2e8f0; border-radius: 8px; padding: 12px 10px; text-align: center; cursor: pointer; transition: all 0.2s ease; background: #fff; }
        .mode-card input[type="radio"] { display: none; }
        .mode-card .mode-title { font-size: 13px; font-weight: bold; color: #334155; display: block; }
        .mode-card .mode-desc { font-size: 11px; color: #64748b; margin-top: 4px; display: block; }
        .mode-card:hover { border-color: #cbd5e1; background: #f8fafc; }
        .mode-card.active { border-color: #007bff; background: #eff6ff; box-shadow: 0 0 0 1px #007bff; }
        .mode-card.active .mode-title { color: #007bff; }

        /* Slider Cards */
        .slider-group { background: #f8fafc; padding: 16px; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 15px; transition: all 0.3s ease; }
        .slider-group.hidden { display: none; }
        .slider-group h4 { margin: 0 0 12px 0; font-size: 14px; color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 8px; display: flex; align-items: center; justify-content: space-between; }
        .badge { font-size: 11px; background: #e0e7ff; color: #4338ca; padding: 2px 8px; border-radius: 12px; font-weight: normal; }
        
        .slider-item { margin-bottom: 12px; }
        .slider-item:last-child { margin-bottom: 0; }
        label { font-weight: 600; display: block; margin-bottom: 5px; color: #475569; font-size: 13px; }
        .val-display { float: right; color: #007bff; font-weight: bold; }
        input[type=range] { width: 100%; cursor: pointer; accent-color: #007bff; margin: 4px 0; }
        .note { font-size: 11px; color: #64748b; display: block; line-height: 1.4; margin-top: 2px; }

        /* Select box */
        select { width: 100%; padding: 8px 10px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 13px; background: white; margin-top: 4px; }

        /* Buttons & Alerts */
        button { background: #007bff; color: white; border: none; padding: 14px; width: 100%; border-radius: 6px; cursor: pointer; font-size: 15px; font-weight: bold; margin-top: 10px; transition: background 0.2s; }
        button:hover { background: #0056b3; }
        .sukses { background: #dcfce7; color: #166534; padding: 12px; border-radius: 6px; margin-bottom: 15px; font-size: 14px; border: 1px solid #bbf7d0; }
        .gagal { background: #fee2e2; color: #991b1b; padding: 12px; border-radius: 6px; margin-bottom: 15px; font-size: 14px; border: 1px solid #fecaca; }
        
        /* Preview section */
        .preview-box { border: 1px solid #e2e8f0; border-radius: 8px; padding: 15px; background: #fafafa; margin-bottom: 15px; }
        .preview-box label { font-size: 14px; color: #1e293b; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }
        img { max-width: 100%; height: auto; border-radius: 6px; border: 1px solid #cbd5e1; display: block; }
        
        .empty-preview { text-align: center; padding: 60px 20px; color: #94a3b8; border: 2px dashed #cbd5e1; border-radius: 8px; font-size: 14px; }
        
        /* Nav Button */
        .btn-static {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
            background-color: #6366f1;
            color: white;
            padding: 8px 20px;
            border-radius: 50px;
            text-decoration: none;
            font-weight: bold;
            font-size: 13px;
            box-shadow: 0 4px 12px rgba(99, 102, 241, 0.35);
            transition: all 0.3s ease;
        }
        .btn-static:hover {
            background-color: #4f46e5;
            transform: translateY(-2px);
        }
    </style>
</head>
<body>

<a href="react-xray.php" class="btn-static">React Version</a>

<div class="container">
    <h2>X-Ray Processor</h2>
    <div class="subtitle">Pengolahan Citra Medis: CLAHE (Adaptive Contrast), Thresholding &amp; Image Segmentation</div>
    
    <?php echo $pesan; ?>

    <form action="" method="post" enctype="multipart/form-data" id="processForm">
        <div class="row">
            <!-- KOLOM KONTROL INPUT -->
            <div class="col">
                <span class="section-label">1. File Gambar</span>
                <input type="file" name="imageFile" accept="image/*" style="margin-bottom: 8px; width: 100%;">
                
                <div style="margin-bottom: 20px; font-size: 12px; color: #64748b; background: #f8fafc; padding: 10px 12px; border-radius: 6px; border: 1px dashed #cbd5e1;">
                    <label style="font-size: 12px; color: #475569; margin-bottom: 4px; display: block;">
                        Atau pilih gambar uji bawaan (jika tidak upload):
                    </label>
                    <select name="default_sample">
                        <option value="test image/normal.jpeg" <?php echo ($default_sample === 'test image/normal.jpeg') ? 'selected' : ''; ?>>test image/normal.jpeg (Paru-Paru Normal - Default)</option>
                        <option value="test image/pneumonia.jpeg" <?php echo ($default_sample === 'test image/pneumonia.jpeg') ? 'selected' : ''; ?>>test image/pneumonia.jpeg (Pneumonia)</option>
                    </select>
                </div>

                <span class="section-label">2. Pilih Metode Pemrosesan</span>
                <div class="mode-container">
                    <label class="mode-card <?php echo ($mode === 'clahe') ? 'active' : ''; ?>" id="card-clahe">
                        <input type="radio" name="mode" value="clahe" <?php echo ($mode === 'clahe') ? 'checked' : ''; ?> onchange="updateModeUI()">
                        <span class="mode-title">Hanya CLAHE</span>
                        <span class="mode-desc">Kontras Lokal</span>
                    </label>

                    <label class="mode-card <?php echo ($mode === 'threshold') ? 'active' : ''; ?>" id="card-threshold">
                        <input type="radio" name="mode" value="threshold" <?php echo ($mode === 'threshold') ? 'checked' : ''; ?> onchange="updateModeUI()">
                        <span class="mode-title">Hanya Threshold</span>
                        <span class="mode-desc">Binerisasi</span>
                    </label>

                    <label class="mode-card <?php echo ($mode === 'both') ? 'active' : ''; ?>" id="card-both">
                        <input type="radio" name="mode" value="both" <?php echo ($mode === 'both') ? 'checked' : ''; ?> onchange="updateModeUI()">
                        <span class="mode-title">CLAHE + Threshold</span>
                        <span class="mode-desc">Kombinasi Biner</span>
                    </label>

                    <label class="mode-card <?php echo ($mode === 'segmentation') ? 'active' : ''; ?>" id="card-segmentation">
                        <input type="radio" name="mode" value="segmentation" <?php echo ($mode === 'segmentation') ? 'checked' : ''; ?> onchange="updateModeUI()">
                        <span class="mode-title">Hanya Segmentasi</span>
                        <span class="mode-desc">Otsu / K-Means / Edge</span>
                    </label>

                    <label class="mode-card <?php echo ($mode === 'clahe_segmentation') ? 'active' : ''; ?>" id="card-clahe_segmentation">
                        <input type="radio" name="mode" value="clahe_segmentation" <?php echo ($mode === 'clahe_segmentation') ? 'checked' : ''; ?> onchange="updateModeUI()">
                        <span class="mode-title">CLAHE + Segmentasi</span>
                        <span class="mode-desc">Kontras + Segmentasi</span>
                    </label>
                </div>

                <!-- PARAMETER CLAHE -->
                <div class="slider-group" id="group-clahe">
                    <h4>
                        <span>Parameter CLAHE</span>
                        <span class="badge">Adaptive Contrast</span>
                    </h4>
                    
                    <div class="slider-item">
                        <label>
                            Kekuatan Kontras (Clip Limit/Amount):
                            <span class="val-display" id="disp_amt"><?php echo $amount; ?></span>
                        </label>
                        <input type="range" name="amount" min="10" max="100" value="<?php echo $amount; ?>" oninput="document.getElementById('disp_amt').innerText = this.value">
                        <span class="note">Meningkatkan ketajaman tepi dan perbedaan intensitas anatomi tulang.</span>
                    </div>

                    <div class="slider-item">
                        <label>
                            Area Jangkauan (Radius):
                            <span class="val-display" id="disp_rad"><?php echo $radius; ?></span>
                        </label>
                        <input type="range" name="radius" min="1" max="10" value="<?php echo $radius; ?>" oninput="document.getElementById('disp_rad').innerText = this.value">
                        <span class="note">Ukuran area lokal (Kecil = detail halus; Besar = kontras struktur luas).</span>
                    </div>
                </div>

                <!-- PARAMETER THRESHOLDING -->
                <div class="slider-group" id="group-threshold">
                    <h4>
                        <span>Parameter Thresholding</span>
                        <span class="badge">Segmentasi Biner</span>
                    </h4>

                    <div class="slider-item">
                        <label>
                            Nilai Ambang Batas (Threshold):
                            <span class="val-display" id="disp_thresh"><?php echo $threshold; ?></span>
                        </label>
                        <input type="range" name="threshold" min="0" max="255" value="<?php echo $threshold; ?>" oninput="document.getElementById('disp_thresh').innerText = this.value">
                        <span class="note">Piksel dengan intensitas di atas nilai ini akan dipisahkan dari latar belakang.</span>
                    </div>

                    <div class="slider-item">
                        <label>Tipe Thresholding:</label>
                        <select name="threshold_type">
                            <option value="binary" <?php echo ($threshold_type === 'binary') ? 'selected' : ''; ?>>Binary (Tulang Putih, Latar Hitam)</option>
                            <option value="binary_inv" <?php echo ($threshold_type === 'binary_inv') ? 'selected' : ''; ?>>Binary Inverted (Tulang Hitam, Latar Putih)</option>
                        </select>
                    </div>
                </div>

                <!-- PARAMETER SEGMENTASI -->
                <div class="slider-group" id="group-segmentation">
                    <h4>
                        <span>Parameter Segmentasi Citra</span>
                        <span class="badge">Image Segmentation</span>
                    </h4>

                    <div class="slider-item">
                        <label>Metode Segmentasi:</label>
                        <select name="seg_method" id="seg_method" onchange="updateSegUI()">
                            <option value="otsu" <?php echo ($seg_method === 'otsu') ? 'selected' : ''; ?>>Otsu's Method (Ambang Otomatis Optimal)</option>
                            <option value="kmeans" <?php echo ($seg_method === 'kmeans') ? 'selected' : ''; ?>>K-Means Clustering (Segmentasi Multi-Wilayah)</option>
                            <option value="adaptive" <?php echo ($seg_method === 'adaptive') ? 'selected' : ''; ?>>Adaptive Mean Thresholding (Lokal)</option>
                            <option value="sobel" <?php echo ($seg_method === 'sobel') ? 'selected' : ''; ?>>Sobel Edge / Contour Segmentation</option>
                        </select>
                        <span class="note" id="seg_method_note">Otsu mencari nilai ambang optimal secara otomatis dari histogram citra.</span>
                    </div>

                    <div class="slider-item" id="seg-opt-kmeans">
                        <label>
                            Jumlah Klaster (K):
                            <span class="val-display" id="disp_k"><?php echo $seg_clusters; ?></span>
                        </label>
                        <input type="range" name="seg_clusters" min="2" max="5" value="<?php echo $seg_clusters; ?>" oninput="document.getElementById('disp_k').innerText = this.value">
                        <span class="note">K=3 memisahkan Latar Gelap, Paru/Jaringan Lunak, dan Tulang Padat.</span>
                    </div>

                    <div class="slider-item" id="seg-opt-adaptive">
                        <label>
                            Radius Area Lokal:
                            <span class="val-display" id="disp_block_rad"><?php echo $seg_block_radius; ?></span>
                        </label>
                        <input type="range" name="seg_block_radius" min="1" max="15" value="<?php echo $seg_block_radius; ?>" oninput="document.getElementById('disp_block_rad').innerText = this.value">
                        <label style="margin-top: 8px;">
                            Offset Konstanta (C):
                            <span class="val-display" id="disp_offset"><?php echo $seg_offset; ?></span>
                        </label>
                        <input type="range" name="seg_offset" min="-20" max="20" value="<?php echo $seg_offset; ?>" oninput="document.getElementById('disp_offset').innerText = this.value">
                        <span class="note">Membandingkan piksel terhadap rata-rata intensitas lokal di sekitarnya.</span>
                    </div>

                    <div class="slider-item" id="seg-opt-sobel">
                        <label>
                            Ambang Gradien Tepi (Edge Threshold):
                            <span class="val-display" id="disp_edge"><?php echo $seg_edge_thresh; ?></span>
                        </label>
                        <input type="range" name="seg_edge_thresh" min="10" max="150" value="<?php echo $seg_edge_thresh; ?>" oninput="document.getElementById('disp_edge').innerText = this.value">
                        <span class="note">Nilai lebih rendah mendeteksi lebih banyak kontur halus; nilai tinggi hanya tepi tulang tegas.</span>
                    </div>

                    <div class="slider-item">
                        <label>Mode Visualisasi Output:</label>
                        <select name="seg_output">
                            <option value="overlay" <?php echo ($seg_output === 'overlay') ? 'selected' : ''; ?>>Overlay Berwarna (Highlight di atas X-Ray)</option>
                            <option value="mask" <?php echo ($seg_output === 'mask') ? 'selected' : ''; ?>>Mask / Label Segmentasi (Biner / Klaster)</option>
                            <option value="isolated" <?php echo ($seg_output === 'isolated') ? 'selected' : ''; ?>>Ekstraksi ROI (Latar Belakang Dihilangkan)</option>
                        </select>
                    </div>
                </div>

                <button type="submit" name="submit">Proses Gambar</button>
            </div>

            <!-- KOLOM PREVIEW HASIL -->
            <div class="col">
                <span class="section-label">3. Hasil Visualisasi</span>
                
                <?php if ($file_hasil != ""): ?>
                    <div class="preview-box">
                        <label>
                            <b>Hasil Akhir</b>
                            <span class="badge" style="background:#dcfce7; color:#15803d;">
                                <?php echo htmlspecialchars($nama_mode); ?>
                            </span>
                        </label>
                        <img src="<?php echo htmlspecialchars(str_replace(' ', '%20', $file_hasil)); ?>" alt="Hasil Proses">
                    </div>

                    <div class="preview-box">
                        <label>
                            <b>Citra Asli (Original)</b>
                            <?php if (strpos($file_terupload, 'test image') !== false): ?>
                                <span class="badge" style="background:#e0f2fe; color:#0369a1;">Gambar Uji Default</span>
                            <?php endif; ?>
                        </label>
                        <img src="<?php echo htmlspecialchars(str_replace(' ', '%20', $file_terupload)); ?>" alt="Asli" style="max-height: 220px; object-fit: contain;">
                    </div>
                <?php else: ?>
                    <div class="empty-preview">
                        <svg width="48" height="48" fill="none" stroke="currentColor" viewBox="0 0 24 24" style="margin: 0 auto 12px; display: block; opacity: 0.5;">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                        </svg>
                        Silakan unggah foto X-Ray dan pilih metode pemrosesan.<br>
                        Hasil perbandingan akan muncul di sini.
                    </div>
                <?php endif; ?>
            </div>
        </div>
    </form>
</div>

<script>
function updateSegUI() {
    const method = document.getElementById('seg_method').value;
    document.getElementById('seg-opt-kmeans').style.display = (method === 'kmeans') ? 'block' : 'none';
    document.getElementById('seg-opt-adaptive').style.display = (method === 'adaptive') ? 'block' : 'none';
    document.getElementById('seg-opt-sobel').style.display = (method === 'sobel') ? 'block' : 'none';

    const notes = {
        otsu: 'Otsu mencari nilai ambang optimal secara otomatis dari histogram citra.',
        kmeans: 'K-Means mengelompokkan intensitas piksel ke dalam K wilayah anatomi berbeda.',
        adaptive: 'Adaptive Thresholding menghitung ambang lokal per area untuk pencahayaan tidak merata.',
        sobel: 'Sobel mendeteksi tepi dan kontur struktur tulang/organ berdasarkan gradien intensitas.'
    };
    document.getElementById('seg_method_note').innerText = notes[method] || '';
}

function updateModeUI() {
    const selectedMode = document.querySelector('input[name="mode"]:checked').value;
    const allModes = ['clahe', 'threshold', 'both', 'segmentation', 'clahe_segmentation'];

    allModes.forEach(m => {
        const card = document.getElementById('card-' + m);
        if (card) card.classList.toggle('active', selectedMode === m);
    });

    const groupClahe = document.getElementById('group-clahe');
    const groupThreshold = document.getElementById('group-threshold');
    const groupSeg = document.getElementById('group-segmentation');

    const showClahe = (selectedMode === 'clahe' || selectedMode === 'both' || selectedMode === 'clahe_segmentation');
    const showThreshold = (selectedMode === 'threshold' || selectedMode === 'both');
    const showSeg = (selectedMode === 'segmentation' || selectedMode === 'clahe_segmentation');

    groupClahe.classList.toggle('hidden', !showClahe);
    groupThreshold.classList.toggle('hidden', !showThreshold);
    groupSeg.classList.toggle('hidden', !showSeg);

    if (showSeg) {
        updateSegUI();
    }
}

// Inisialisasi saat pertama kali load
document.addEventListener('DOMContentLoaded', function() {
    updateModeUI();
    updateSegUI();
});
</script>

</body>
</html>