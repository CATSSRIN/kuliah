<?php
/**
 * Benchmark & Dataset Generator untuk Program X-Ray Processor (index.php)
 * Menjalankan fungsi asli dari ../index.php pada seluruh citra uji dan mode pemrosesan.
 */
ini_set('memory_limit', '512M');
ini_set('max_execution_time', 600);

$indexPath = __DIR__ . '/../index.php';
$code = file_get_contents($indexPath);
$startMarker = 'function apply_clahe(';
$endMarker = '// --- PILIHAN GAMBAR UJI BAWAAN';
$posStart = strpos($code, $startMarker);
$posEnd = strpos($code, $endMarker);
if ($posStart === false || $posEnd === false) {
    fwrite(STDERR, "Gagal mengekstrak fungsi dari index.php\n");
    exit(1);
}
$functionsCode = substr($code, $posStart, $posEnd - $posStart);
eval($functionsCode);

$inputDir = __DIR__ . '/../4_Data/input';
$outputDir = __DIR__ . '/../4_Data/output';
if (!is_dir($outputDir)) mkdir($outputDir, 0777, true);

$images = array(
    'normal'        => $inputDir . '/normal.jpeg',
    'pneumonia'     => $inputDir . '/pneumonia.jpeg',
    'non_fractured' => $inputDir . '/non_fractured.jpg',
    'im_0003_0001'  => $inputDir . '/im_0003_0001.jpeg',
);

$configs = array(
    array('tag' => 'clahe_A30_R2', 'mode' => 'clahe', 'amount' => 30, 'radius' => 2, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array()),
    array('tag' => 'clahe_A50_R3', 'mode' => 'clahe', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array()),
    array('tag' => 'clahe_A80_R5', 'mode' => 'clahe', 'amount' => 80, 'radius' => 5, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array()),
    array('tag' => 'threshold_T128_bin', 'mode' => 'threshold', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array()),
    array('tag' => 'threshold_T128_inv', 'mode' => 'threshold', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary_inv', 'seg' => array()),
    array('tag' => 'both_A50R3_T128', 'mode' => 'both', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array()),
    array('tag' => 'seg_otsu_overlay', 'mode' => 'segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'otsu', 'output' => 'overlay')),
    array('tag' => 'seg_otsu_mask', 'mode' => 'segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'otsu', 'output' => 'mask')),
    array('tag' => 'seg_kmeans3_overlay', 'mode' => 'segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'kmeans', 'clusters' => 3, 'output' => 'overlay')),
    array('tag' => 'seg_kmeans3_isolated', 'mode' => 'segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'kmeans', 'clusters' => 3, 'output' => 'isolated')),
    array('tag' => 'seg_adaptive_overlay', 'mode' => 'segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'adaptive', 'block_radius' => 5, 'offset' => 5, 'output' => 'overlay')),
    array('tag' => 'seg_sobel_overlay', 'mode' => 'segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'sobel', 'edge_thresh' => 40, 'output' => 'overlay')),
    array('tag' => 'clahe_seg_otsu_overlay', 'mode' => 'clahe_segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'otsu', 'output' => 'overlay')),
    array('tag' => 'clahe_seg_otsu_mask', 'mode' => 'clahe_segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'otsu', 'output' => 'mask')),
    array('tag' => 'clahe_seg_kmeans3_overlay', 'mode' => 'clahe_segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'kmeans', 'clusters' => 3, 'output' => 'overlay')),
    array('tag' => 'clahe_seg_adaptive_overlay', 'mode' => 'clahe_segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'adaptive', 'block_radius' => 5, 'offset' => 5, 'output' => 'overlay')),
    array('tag' => 'clahe_seg_sobel_overlay', 'mode' => 'clahe_segmentation', 'amount' => 50, 'radius' => 3, 'thresh' => 128, 'ttype' => 'binary', 'seg' => array('method' => 'sobel', 'edge_thresh' => 40, 'output' => 'overlay')),
);

$results = array();
foreach ($images as $imgKey => $srcPath) {
    $info = getimagesize($srcPath);
    $w = $info[0];
    $h = $info[1];
    $inSize = filesize($srcPath);

    foreach ($configs as $cfg) {
        $outFile = $outputDir . "/{$imgKey}_{$cfg['tag']}.jpg";
        $meta = "";
        $t0 = microtime(true);
        $ok = process_xray($srcPath, $outFile, $cfg['mode'], $cfg['amount'], $cfg['radius'], $cfg['thresh'], $cfg['ttype'], $cfg['seg'], $meta);
        $elapsedMs = round((microtime(true) - $t0) * 1000, 2);

        $results[] = array(
            'image'       => $imgKey,
            'width'       => $w,
            'height'      => $h,
            'pixels'      => $w * $h,
            'input_bytes' => $inSize,
            'tag'         => $cfg['tag'],
            'mode'        => $cfg['mode'],
            'amount'      => $cfg['amount'],
            'radius'      => $cfg['radius'],
            'seg_method'  => isset($cfg['seg']['method']) ? $cfg['seg']['method'] : '-',
            'seg_output'  => isset($cfg['seg']['output']) ? $cfg['seg']['output'] : '-',
            'success'     => $ok,
            'time_ms'     => $elapsedMs,
            'output_bytes'=> file_exists($outFile) ? filesize($outFile) : 0,
            'meta'        => $meta,
            'output_path' => "4_Data/output/{$imgKey}_{$cfg['tag']}.jpg",
        );
    }
    echo "Done image: {$imgKey} ({$w}x{$h})\n";
}

$jsonPath = __DIR__ . '/../4_Data/benchmark_php_results.json';
file_put_contents($jsonPath, json_encode($results, JSON_PRETTY_PRINT));
echo "Saved " . count($results) . " benchmark records to {$jsonPath}\n";
