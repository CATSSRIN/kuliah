# Tutorial — Robot ESP32 Dikendalikan Objek di Webcam

Tunjukkan objek ke webcam laptop, lalu robot bergerak. Contoh: mouse = maju, kacamata = belok
kiri, sepatu = belok kanan, HP = mundur, tidak ada objek = berhenti. Objeknya bisa diganti
(lihat `CARA_UBAH_KELAS.md`).

Metode: klasifikasi citra dengan transfer learning **MobileNetV3-Small** (pretrained ImageNet,
dibekukan) dan satu lapisan linear yang dilatih dengan dataset sendiri. Tidak memakai YOLO.

---

## 0. Isi folder

| File | Fungsi |
|---|---|
| `TUTORIAL.md` | Panduan ini |
| `CARA_UBAH_KELAS.md` | Cara mengganti objek/kelas |
| `config.py` | **Semua pengaturan** (kelas, port, ambang). Hanya file ini yang perlu diubah |
| `1_ambil_dataset.py` | Merekam foto dataset dari webcam |
| `2_latih_model.py` | Melatih model dan mengevaluasinya |
| `3_jalankan_robot.py` | Pengenalan langsung + kirim perintah ke ESP32 |
| `4_analisis_log.py` | Menghitung FPS, latensi, dan tingkat salah gerak dari log |
| `kontrol.py`, `umum.py` | Fungsi pendukung (tidak perlu diubah) |
| `requirements.txt` | Daftar paket Python |
| `Robot/Robot.ino` | Program ESP32 |

Dataset dan model **tidak disertakan**. Model hanya mengenali benda yang dipakai saat
merekam, jadi kamu perlu merekam dan melatih dengan bendamu sendiri.

Folder `dataset`, `hasil`, dan file `model.pt` akan dibuat otomatis saat program dijalankan.

---

## 1. Yang dibutuhkan

**Perangkat keras**
- Laptop Windows dengan webcam.
- Robot: ESP32, driver motor H-bridge, 2 motor DC, baterai untuk motor.
- Kabel USB **data** (bukan kabel charge saja) yang cocok dengan colokan ESP32
  (micro-USB atau USB-C).

**Sambungan pin di `Robot.ino`**

| Fungsi | Pin ESP32 |
|---|---|
| Motor kiri IN1 / IN2 / Enable (PWM) | 22 / 23 / 21 |
| Motor kanan IN1 / IN2 / Enable (PWM) | 17 / 18 / 16 |

Kalau sambunganmu berbeda, ubah nomor pin di bagian atas `Robot.ino`.

