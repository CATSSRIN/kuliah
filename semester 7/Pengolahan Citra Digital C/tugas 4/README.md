# 📚 Tugas 4: Information Retrieval & Text Distance Metrics
## 🔍 String-Based Distance (Edit Distance) & Vector-Based Distance (Spatial & Geometric)

Repositori ini memuat implementasi lengkap sistem **Information Retrieval (IR)** berbasis metrik jarak ortografis karakter (*String-Based Distance*) dan metrik jarak spasial geometris hiperdimensi (*Vector-Based Distance*) menggunakan bahasa pemrograman **Python** dalam format **Jupyter Notebook (`.ipynb`)**.

---

## 🎯 Tujuan & Cakupan Tugas
1. **String-Based Distance (Edit Distance)**:
   - **Levenshtein Distance**: Menghitung jumlah operasi minimum (*Insertion*, *Deletion*, *Substitution*) dengan Dynamic Programming.
   - **Normalized Levenshtein Similarity**: Mengonversi nilai edit distance ke rentang $[0.0, 1.0]$.
   - **Damerau-Levenshtein Distance**: Menambahkan toleransi operasi transposisi dua karakter bersebelahan (*adjacent transposition*).
   - **Jaro & Jaro-Winkler Similarity**: Mengukur kecocokan karakter dalam jendela toleransi geser ditambah bobot kecocokan awalan (*prefix bonus*).
   - **Character N-Gram (Q-Gram) Jaccard Matching**: Mengukur irisan karakter berturutan antar-string.
2. **Vector-Based Distance (Spatial & Geometric Distance)**:
   - **Vector Space Model (VSM) & TF-IDF Vectorizer**: Transformasi korpus ke ruang fitur unigram & bigram.
   - **Cosine Similarity & Cosine Distance**: Menghitung kosinus sudut orientasi geometris $\theta$ antar vektor ($\cos(\theta) = \frac{\mathbf{q} \cdot \mathbf{d}}{\|\mathbf{q}\|_2 \|\mathbf{d}\|_2}$).
   - **Euclidean Distance ($L_2$ Norm)**: Mengukur jarak fisik spasial garis lurus dalam ruang fitur hiperdimensi ($\|\mathbf{q} - \mathbf{d}\|_2$).
   - **Manhattan Distance ($L_1$ Norm / City Block)**: Mengukur jarak perpindahan ortogonal kisi.
3. **Query String Processing & Retrieval Pipeline**:
   - Menerima string pencarian (*query*), membersihkan teks, mengekstrak karakter dan token.
   - Menghitung secara statistik **berapa dokumen** dalam korpus yang mengandung karakter/token yang dicari.
   - Mengambil (*retrieve*) kandidat dokumen yang cocok.
4. **Sistem Pemeringkatan (Multi-Metric Ranking)**:
   - Ranking berdasarkan Vector Cosine Similarity (Kesesuaian Topik Geometris).
   - Ranking berdasarkan String Jaro-Winkler / Edit Distance (Kecocokan Karakter Judul).
   - Ranking berdasarkan Euclidean Distance (Jarak Spasial Garis Lurus).
   - Ranking Hybrid (Ensemble Score gabungan bobot String dan Vektor).
5. **Analisis Justifikasi Mendalam ("Mengapa Dokumen Tersebut Berada Pada Ranking Tersebut")**:
   - Membedah secara kuantitatif operasi edit karakter.
   - Membedah kontribusi bobot TF-IDF pada perkalian titik (*dot product*) vektor.
   - Menghitung sudut derajat geometris $\theta^\circ$.
   - Menjelaskan perbandingan relatif mengapa Dokumen Peringkat #1 mengalahkan peringkat berikutnya.
6. **Visualisasi Ruang Geometris Spasial & Komparasi**:
   - Diagram batang perbandingan multi-metrik similarity.
   - Proyeksi 2D Principal Component Analysis (PCA) yang menampilkan posisi spasial Query $\mathbf{q}$ terhadap dokumen korpus.
   - Heatmap matriks Dynamic Programming Levenshtein.

---

## 📂 Struktur Berkas Direktori
```text
D:\Github\kuliah\semester 7\Pengolahan Citra Digital C\tugas 4\
├── dataset\
│   └── scrape_kompas_clean.csv                     # Dataset artikel berita Kompas.com (~35.7 MB)
├── Tugas_4_String_and_Vector_Distance_Retrieval.ipynb  # Jupyter Notebook utama (lengkap dengan seluruh output & plot)
├── generate_notebook.py                            # Script generator pembuat Jupyter Notebook secara terprogram
├── execute_nb.py                                   # Script runner eksekusi headless notebook
├── requirements.txt                                # Daftar dependensi paket Python
└── README.md                                       # Dokumentasi dan panduan lengkap proyek
```

