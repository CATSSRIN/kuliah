# Cara Mengubah Kelas (Objek)

Contoh: mengganti mouse menjadi botol, atau mengganti semua objek. Yang diubah hanya
`config.py`. Program lain membaca daftar kelas dari file itu.

---

## Langkah 1 — Simpan hasil lama (opsional, disarankan)

`model.pt` dan isi folder `hasil` akan **tertimpa** saat pelatihan berikutnya.
Kalau hasil lama masih dibutuhkan (untuk laporan atau perbandingan), salin dulu:

```
mkdir arsip_v1
copy model.pt arsip_v1\
xcopy hasil arsip_v1\hasil\ /E /I
```

## Langkah 2 — Ubah `KELAS` di `config.py`

Buka `config.py`, ganti bagian `KELAS`. Contoh semua objek diganti:

```python
KELAS = {
    "botol": b"1",     # botol    -> maju
    "gelas": b"2",     # gelas    -> belok kiri
    "buku": b"3",      # buku     -> belok kanan
    "dompet": b"4",    # dompet   -> mundur
    "kosong": b"0",    # tidak ada objek -> berhenti
}
```

Aturan:

| Aturan | Alasan |
|---|---|
| Nama kelas huruf kecil, tanpa spasi (pakai `_`), tidak boleh kembar | Nama dipakai sebagai nama folder dataset |
| Urutan baris = tombol saat merekam (baris pertama = tombol 1) | `1_ambil_dataset.py` membaca urutan ini |
| Maksimal 9 kelas | Tombol 1–9 |
| Perintah hanya `b"0"`–`b"5"` | Hanya itu yang dikenali `Robot.ino` (lihat komentar di `config.py`) |
| Dua kelas boleh memakai perintah yang sama | Mis. dua objek sama-sama berarti berhenti |
| **Pertahankan kelas `kosong` → `b"0"`** | Tanpa kelas ini model terpaksa memilih salah satu objek walau tidak ada objek, dan robot bisa bergerak sendiri |

## Langkah 3 — Bereskan dataset lama

Folder dataset ada di `dataset\latih\<nama_kelas>` dan `dataset\uji\<nama_kelas>`.

- **Kelas yang dihapus** (mis. `mouse`): foldernya boleh dibiarkan. Hanya kelas yang ada
  di `KELAS` yang dibaca saat pelatihan. Agar rapi, pindahkan ke folder arsip.
- **Kelas dengan nama sama tapi objek berbeda**: foldernya **wajib dikosongkan**. Kalau
  tidak, foto objek lama tercampur dengan objek baru di kelas yang sama.
- **Kelas `kosong` boleh dipakai ulang, dengan satu syarat penting:** periksa apakah ada
  foto **objek baru** di dalamnya. Contoh: dulu botol dipakai sebagai "benda lain" di kelas
  `kosong`. Kalau sekarang botol menjadi kelas sendiri, foto-foto botol di `kosong` harus
  dihapus. Kalau tidak, model menerima dua label yang saling bertentangan untuk objek yang
  sama. Kalau ragu, rekam ulang kelas `kosong` dari awal.
- Setelah itu, tambahkan ke kelas `kosong` benda-benda yang **dulu** menjadi kelas tetapi
  sekarang bukan (mis. mouse), supaya model belajar bahwa benda itu berarti berhenti.

## Langkah 4 — Rekam dataset baru

```
python 1_ambil_dataset.py          (data latih)
python 1_ambil_dataset.py --uji    (data uji, di sesi lain)
```

Pastikan nama kelas di pojok kiri atas jendela sudah nama yang baru. Kalau masih nama
lama, `config.py` belum tersimpan.

Target: 100–150 foto latih per kelas objek, kelas `kosong` 1,5–2 kali lebih banyak
(separuhnya tangan kosong), data uji 30–50 per kelas. Angka ini titik awal, bukan standar.

## Langkah 5 — Latih ulang

```
python 2_latih_model.py
```

Lalu periksa `hasil\evaluasi.txt` dan `hasil\confusion_matrix.csv`.

## Langkah 6 — Uji

```
python 3_jalankan_robot.py --tanpa-robot --catatan "botol"
python 4_analisis_log.py --harap MAJU
```

Setelah aman, uji dengan robot (roda diangkat dulu):

```
python 3_jalankan_robot.py --catatan "robot botol"
```

---

## Pesan error yang mungkin muncul

| Pesan | Penyebab | Solusi |
|---|---|---|
| `Daftar kelas di config.py berbeda dengan model. Latih ulang.` | `KELAS` sudah diubah tapi `model.pt` masih model lama | Jalankan `2_latih_model.py` |
| `Kelas 'botol' kurang dari 20 gambar.` | Data latih kelas itu belum direkam atau terlalu sedikit | Rekam lagi kelas tersebut |
| `Data uji kosong, evaluasi dilewati.` | Belum merekam `--uji` | Jalankan `1_ambil_dataset.py --uji` lalu latih ulang |
| `KeyError` saat menjalankan robot | Perintah di `KELAS` bukan `b"0"`–`b"5"` | Perbaiki perintah di `config.py` |

## Memilih objek yang baik

- Bentuk dan ukuran antarobjek **berbeda jelas**. Dua benda kecil, membulat, dan berwarna
  sama (seperti mouse dan casing TWS) mudah tertukar.
- Objek **cukup besar** untuk terlihat di kotak tengah. Benda yang sangat tipis (bolpen) sulit.
- **Hindari benda yang sering muncul tanpa sengaja** di depan kamera, mis. kacamata saat
  operator berkacamata, atau HP yang tergeletak di meja.
- Model mengenali **unit benda yang direkam**, bukan semua benda sejenis. Kalau ingin klaim
  per kategori (semua botol), rekam 2–3 unit berbeda per kelas.