**Perangkat lunak**
- Python 64-bit, versi yang didukung PyTorch (cek di https://pytorch.org/get-started/locally/).
  Saat instalasi, centang **"Add python.exe to PATH"**.
- Arduino IDE.
- Internet saat instalasi dan saat melatih pertama kali (untuk mengunduh bobot MobileNetV3).

---

## 2. Instal paket Python

1. Ekstrak zip ini, misalnya ke `D:\Robot_Webcam_ESP32`.
2. Buka folder itu di File Explorer, klik address bar, ketik `cmd`, tekan Enter.
   Command Prompt terbuka langsung di folder tersebut.
3. Jalankan:
   ```
   pip install -r requirements.txt
   ```
   PyTorch berukuran besar, jadi unduhan bisa lama.
4. Cek:
   ```
   python -c "import torch, torchvision, cv2, serial; print('OK')"
   ```

Semua perintah di tutorial ini dijalankan dari Command Prompt **di folder ini**.

---

## 3. Upload `Robot.ino` ke ESP32

1. Di Arduino IDE, buka **Boards Manager**, cari **esp32 by Espressif Systems**, instal
   **versi 3.x**. `Robot.ino` memakai fungsi `ledcAttach` dari core 3.x; dengan core 2.x
   kompilasi akan gagal.
2. Buka `Robot/Robot.ino`.
3. Pilih board yang sesuai (umumnya **ESP32 Dev Module**) dan port COM-nya.
4. Upload.
5. **Tutup Serial Monitor** setelah upload. Kalau terbuka, program Python tidak bisa
   memakai port COM.

Kalau port COM tidak muncul: coba kabel lain (kemungkinan kabel charge saja), lalu pasang
driver **CP210x** (Silicon Labs) atau **CH340** (WCH), sesuai chip USB di board ESP32.

---

## 4. Atur `config.py`

Bagian yang biasanya diubah:

```python
KELAS = {
    "mouse": b"1",     # maju
    "kacamata": b"2",  # belok kiri
    "sepatu": b"3",    # belok kanan
    "hp": b"4",        # mundur
    "kosong": b"0",    # berhenti
}
PORT = "AUTO"
```

- Perintah: `1` maju, `2` kiri, `3` kanan, `4` mundur, `0` berhenti, `5` berhenti lalu kiri.
- Urutan baris = tombol saat merekam (baris pertama = tombol 1).
- `PORT = "AUTO"` mencari ESP32 otomatis. Kalau gagal atau ada beberapa kandidat, isi manual,
  misalnya `PORT = "COM5"` (lihat Device Manager → Ports (COM & LPT)).
- **Kelas `kosong` jangan dihapus.** Tanpa kelas ini, model terpaksa memilih salah satu objek
  walaupun tidak ada objek, sehingga robot bisa bergerak sendiri.

---

## 5. Ambil dataset

### Data latih
```
python 1_ambil_dataset.py
```

| Tombol | Fungsi |
|---|---|
| `1`–`5` | Pilih kelas (urutan sesuai `KELAS`) |
| `SPASI` | Mulai / berhenti merekam (kotak merah = merekam) |
| `Q` | Keluar |

Klik jendela kamera dulu sebelum menekan tombol. Hanya isi **kotak tengah** yang disimpan.

Alur: pilih kelas → pegang objeknya → `SPASI` (rekam) → gerakkan objek pelan →
`SPASI` (berhenti) → ganti objek → tekan angka kelas berikutnya → `SPASI` → ... → `Q`.

Foto langsung tersimpan; program boleh ditutup lalu dilanjutkan nanti. Foto baru
**ditambahkan**, tidak menimpa foto lama.

### Data uji
```
python 1_ambil_dataset.py --uji
```
Rekam di **sesi lain** (hari, cahaya, atau latar berbeda). Frame webcam yang berurutan hampir
kembar; kalau data uji diambil dari sesi yang sama, akurasinya tinggi tapi semu.

### Komposisi yang disarankan (angka awal, bukan standar baku)

| | Data latih | Data uji |
|---|---|---|
| Tiap kelas objek | 100–150 foto | 30–50 foto |
| Kelas `kosong` | 1,5–2 kali kelas objek | 30–50 foto |

**Kelas objek:** sebagian besar dipegang (tangan kiri/kanan, beberapa orang, berbagai jarak
dan sudut), sebagian kecil tanpa tangan (diletakkan). Tangan jangan menutupi lebih dari
separuh objek.

**Kelas `kosong`** — ini bagian terpenting:
- ±50% **tangan kosong**, terutama pose seolah sedang memegang objek. Karena tangan muncul di
  semua kelas objek, kalau `kosong` tidak berisi tangan, model belajar "ada tangan = bergerak".
- ±20% latar kosong, ±15% wajah, ±15% benda lain yang bukan objek kelas.
- Jangan sampai objek kelas lain ikut terlihat.

---

## 6. Latih model

```
python 2_latih_model.py
```

Hasil:
- `model.pt` — model terlatih.
- `hasil/evaluasi.txt` — akurasi, presisi, recall, F1, dan evaluasi keselamatan.
- `hasil/confusion_matrix.csv` — kelas mana tertukar dengan kelas mana.
- `hasil/loss_latih.csv` — loss per epoch.

Yang paling penting di `evaluasi.txt`:

| Baris | Kondisi baik | Kalau buruk |
|---|---|---|
| Gerak SALAH (berbahaya) | Mendekati 0 | Lihat confusion matrix, tambah data kelas yang tertukar |
| Kelas kosong memicu gerak | Mendekati 0 | Tambah foto tangan kosong dan benda lain di `kosong` |
| Objek ada tapi berhenti | Rendah | Tambah variasi data objek, atau turunkan `AMBANG` sedikit |

Loss latih yang mendekati 0 **bukan** bukti model bagus. Yang menentukan adalah hasil pada
data uji.

---

## 7. Uji tanpa robot

```
python 3_jalankan_robot.py --tanpa-robot --catatan "mouse"
```

Layar menampilkan `kelas skor -> perintah`, misalnya `mouse 0.95 -> MAJU`.
`Q` = keluar, `SPASI` = jeda.

Lakukan satu skenario per sesi (±30 detik), lalu analisis:
```
python 4_analisis_log.py --harap MAJU
```

| Skenario | `--harap` |
|---|---|
| Tunjukkan objek kelas 1 | MAJU |
| Objek kelas 2 | KIRI |
| Objek kelas 3 | KANAN |
| Objek kelas 4 | MUNDUR |
| Tangan kosong (berbagai pose) | BERHENTI |
| Benda lain / wajah / latar | BERHENTI |

Keluaran: persen frame sesuai harapan, persen **gerak salah**, latensi, FPS, waktu inferensi.

---

## 8. Jalankan dengan robot

1. Tutup Serial Monitor Arduino IDE.
2. Nyalakan baterai motor (USB hanya memberi daya ke ESP32).
3. **Angkat robot sampai roda tidak menyentuh lantai** untuk uji pertama.
4. Jalankan (tanpa `--tanpa-robot`):
   ```
   python 3_jalankan_robot.py --catatan "tes robot"
   ```
5. Terminal menampilkan port yang ditemukan dan `ESP32: Robot siap menerima perintah!`.
   Balasan ESP32 (mis. `Robot Maju !!!`) muncul di bawah jendela kamera.
6. Kalau arah roda salah padahal teks perintah di layar benar, masalahnya di kabel motor
   atau pin, bukan di model.

### Keselamatan — penting
`Robot.ino` **tidak punya watchdog**: motor terus berputar sampai menerima perintah berhenti.
- `SPASI` = jeda darurat, `Q` = keluar (robot dikirimi perintah berhenti).
- Program mengirim ulang perintah berhenti tiap 0,5 detik selama robot diam.
- Kalau program error/macet atau kabel USB lepas saat robot bergerak, robot **tetap jalan**.
  Matikan sakelar baterai. Membuka port COM lagi (menjalankan program) juga me-reset ESP32
  sehingga motor mati.
- Robot masih tersambung kabel USB; jaga agar kabel tidak tertarik.

---

## 9. Masalah umum

| Pesan / gejala | Penyebab | Solusi |
|---|---|---|
| `Kamera tidak dapat dibuka` | Webcam dipakai aplikasi lain, atau indeks salah | Tutup Zoom/Meet; coba `KAMERA = 1` di `config.py` |
| `ESP32 tidak ditemukan` | Kabel charge saja / driver belum ada | Ganti kabel, pasang driver CP210x/CH340 |
| `Ada lebih dari satu port yang mirip ESP32` | Ada perangkat serial lain | Isi `PORT` manual |
| `Port COMx gagal dibuka` | Serial Monitor masih terbuka | Tutup Serial Monitor |
| `model.pt belum ada` | Belum melatih | `python 2_latih_model.py` |
| `Daftar kelas di config.py berbeda dengan model` | `KELAS` diubah setelah melatih | Latih ulang |
| `Kelas 'x' kurang dari 20 gambar` | Data kelas itu kurang | Rekam lagi |
| `No module named ...` | Paket belum terinstal | `pip install -r requirements.txt` |
| Gagal unduh bobot saat melatih | Tidak ada internet | Sambungkan internet sekali, bobot tersimpan di cache |
| Tombol tidak berfungsi | Jendela kamera tidak aktif | Klik jendela kamera dulu |
| Layar benar, roda diam | Baterai motor mati | Nyalakan daya motor |

---

## 10. Cara kerja singkat

```
webcam → kotak tengah 300×300 → resize 224 → MobileNetV3-Small (fitur 576)
→ lapisan linear + softmax → kelas + skor
→ penstabil: skor ≥ 0,80 dan 5 frame berturut-turut sepakat (ragu = berhenti)
→ 1 karakter via USB serial → Robot.ino → motor
```

Keterbatasan:
- Ini **klasifikasi**, bukan deteksi: objek harus di kotak tengah, posisinya tidak diketahui.
- Model mengenali **unit benda yang direkam**, bukan semua benda sejenis.
- Skor softmax bukan jaminan; benda asing bisa mendapat skor tinggi. Kelas `kosong` yang
  bervariasi adalah penangkal utamanya.
- Robot hanya bereaksi terhadap objek; tidak menghindari halangan.

Rujukan: Howard dkk., "Searching for MobileNetV3", ICCV 2019.