---

## 📊 Dataset: Kompas.com News Articles
- **Sumber:** [Kaggle: Indonesian news article from Kompas.com](https://www.kaggle.com/datasets/yogaarifin/indonesian-news-article-from-kompas-com)
- **Penulis/Kompilator:** Yoga Rusydi Arifin (`yogaarifin`)
- **Total Data:** 8.926 artikel berita bersih berbahasa Indonesia.
- **Atribut/Kolom:**
  - `title`: Judul artikel berita
  - `content`: Teks tubuh berita lengkap
  - `category`: Kategori berita (*Regional, News, Money, Bola, Tren, Otomotif, Tekno, Hype*, dll.)
  - `date`: Tanggal publikasi
  - `link`: URL artikel sumber di portal berita Kompas.com
  - `keywords`: Tagar kata kunci

---

## 🚀 Panduan Menjalankan Notebook

### 1. Instalasi Dependensi
Pastikan modul Python yang dibutuhkan sudah terpasang:
```bash
pip install -r requirements.txt
```

### 2. Membuka di Jupyter Notebook / JupyterLab / VS Code
Jalankan Jupyter Notebook dari terminal direktori proyek:
```bash
jupyter notebook Tugas_4_String_and_Vector_Distance_Retrieval.ipynb
```
Atau langsung buka file `Tugas_4_String_and_Vector_Distance_Retrieval.ipynb` melalui Visual Studio Code. Seluruh visualisasi grafik, tabel ranking, dan analisis telah di-render (*pre-executed*), sehingga Anda dapat langsung membaca atau mengeksekusi ulang cell kapan saja.

---

## 🧪 Skenario Pengujian yang Dijalankan

### 1. Skenario 1: Query Standar Relevan
- **Query:** `"subsidi kendaraan listrik di indonesia"`
- **Tujuan:** Menemukan berita terkini mengenai kebijakan insentif kendaraan listrik.
- **Hasil:** Dokumen `DOC_7052` (*Pajak Kendaraan Listrik Diusul Dikaji Ulang demi Tambah PAD Jakarta*) menduduki peringkat #1 dengan Cosine Similarity $0.4985$ dan sudut orientasi geometris $\theta = 60.1^\circ$.

### 2. Skenario 2: Query dengan Typo / Kesalahan Ketik
- **Query:** `"kbijakan kendaran listrk subsdii"` (Bentuk salah ketik dari *kebijakan kendaraan listrik subsidi*)
- **Tujuan:** Menguji ketahanan algoritma String Distance terhadap kesalahan penulisan (*typo*).
- **Hasil:** Model Vektor murni mengalami degradasi bobot karena kata-kata salah ketik dianggap *out-of-vocabulary*, namun **String Distance (Jaro-Winkler & Levenshtein)** berhasil menangkap kedekatan karakter dan mempertahankan relevansi retrieval dokumen otomotif terkait!

### 3. Skenario 3: Query Topik Olahraga
- **Query:** `"pertandingan sepak bola liga indonesia"`
- **Tujuan:** Menguji akurasi pemeringkatan pada domain khusus kategori olahraga (`Bola`).
- **Hasil:** Dokumen kategori `Bola` terambil secara presisi dengan nilai Cosine Similarity tinggi.

---

## 📌 Ringkasan Komparatif: String Distance vs Vector Distance

| Parameter | String-Based Distance (Edit Distance) | Vector-Based Distance (Spatial & Geometric) |
| :--- | :--- | :--- |
| **Prinsip Kerja** | Menghitung jarak ortografis karakter per karakter. | Menghitung jarak dan sudut dalam ruang vektor bobot term ($\mathbb{R}^{|V|}$). |
| **Kelebihan** | Sangat tahan terhadap *typo*, kesalahan ketik, dan variasi penulisan. | Sangat unggul dalam menangkap topik semantik dokumen panjang tanpa terpengaruh panjang teks (*length invariant*). |
| **Kelemahan** | Rentan terhadap perbedaan panjang string (string pendek vs teks panjang). | Rentan terhadap typo (kata salah ketik dianggap kata asing berbobot nol). |
| **Sinergi Ideal** | Pencocokan judul (*title matching*), *fuzzy search*, dan *auto-complete*. | Pemeringkatan dokumen korpus (*document ranking*) dan *semantic retrieval*. |
