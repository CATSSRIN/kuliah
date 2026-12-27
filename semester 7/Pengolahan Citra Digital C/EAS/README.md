# Kelengkapan EAS Pengolahan Citra Digital C

**Mahasiswa:** Caezarlov Nugraha (`23081010182`)  
**Program Studi:** Informatika — Fakultas Ilmu Komputer, UPN "Veteran" Jawa Timur  

Sesuai ketentuan pada `ketentuan.md`, seluruh 4 komponen pengumpulan telah dilengkapi dalam folder berikut:

1. **`1_Laporan/`**
   - `Laporan_EAS_PCD_C_Caezarlov_Nugraha_23081010182.docx`
   - `Laporan_EAS_PCD_C_Caezarlov_Nugraha_23081010182.pdf`
   - Laporan lengkap (18 halaman): Halaman Sampul, Kata Pengantar, Daftar Isi/Gambar/Tabel, Bab I Pendahuluan, Bab II Tinjauan Pustaka (persamaan Word Equation OMML), Bab III Perancangan & Implementasi Sistem, Bab IV Pengujian & Analisis Hasil (68 eksperimen nyata), Bab V Kesimpulan & Saran, Daftar Pustaka, dan Lampiran.

2. **`2_Draft_Paper/`**
   - `Draft_Paper_JATI_2027_Caezarlov_Nugraha_23081010182.docx`
   - `Draft_Paper_JATI_2027_Caezarlov_Nugraha_23081010182.pdf`
   - Disusun langsung menggunakan templat resmi `template jurnal/Template JATI 2027.docx` (7 halaman A4 dua kolom; memenuhi batas 6–8 lembar), dilengkapi Judul & Abstrak Indonesia/Inggris, Word Equation OMML, Tabel Times New Roman, Gambar & Grafik perbandingan, Deklarasi, serta 18 referensi IEEE tahun 2022–2026 ber-DOI terverifikasi.
   - *Catatan sebelum submit ke jurnal:* Mohon isi kolom **Nomor WA** pada tabel administrasi di halaman 1 dan verifikasi alamat email (`23081010182@student.upnjatim.ac.id`).

3. **`3_Program/`** (serta berkas asli di root `EAS/`)
   - `index.php` — Aplikasi web utama PHP GD Native (5 mode pemrosesan: CLAHE, Thresholding, CLAHE+Thresholding, Segmentasi [Otsu, K-Means, Adaptive Mean, Sobel Edge], dan CLAHE+Segmentasi).
   - `react-xray.php` — Varian antarmuka dengan animasi `particles.js`.
   - `benchmark.php` & `analyze_metrics.py` — Skrip pengujian otomatis dan perhitungan metrik evaluasi.
   - `run_app.bat` & `README.md` — Skrip dan panduan menjalankan aplikasi (`php -d extension=gd -S localhost:8000`).

4. **`4_Data/`** (serta `test image/` & `uploads/`)
   - `input/` — 4 citra X-Ray uji (`normal.jpeg`, `pneumonia.jpeg`, `non_fractured.jpg`, `im_0003_0001.jpeg`).
   - `output/` — 68 citra hasil pemrosesan seluruh kombinasi mode dan parameter.
   - `charts/` — 6 grafik dan grid perbandingan visual beresolusi tinggi (`fig0`–`fig5`).
   - `hasil_eksperimen_lengkap.csv` & `.json`, `benchmark_php_results.json` — Data metrik kuantitatif lengkap (Mean, RMS Contrast, Shannon Entropy, Sobel Gradient, PSNR, SSIM, Execution Time, Otsu T, K-Means Centroids, Area ROI %).
