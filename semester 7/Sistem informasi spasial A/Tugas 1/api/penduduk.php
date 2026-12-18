<?php
/**
 * API Endpoint: Data Penduduk per Kecamatan - Kota Surabaya
 * Sumber Utama: Open Data Pemerintah Kota Surabaya (CKAN API - Dispendukcapil)
 *               Dataset ID: f67cdc1a-e51f-41db-843b-f6a4ee5fa0e5 (Jumlah penduduk)
 * Sumber Fallback: BPS Kota Surabaya - Kota Surabaya Dalam Angka 2025
 *
 * Endpoint ini menarik data penduduk terbaru per kecamatan dari CKAN API
 * Open Data Surabaya, menyimpannya ke cache lokal (7 hari), dan menggabungkannya
 * dengan metadata luas wilayah serta koordinat pusat kecamatan.
 */

header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');

$CKAN_PACKAGE_URL = 'https://ckan.surabaya.go.id/api/3/action/package_show?id=f67cdc1a-e51f-41db-843b-f6a4ee5fa0e5';
$CACHE_DIR = __DIR__ . '/../cache/';
$CACHE_FILE = $CACHE_DIR . 'penduduk_cache.json';
$CACHE_TTL = 86400 * 7; // Cache berlaku 7 hari
$forceRefresh = isset($_GET['refresh']) || isset($_GET['force']);

// Cek cache terlebih dahulu
if (!$forceRefresh && file_exists($CACHE_FILE) && (time() - filemtime($CACHE_FILE)) < $CACHE_TTL) {
    header('X-Cache-Status: HIT');
    echo file_get_contents($CACHE_FILE);
    exit;
}

/**
 * Helper HTTP GET menggunakan cURL (dengan retry untuk koneksi tidak stabil)
 */
function fetchUrl($url, $timeout = 25, $retries = 3) {
    for ($attempt = 1; $attempt <= $retries; $attempt++) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_FOLLOWLOCATION => true,
            CURLOPT_IPRESOLVE => CURL_IPRESOLVE_V4,
            CURLOPT_CONNECTTIMEOUT => 10,
            CURLOPT_TIMEOUT => $timeout,
            CURLOPT_SSL_VERIFYPEER => false,
            CURLOPT_SSL_VERIFYHOST => false,
            CURLOPT_USERAGENT => 'SurabayaGIS-Prototype/1.0'
        ]);
        $body = curl_exec($ch);
        $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);

        if ($body !== false && $httpCode === 200 && strlen($body) > 0) {
            return $body;
        }
        if ($attempt < $retries) {
            usleep(250000); // 250ms jeda sebelum coba ulang
        }
    }
    return false;
}

/**
 * Ambil & agregasi data penduduk per kecamatan dari CKAN Open Data Surabaya
 */
function fetchPendudukFromCkan($packageUrl) {
    $pkgRaw = fetchUrl($packageUrl, 15);
    if ($pkgRaw === false) {
        return null;
    }

    $pkg = json_decode($pkgRaw, true);
    if (!is_array($pkg) || empty($pkg['success']) || empty($pkg['result']['resources'])) {
        return null;
    }

    // Ambil resource CSV terbaru (elemen terakhir berformat CSV)
    $csvResources = array_values(array_filter($pkg['result']['resources'], function ($r) {
        $format = strtoupper($r['format'] ?? '');
        $url = strtolower($r['url'] ?? '');
        return $format === 'CSV' && substr($url, -4) === '.csv';
    }));

    if (empty($csvResources)) {
        return null;
    }

    $latestResource = end($csvResources);
    $csvUrl = $latestResource['url'];
    $csvRaw = fetchUrl($csvUrl, 20);
    if ($csvRaw === false) {
        return null;
    }

    $lines = explode("\n", trim($csvRaw));
    if (count($lines) < 2) {
        return null;
    }

    $header = str_getcsv(array_shift($lines), ';');
    $colCount = count($header);
    if ($colCount < 4) {
        return null;
    }

    // Kolom 0: nama_kecamatan, Kolom 1: nama_kelurahan,
    // Kolom 2..(colCount-2): kelompok usia L/P, Kolom terakhir: jumlah_kk
    $kecMap = [];
    foreach ($lines as $line) {
        if (trim($line) === '') {
            continue;
        }
        $row = str_getcsv($line, ';');
        if (count($row) < 3) {
            continue;
        }

        $rawKec = trim($row[0]);
        $kecName = trim(preg_replace('/^Kec\.\s*/i', '', $rawKec));
        if ($kecName === '') {
            continue;
        }

        $pop = 0;
        for ($i = 2; $i < $colCount - 1; $i++) {
            $pop += (int)($row[$i] ?? 0);
        }

        $key = strtolower($kecName);
        if (!isset($kecMap[$key])) {
            $kecMap[$key] = [
                'nama' => $kecName,
                'penduduk' => 0,
                'kelurahan' => 0
            ];
        }
        $kecMap[$key]['penduduk'] += $pop;
        $kecMap[$key]['kelurahan'] += 1;
    }

    if (count($kecMap) < 25) {
        return null;
    }

    // Ekstrak tahun dari nama file (misal data-3200-5487-237-6-2026.csv -> 2026)
    $tahun = (int)date('Y');
    if (preg_match('/-(\d{4})\.csv$/i', $csvUrl, $m)) {
        $tahun = (int)$m[1];
    }

    return [
        'tahun' => $tahun,
        'resource_url' => $csvUrl,
        'kecamatan' => $kecMap
    ];
}

