# X-Ray Processor Web Application (CLAHE, Thresholding & Image Segmentation)

Aplikasi web pengolahan citra medis berbasis **PHP Native + Ekstensi GD** yang dirancang untuk peningkatan kualitas citra X-Ray (Enhancement), binarisasi (Thresholding), dan segmentasi anatomi otomatis tanpa ketergantungan pada pustaka visi komputer eksternal (seperti OpenCV atau Python backend).

## Daftar Berkas Program

1. `../index.php` (Utama — Full Pipeline)
   - Mendukung **5 Mode Pemrosesan**:
     1. **Hanya CLAHE**: Peningkatan kontras lokal adaptif menggunakan *base contrast stretch* (`IMG_FILTER_CONTRAST, -20`) dan *Unsharp Masking* berbasis *Gaussian Blur* iteratif dengan parameter *Amount* (`10–100`) dan *Radius* (`1–10`).
     2. **Hanya Thresholding**: Segmentasi biner global (*Binary* dan *Binary Inverted*) dengan ambang batas manual (`0–255`).
     3. **CLAHE + Thresholding**: Pipeline berurutan peningkatan kontras lokal terlebih dahulu diikuti binarisasi.
     4. **Hanya Segmentasi**: Menyediakan **4 Metode Segmentasi**:
        - **Otsu's Method**: Pencarian ambang batas optimal otomatis dengan memaksimalkan varians antar-kelas (*between-class variance*).
        - **K-Means Clustering**: Pengelompokan intensitas berbasis histogram 256-bin menjadi $K \in [2, 5]$ wilayah anatomi.
        - **Adaptive Mean Thresholding**: Ambang batas lokal berbasis rata-rata lingkungan piksel (Gaussian neighborhood) dan offset konstanta $C$.
        - **Sobel Edge / Contour Segmentation**: Deteksi tepi menggunakan konvolusi kernel Sobel $3 \times 3$ arah horizontal ($G_x$) dan vertikal ($G_y$).
        - Dilengkapi 3 mode visualisasi: **Overlay Berwarna**, **Mask/Label**, dan **Ekstraksi ROI (Isolated)**.
     5. **CLAHE + Segmentasi**: Peningkatan kontras adaptif sebelum segmentasi otomatis.
2. `../react-xray.php`
   - Varian antarmuka alternatif dengan latar belakang interaktif `particles.js` untuk mode peningkatan kontras adaptif (Unsharp Masking).
3. `benchmark.php`
   - Skrip CLI PHP untuk menjalankan pengujian otomatis terhadap seluruh citra uji (`../4_Data/input/`) pada semua mode dan mencatat waktu eksekusi serta metadata hasil (`Otsu T`, `K-Means centroids`, persentase area tersegmentasi).
4. `analyze_metrics.py`
   - Skrip Python untuk menghitung metrik evaluasi kuantitatif (Mean Intensity, RMS Contrast/Std Dev, Shannon Entropy, Sobel Gradient Mean, PSNR, SSIM) serta menghasilkan grafik dan grid perbandingan visual ke `../4_Data/charts/`.

## Cara Menjalankan Aplikasi Web

### Prasyarat
- PHP 8.x dengan ekstensi `gd` aktif (`extension=gd` di `php.ini`, atau jalankan dengan flag `-d extension=gd`).
- Browser web modern.

### Langkah Menjalankan (Server Lokal PHP)
Jalankan perintah berikut dari direktori `EAS/`:

```powershell
php -d extension=gd -S localhost:8000
```

Kemudian buka browser ke:
- `http://localhost:8000/index.php` (Versi Utama Lengkap)
- `http://localhost:8000/react-xray.php` (Versi Particles UI)

### Menjalankan Benchmark & Analisis Metrik
```powershell
php -d extension=gd "3_Program/benchmark.php"
python "3_Program/analyze_metrics.py"
```