// Data referensi kecamatan (luas wilayah km², koordinat pusat, & fallback penduduk BPS 2025)
$data = [
    "sumber" => "BPS Kota Surabaya - Kota Surabaya Dalam Angka 2025 (Fallback)",
    "tahun" => 2025,
    "satuan_penduduk" => "jiwa",
    "satuan_luas" => "km²",
    "kota" => "Surabaya",
    "kecamatan" => [
        [
            "nama" => "Tegalsari",
            "penduduk" => 98300,
            "luas" => 4.29,
            "kelurahan" => 5,
            "lat" => -7.2756,
            "lon" => 112.7378
        ],
        [
            "nama" => "Genteng",
            "penduduk" => 58700,
            "luas" => 1.73,
            "kelurahan" => 5,
            "lat" => -7.2644,
            "lon" => 112.7461
        ],
        [
            "nama" => "Bubutan",
            "penduduk" => 97300,
            "luas" => 3.86,
            "kelurahan" => 5,
            "lat" => -7.2503,
            "lon" => 112.7281
        ],
        [
            "nama" => "Simokerto",
            "penduduk" => 92700,
            "luas" => 2.59,
            "kelurahan" => 5,
            "lat" => -7.2456,
            "lon" => 112.7536
        ],
        [
            "nama" => "Pabean Cantian",
            "penduduk" => 74500,
            "luas" => 6.80,
            "kelurahan" => 5,
            "lat" => -7.2260,
            "lon" => 112.7357
        ],
        [
            "nama" => "Semampir",
            "penduduk" => 182400,
            "luas" => 8.76,
            "kelurahan" => 5,
            "lat" => -7.2185,
            "lon" => 112.7485
        ],
        [
            "nama" => "Krembangan",
            "penduduk" => 115300,
            "luas" => 8.34,
            "kelurahan" => 5,
            "lat" => -7.2285,
            "lon" => 112.7295
        ],
        [
            "nama" => "Kenjeran",
            "penduduk" => 181300,
            "luas" => 7.77,
            "kelurahan" => 4,
            "lat" => -7.2240,
            "lon" => 112.7750
        ],
        [
            "nama" => "Bulak",
            "penduduk" => 47100,
            "luas" => 6.72,
            "kelurahan" => 4,
            "lat" => -7.2422,
            "lon" => 112.7944
        ],
        [
            "nama" => "Tambaksari",
            "penduduk" => 227000,
            "luas" => 8.99,
            "kelurahan" => 8,
            "lat" => -7.2583,
            "lon" => 112.7647
        ],
        [
            "nama" => "Gubeng",
            "penduduk" => 133800,
            "luas" => 7.99,
            "kelurahan" => 6,
            "lat" => -7.2778,
            "lon" => 112.7561
        ],
        [
            "nama" => "Rungkut",
            "penduduk" => 121900,
            "luas" => 21.08,
            "kelurahan" => 6,
            "lat" => -7.3228,
            "lon" => 112.7706
        ],
        [
            "nama" => "Tenggilis Mejoyo",
            "penduduk" => 59000,
            "luas" => 5.52,
            "kelurahan" => 5,
            "lat" => -7.3178,
            "lon" => 112.7531
        ],
        [
            "nama" => "Gunung Anyar",
            "penduduk" => 61600,
            "luas" => 9.71,
            "kelurahan" => 4,
            "lat" => -7.3417,
            "lon" => 112.7803
        ],
        [
            "nama" => "Sukolilo",
            "penduduk" => 115100,
            "luas" => 23.69,
            "kelurahan" => 7,
            "lat" => -7.2939,
            "lon" => 112.7892
        ],
        [
            "nama" => "Mulyorejo",
            "penduduk" => 87600,
            "luas" => 14.21,
            "kelurahan" => 6,
            "lat" => -7.2678,
            "lon" => 112.7903
        ],
        [
            "nama" => "Sawahan",
            "penduduk" => 199300,
            "luas" => 6.93,
            "kelurahan" => 6,
            "lat" => -7.2811,
            "lon" => 112.7222
        ],
        [
            "nama" => "Wonokromo",
            "penduduk" => 155000,
            "luas" => 8.47,
            "kelurahan" => 6,
            "lat" => -7.2989,
            "lon" => 112.7381
        ],
        [
            "nama" => "Karangpilang",
            "penduduk" => 75600,
            "luas" => 9.23,
            "kelurahan" => 4,
            "lat" => -7.3320,
            "lon" => 112.6930
        ],
        [
            "nama" => "Dukuh Pakis",
            "penduduk" => 59500,
            "luas" => 9.94,
            "kelurahan" => 4,
            "lat" => -7.2928,
            "lon" => 112.7094
        ],
        [
            "nama" => "Wiyung",
            "penduduk" => 75400,
            "luas" => 12.46,
            "kelurahan" => 4,
            "lat" => -7.3156,
            "lon" => 112.6928
        ],
        [
            "nama" => "Gayungan",
            "penduduk" => 44000,
            "luas" => 6.07,
            "kelurahan" => 4,
            "lat" => -7.3289,
            "lon" => 112.7278
        ],
        [
            "nama" => "Wonocolo",
            "penduduk" => 80000,
            "luas" => 6.77,
            "kelurahan" => 5,
            "lat" => -7.3194,
            "lon" => 112.7389
        ],
        [
            "nama" => "Jambangan",
            "penduduk" => 54200,
            "luas" => 4.19,
            "kelurahan" => 4,
            "lat" => -7.3261,
            "lon" => 112.7156
        ],
        [
            "nama" => "Tandes",
            "penduduk" => 91900,
            "luas" => 11.07,
            "kelurahan" => 6,
            "lat" => -7.2556,
            "lon" => 112.6831
        ],
        [
            "nama" => "Sukomanunggal",
            "penduduk" => 104800,
            "luas" => 9.23,
            "kelurahan" => 6,
            "lat" => -7.2694,
            "lon" => 112.7008
        ],
        [
            "nama" => "Asemrowo",
            "penduduk" => 48000,
            "luas" => 15.44,
            "kelurahan" => 3,
            "lat" => -7.2417,
            "lon" => 112.6969
        ],
        [
            "nama" => "Benowo",
            "penduduk" => 73300,
            "luas" => 26.37,
            "kelurahan" => 4,
            "lat" => -7.2333,
            "lon" => 112.6556
        ],
        [
            "nama" => "Pakal",
            "penduduk" => 62700,
            "luas" => 22.07,
            "kelurahan" => 5,
            "lat" => -7.2483,
            "lon" => 112.6261
        ],
        [
            "nama" => "Lakarsantri",
            "penduduk" => 64100,
            "luas" => 18.99,
            "kelurahan" => 6,
            "lat" => -7.2917,
            "lon" => 112.6456
        ],
        [
            "nama" => "Sambikerep",
            "penduduk" => 67900,
            "luas" => 23.68,
            "kelurahan" => 4,
            "lat" => -7.2761,
            "lon" => 112.6611
        ]
    ]
];

// Coba tarik data terbaru dari Open Data Pemkot Surabaya (CKAN API)
$ckanResult = fetchPendudukFromCkan($CKAN_PACKAGE_URL);
$cacheStatus = 'FALLBACK';

if ($ckanResult !== null) {
    $data['sumber'] = 'Open Data Pemkot Surabaya (Dispendukcapil) via CKAN API';
    $data['tahun'] = $ckanResult['tahun'];
    $data['resource_url'] = $ckanResult['resource_url'];

    foreach ($data['kecamatan'] as &$kec) {
        $key = strtolower($kec['nama']);
        if (isset($ckanResult['kecamatan'][$key])) {
            $kec['penduduk'] = $ckanResult['kecamatan'][$key]['penduduk'];
            $kec['kelurahan'] = $ckanResult['kecamatan'][$key]['kelurahan'];
        }
    }
    unset($kec);
    $cacheStatus = 'MISS';
}

// Hitung total
$totalPenduduk = 0;
$totalLuas = 0;
foreach ($data['kecamatan'] as $kec) {
    $totalPenduduk += $kec['penduduk'];
    $totalLuas += $kec['luas'];
}
$data['total_penduduk'] = $totalPenduduk;
$data['total_luas'] = round($totalLuas, 2);
$data['jumlah_kecamatan'] = count($data['kecamatan']);

$jsonOutput = json_encode($data, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);

// Simpan ke cache jika berhasil menarik dari CKAN
if ($ckanResult !== null) {
    if (!is_dir($CACHE_DIR)) {
        mkdir($CACHE_DIR, 0755, true);
    }
    file_put_contents($CACHE_FILE, $jsonOutput);
}

header('X-Cache-Status: ' . $cacheStatus);
echo $jsonOutput;
