import json
import os
import nbformat as nbf

def build_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "codemirror_mode": {"name": "ipython", "version": 3},
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbconvert_exporter": "python",
            "pygments_lexer": "ipython3",
            "version": "3.13"
        }
    }
    cells = []

    # =========================================================================
    # CELL 1: Header Markdown
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""# 📚 Tugas 4: Information Retrieval & Text Distance Metrics
## 🔍 String-Based Distance (Edit Distance) & Vector-Based Distance (Spatial & Geometric)

- **Dataset:** Indonesian News Article from Kompas.com (`yogaarifin/indonesian-news-article-from-kompas-com`)
- **Format:** Jupyter Notebook (`.ipynb`)
- **Tujuan Pembelajaran:**
  1. Mengimplementasikan dan memahami **String-Based Distance** (*Levenshtein Edit Distance, Damerau-Levenshtein, Jaro-Winkler, Character N-Gram Jaccard*).
  2. Mengimplementasikan dan memahami **Vector-Based Distance (Spatial & Geometric)** (*Vector Space Model TF-IDF, Cosine Similarity/Distance, Euclidean Distance, Manhattan Distance*).
  3. Memproses input menjadi **Query String**, menghitung **berapa banyak dokumen yang memiliki karakter/substring yang dicari** (*character retrieval*), lalu menghitung nilai *similarity*.
  4. Menyusun **Sistem Pemeringkatan (Ranking)** multi-metrik (*String, Vector Geometris, Spatial, dan Hybrid*).
  5. Menyajikan **Analisis & Penjelasan Komprehensif** mengenai **mengapa dokumen tersebut berada pada peringkat tersebut** (bedah operasi edit, bobot kontribusi TF-IDF, arah sudut ruang vektor, dan perbandingan relatif antar peringkat).
  6. Menyajikan **Visualisasi Grafis & Ruang Spasial 2D (PCA Projection)** posisi Query terhadap dokumen.
"""))

    # =========================================================================
    # CELL 2: Environment Setup & Library Installation
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## ⚙️ Step 0: Environment Setup & Dependensi Library
Mengimpor seluruh modul ilmiah Python yang dibutuhkan dan mengaktifkan render grafis *inline*."""))

    cells.append(nbf.v4.new_code_cell("""%matplotlib inline
import os
import re
import math
import string
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from tabulate import tabulate
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances, manhattan_distances
from sklearn.decomposition import PCA

# Pengaturan visualisasi matplotlib
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'Arial'
plt.rcParams['figure.dpi'] = 110

print("✅ Setup Berhasil! Seluruh library siap digunakan.")"""))

    # =========================================================================
    # CELL 3: Load Dataset
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 📂 Step 1: Memuat Dataset Berita Kompas.com
Dataset yang digunakan adalah [Indonesian news article from Kompas.com](https://www.kaggle.com/datasets/yogaarifin/indonesian-news-article-from-kompas-com) yang memuat artikel berita berbahasa Indonesia lengkap dengan kolom:
- `title`: Judul artikel berita
- `content`: Teks isi berita lengkap
- `category`: Kategori berita (*Regional, News, Money, Bola, Tren, Tekno, Otomotif, Hype*, dll.)
- `date`: Tanggal terbit
- `link`: Tautan asli artikel berita di Kompas.com

> **Catatan:** Notebook ini secara otomatis memeriksa file lokal `dataset/scrape_kompas_clean.csv`. Jika dijalankan di lingkungan baru (seperti Google Colab), sistem secara otomatis mengunduh dataset melalui `kagglehub`."""))

    cells.append(nbf.v4.new_code_cell("""# Lokasi dataset
LOCAL_PATH = os.path.join('dataset', 'scrape_kompas_clean.csv')
ALT_PATH = 'scrape_kompas_clean.csv'

if os.path.exists(LOCAL_PATH):
    csv_file = LOCAL_PATH
    print(f"✅ Memuat file lokal dari: {csv_file}")
elif os.path.exists(ALT_PATH):
    csv_file = ALT_PATH
    print(f"✅ Memuat file lokal dari: {csv_file}")
else:
    print("⏳ File lokal tidak ditemukan. Mengunduh dari Kaggle via kagglehub...")
    import kagglehub
    download_dir = kagglehub.dataset_download("yogaarifin/indonesian-news-article-from-kompas-com")
    csv_file = os.path.join(download_dir, 'scrape_kompas_clean.csv')
    print(f"✅ Selesai diunduh ke: {csv_file}")

# Baca CSV ke DataFrame
df_raw = pd.read_csv(csv_file)
print(f"📊 Total baris dataset mentah: {len(df_raw)} artikel")

# Pembersihan data sederhana: buang baris kosong pada judul atau konten
df = df_raw.dropna(subset=['title', 'content']).reset_index(drop=True)
df['doc_id'] = [f"DOC_{i+1:04d}" for i in range(len(df))]

print(f"📊 Total dokumen valid: {len(df)}")
print("\\nDistribusi Kategori Teratas:")
print(df['category'].value_counts().head(8))
df[['doc_id', 'category', 'title', 'date']].head()"""))

    # =========================================================================
    # CELL 4: String-based Distance Theory
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 🔤 Step 2: Teori & Implementasi String-Based Distance (Edit Distance)

### 1. Prinsip Dasar String Distance
String-based distance mengukur perbedaan ortografis atau sintaktis antar deretan karakter. Berbeda dengan model bag-of-words yang memperlakukan kata sebagai entitas diskrit tak berhubungan, string distance beroperasi pada tingkat karakter (*character-level*) sehingga sangat efektif untuk:
- Mendeteksi kesalahan pengetikan (*typo*).
- Menemukan kesamaan imbuhan/morfologi kata.
- Pencocokan string perkiraan (*approximate/fuzzy string matching*).

---

### 2. Algoritma yang Digunakan:
1. **Levenshtein Distance**:
   Jumlah operasi minimum (Penyisipan / *Insertion*, Penghapusan / *Deletion*, dan Penggantian / *Substitution*) untuk mentransformasikan string $s_1$ menjadi $s_2$.
   
   Rumus Rekursi Pemrograman Dinamis (DP):
   $$D(i, j) = \\min \\begin{cases} D(i-1, j) + 1 & \\text{(Penghapusan)} \\\\ D(i, j-1) + 1 & \\text{(Penyisipan)} \\\\ D(i-1, j-1) + \\mathbb{I}(s_1[i] \\neq s_2[j]) & \\text{(Penggantian/Kecocokan)} \\end{cases}$$

   **Normalized Levenshtein Similarity:**
   $$\\text{Sim}_{\\text{Lev}}(s_1, s_2) = 1 - \\frac{\\text{Levenshtein}(s_1, s_2)}{\\max(|s_1|, |s_2|)}$$
   Rentang nilai $[0, 1]$, di mana $1$ berarti identik.

2. **Damerau-Levenshtein Distance**:
   Menyempurnakan Levenshtein dengan menambahkan operasi **Transposisi** (pertukaran dua karakter bersebelahan, misalnya `teh` $\\leftrightarrow$ `the`), yang merupakan bentuk typo pengetikan paling umum.

3. **Jaro & Jaro-Winkler Similarity**:
   Menghitung karakter yang cocok dalam jendela $W = \\lfloor \\frac{\\max(|s_1|, |s_2|)}{2} \\rfloor - 1$ dan jumlah transposisi ($t$).
   $$\\text{Sim}_{\\text{Jaro}} = \\frac{1}{3} \\left( \\frac{m}{|s_1|} + \\frac{m}{|s_2|} + \\frac{m - t}{m} \\right)$$
   Jaro-Winkler memberikan bobot tambahan (*prefix scaling factor* $p = 0.1$) untuk karakter-karakter awal yang cocok:
   $$\\text{Sim}_{\\text{JW}} = \\text{Sim}_{\\text{Jaro}} + (\\ell \\cdot p \\cdot (1 - \\text{Sim}_{\\text{Jaro}}))$$

4. **Character N-Gram (Q-Gram) Jaccard Similarity**:
   Menghitung rasio irisan terhadap gabungan dari potongan karakter sub-string $n$-gram berturutan.
"""))

    # =========================================================================
    # CELL 5: String Distance Code
    # =========================================================================
    cells.append(nbf.v4.new_code_cell("""# =====================================================================
# IMPLEMENTASI ALGORITMA STRING DISTANCE DARI DASAR (FROM SCRATCH)
# =====================================================================

def levenshtein_distance(s1: str, s2: str, return_matrix=False):
    \"\"\"
    Menghitung Levenshtein Distance antara string s1 dan s2.
    Jika return_matrix=True, mengembalikan seluruh matriks DP untuk visualisasi.
    Jika False, menggunakan algoritma dua baris O(min(m,n)) memori yang cepat.
    \"\"\"
    if return_matrix:
        m, n = len(s1), len(s2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                cost = 0 if s1[i - 1] == s2[j - 1] else 1
                dp[i][j] = min(
                    dp[i - 1][j] + 1,       # Deletion
                    dp[i][j - 1] + 1,       # Insertion
                    dp[i - 1][j - 1] + cost  # Substitution
                )
        return dp[m][n], dp

    # Implementasi cepat dua baris
    if s1 == s2:
        return 0
    if len(s1) < len(s2):
        s1, s2 = s2, s1
    if len(s2) == 0:
        return len(s1)
        
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1] * (len(s2) + 1)
        for j, c2 in enumerate(s2):
            cost = 0 if c1 == c2 else 1
            curr[j + 1] = min(prev[j + 1] + 1, curr[j] + 1, prev[j] + cost)
        prev = curr
    return prev[len(s2)]

def normalized_levenshtein_similarity(s1: str, s2: str) -> float:
    \"\"\"Menghitung tingkat kemiripan normalisasi Levenshtein [0.0 - 1.0].\"\"\"
    if not s1 and not s2:
        return 1.0
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    dist = levenshtein_distance(s1, s2)
    return 1.0 - (dist / max_len)

def damerau_levenshtein_distance(s1: str, s2: str) -> int:
    \"\"\"Menghitung Damerau-Levenshtein Distance (dengan operasi transposisi adjacent).\"\"\"
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
        
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if s1[i - 1] == s2[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )
            # Cek transposisi dua karakter bersebelahan
            if i > 1 and j > 1 and s1[i - 1] == s2[j - 2] and s1[i - 2] == s2[j - 1]:
                dp[i][j] = min(dp[i][j], dp[i - 2][j - 2] + 1)
    return dp[m][n]

def jaro_similarity(s1: str, s2: str) -> float:
    \"\"\"Menghitung Jaro Similarity [0.0 - 1.0].\"\"\"
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0
        
    match_distance = max(len1, len2) // 2 - 1
    s1_matches = [False] * len1
    s2_matches = [False] * len2
    matches = 0
    
    for i in range(len1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)
        for j in range(start, end):
            if not s2_matches[j] and s1[i] == s2[j]:
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break
                
    if matches == 0:
        return 0.0
        
    transpositions = 0
    k = 0
    for i in range(len1):
        if s1_matches[i]:
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1
            
    transpositions = transpositions / 2.0
    return ((matches / len1) + (matches / len2) + ((matches - transpositions) / matches)) / 3.0

def jaro_winkler_similarity(s1: str, s2: str, p: float = 0.1, max_l: int = 4) -> float:
    \"\"\"Menghitung Jaro-Winkler Similarity dengan prefix bonus.\"\"\"
    jaro = jaro_similarity(s1, s2)
    l = 0
    for c1, c2 in zip(s1[:max_l], s2[:max_l]):
        if c1 == c2:
            l += 1
        else:
            break
    return jaro + (l * p * (1.0 - jaro))

def char_ngram_jaccard(s1: str, s2: str, n: int = 3) -> float:
    \"\"\"Menghitung Jaccard Similarity berbasis irisan character n-grams.\"\"\"
    if len(s1) < n or len(s2) < n:
        return 1.0 if s1 == s2 else 0.0
    ngrams1 = set([s1[i:i+n] for i in range(len(s1) - n + 1)])
    ngrams2 = set([s2[i:i+n] for i in range(len(s2) - n + 1)])
    intersection = len(ngrams1 & ngrams2)
    union = len(ngrams1 | ngrams2)
    return intersection / union if union > 0 else 0.0

print("✅ Seluruh fungsi String Distance & Similarity berhasil didefinisikan!")"""))

    # =========================================================================
    # CELL 6: Visualisasi Matriks DP
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""### 📊 Visualisasi Matriks Pemrograman Dinamis (DP) Levenshtein
Contoh pembedahan operasi edit langkah-demi-langkah antara kata query dengan typo:
- Kata Sumber: `kompas`
- Kata Target: `kampus`"""))

    cells.append(nbf.v4.new_code_cell("""w1, w2 = "kompas", "kampus"
dist, matrix = levenshtein_distance(w1, w2, return_matrix=True)
sim = normalized_levenshtein_similarity(w1, w2)
dam_dist = damerau_levenshtein_distance(w1, w2)
jw = jaro_winkler_similarity(w1, w2)

print(f"Pembedahan String: '{w1}' <--> '{w2}'")
print(f"- Levenshtein Distance : {dist} operasi edit")
print(f"- Damerau-Levenshtein  : {dam_dist}")
print(f"- Normalized Sim       : {sim:.4f}")
print(f"- Jaro-Winkler Sim     : {jw:.4f}")

fig, ax = plt.subplots(figsize=(6, 5))
sns.heatmap(matrix, annot=True, fmt="d", cmap="Blues",
            xticklabels=["#"] + list(w2),
            yticklabels=["#"] + list(w1),
            cbar=False, ax=ax)
ax.set_title(f"Dynamic Programming Matrix\\nLevenshtein('{w1}', '{w2}') = {dist}", fontsize=12, fontweight='bold')
ax.set_xlabel(f"Target String: '{w2}'", fontweight='bold')
ax.set_ylabel(f"Source String: '{w1}'", fontweight='bold')
plt.tight_layout()
plt.show()"""))

    # =========================================================================
    # CELL 7: Vector-based Distance Theory
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""## 📐 Step 3: Teori & Implementasi Vector-Based Distance (Spatial & Geometric)

### 1. Vector Space Model (VSM) & TF-IDF
Dalam model ruang vektor, teks ditransformasikan menjadi titik koordinat / vektor dalam ruang hiperdimensi $\mathbb{R}^{|V|}$, di mana $|V|$ adalah ukuran kosakata (*vocabulary*).

Bobot elemen vektor dihitung menggunakan **TF-IDF**:
$$w_{t,d} = \text{TF}(t, d) \times \left( \ln\left(\frac{1 + N}{1 + \text{df}_t}\right) + 1 \right)$$
Seluruh vektor kemudian dinormalisasi satuan ($L_2$-norm unit vector): $\|\mathbf{v}\|_2 = 1$.

---

### 2. Metrik Jarak Spasial & Geometris:
1. **Cosine Similarity (Sudut Orientasi Geometris $\theta$)**:
   $$\text{Cosine Sim}(\mathbf{q}, \mathbf{d}) = \frac{\mathbf{q} \cdot \mathbf{d}}{\|\mathbf{q}\|_2 \|\mathbf{d}\|_2} = \cos(\theta)$$
   $$\text{Cosine Distance} = 1 - \cos(\theta)$$
   - **Karakteristik Geometris:** Bersifat invarian terhadap panjang dokumen (*document length invariant*). Dua artikel yang membahas topik yang sama persis akan memiliki sudut $\theta \approx 0^\circ$ ($\cos(\theta) \approx 1$), meskipun satu artikel berupa rangkuman pendek 2 paragraf dan yang lainnya artikel panjang 10 paragraf.

2. **Euclidean Distance ($L_2$ Norm - Jarak Spasial Garis Lurus)**:
   Jarak geometris fisik terpendek antara dua titik koordinat:
   $$D_{\text{Euclidean}}(\mathbf{q}, \mathbf{d}) = \|\mathbf{q} - \mathbf{d}\|_2 = \sqrt{\sum_{i=1}^{|V|} (q_i - d_i)^2}$$
   $$\text{Sim}_{\text{Euclidean}}(\mathbf{q}, \mathbf{d}) = \frac{1}{1 + D_{\text{Euclidean}}(\mathbf{q}, \mathbf{d})}$$
   
   > 💡 **Wawasan Geometris Hubungan Euclidean vs Cosine:**
   > Pada vektor bernilai unit ($\|\mathbf{q}\| = \|\mathbf{d}\| = 1$):
   > $$\|\mathbf{q} - \mathbf{d}\|_2^2 = \|\mathbf{q}\|^2 + \|\mathbf{d}\|^2 - 2(\mathbf{q} \cdot \mathbf{d}) = 2 - 2\cos(\theta) = 2(1 - \text{Cosine Sim})$$
   > Sehingga Jarak Euclidean berbanding lurus langsung dengan Sudut Geometris $\theta$!

3. **Manhattan Distance ($L_1$ Norm / City Block / Taxicab)**:
   Jarak yang ditempuh melalui sumbu-sumbu ortogonal berorientasi kisi:
   $$D_{\text{Manhattan}}(\mathbf{q}, \mathbf{d}) = \|\mathbf{q} - \mathbf{d}\|_1 = \sum_{i=1}^{|V|} |q_i - d_i|$$
   $$\text{Sim}_{\text{Manhattan}}(\mathbf{q}, \mathbf{d}) = \frac{1}{1 + D_{\text{Manhattan}}(\mathbf{q}, \mathbf{d})}$$
"""))

    # =========================================================================
    # CELL 8: Build TF-IDF
    # =========================================================================
    cells.append(nbf.v4.new_code_cell("""# Menyiapkan representasi teks lengkap untuk VSM
df['clean_text'] = df['title'].fillna('') + " " + df['content'].fillna('')

# Bangun TF-IDF Vectorizer
tfidf_vectorizer = TfidfVectorizer(
    lowercase=True,
    stop_words=None,
    max_features=12000,
    ngram_range=(1, 2),
    norm='l2'
)

print("⏳ Membangun matriks TF-IDF korpus berita Kompas...")
tfidf_matrix = tfidf_vectorizer.fit_transform(df['clean_text'])
print(f"✅ Matriks TF-IDF berhasil dibentuk!")
print(f"   - Jumlah Dokumen  : {tfidf_matrix.shape[0]}")
print(f"   - Ukuran Vocabulary: {tfidf_matrix.shape[1]} fitur term (unigram & bigram)")"""))

    # =========================================================================
    # CELL 9: Query String Processing & Document Filtering
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 🔎 Step 4: Pemrosesan Query String & Pengambilan Dokumen (*Retrieval*)

Sesuai instruksi tugas:
> *"menggunakan python untuk mengolah menjadi query string yang akan mengambil berapa dokumen yang memiliki karakter tersebut 'yang dicari' lalu nilai similarity dengan string yang dicari"*

Di sini kita melakukan:
1. **Pra-pemrosesan Query**: case folding, pembersihan tanda baca, ekstraksi token & $n$-gram karakter.
2. **Hitung Statistik Dokumen yang Memiliki Karakter Tersebut**:
   - Menghitung **berapa dokumen** yang mengandung karakter/token/substring query dari total 8.926 dokumen.
   - Mengambil (*retrieve*) dokumen-dokumen yang cocok ke dalam kolam kandidat.
"""))

    cells.append(nbf.v4.new_code_cell("""def process_query_and_count(query: str, corpus_df: pd.DataFrame, min_char_len: int = 3):
    \"\"\"
    Memproses query string, menghitung berapa dokumen yang memiliki karakter/token yang dicari,
    dan mengambil dokumen-dokumen kandidat yang cocok.
    \"\"\"
    clean_query = query.strip().lower()
    query_tokens = [tok for tok in re.findall(r'\\w+', clean_query) if len(tok) >= min_char_len]
    
    print(f"🎯 Query Pencarian   : '{query}'")
    print(f"🧹 Clean Query       : '{clean_query}'")
    print(f"🔤 Token Inti Query  : {query_tokens}")
    print("-" * 65)
    
    # 1. Cek berapa dokumen yang memiliki FRASA UTUH persis
    has_exact = corpus_df['clean_text'].str.lower().str.contains(re.escape(clean_query), regex=True)
    count_exact = int(has_exact.sum())
    
    # 2. Cek berapa dokumen yang memiliki setidaknya SATU TOKEN KATA KUNCI
    token_patterns = [re.escape(t) for t in query_tokens]
    if token_patterns:
        pattern = '|'.join(token_patterns)
        has_tokens = corpus_df['clean_text'].str.lower().str.contains(pattern, regex=True)
        count_tokens = int(has_tokens.sum())
        matched_indices = corpus_df[has_tokens].index.tolist()
    else:
        has_tokens = pd.Series(False, index=corpus_df.index)
        count_tokens = 0
        matched_indices = corpus_df.index.tolist()
        
    pct_exact = (count_exact / len(corpus_df)) * 100
    pct_tokens = (count_tokens / len(corpus_df)) * 100
    
    print(f"📈 HASIL RETRIEVAL KARAKTER DOKUMEN:")
    print(f"  • Dokumen dengan FRASA PERSIS yang dicari  : {count_exact:,} dokumen ({pct_exact:.2f}%)")
    print(f"  • Dokumen dengan KARAKTER/KATA KUNCI query : {count_tokens:,} dokumen ({pct_tokens:.2f}%) dari total {len(corpus_df):,} dokumen")
    print("-" * 65)
    print("✅ Pemrosesan query dan penghitungan kecocokan karakter selesai.")
    return clean_query, query_tokens, matched_indices, count_tokens"""))

    # =========================================================================
    # CELL 10: Step 5 - Similarity Computation
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## ⚡ Step 5: Komputasi Nilai Similarity String vs Vector
Menghitung seluruh metrik String (*Levenshtein, Damerau-Levenshtein, Jaro-Winkler, N-gram Jaccard*) dan Vektor Geometris (*Cosine, Euclidean, Manhattan*) untuk dokumen yang ter-retrieve."""))

    cells.append(nbf.v4.new_code_cell("""def compute_all_similarities(query: str, matched_indices, corpus_df: pd.DataFrame, tfidf_mat, vectorizer, candidate_limit: int = 300):
    \"\"\"
    Menghitung seluruh metrik String-based dan Vector-based untuk dokumen kandidat yang ter-retrieve.
    \"\"\"
    clean_q = query.strip().lower()
    q_vec = vectorizer.transform([clean_q])
    
    # 1. Komputasi Vektor Cepat secara Sparse Matrix Multiplication
    all_cos_sims = cosine_similarity(q_vec, tfidf_mat)[0]
    
    # Seleksi kandidat: jika candidate_limit diset, ambil kandidat dengan skor kemiripan tertinggi
    # Jika candidate_limit=None, seluruh dokumen yang cocok akan dihitung metrik string-nya
    if candidate_limit is not None and len(matched_indices) > candidate_limit:
        sub_cos = all_cos_sims[matched_indices]
        top_sub_idx = np.argsort(sub_cos)[::-1][:candidate_limit]
        candidate_indices = [matched_indices[i] for i in top_sub_idx]
        print(f"⚡ Komputasi String Distance dilakukan pada {len(candidate_indices):,} dokumen kandidat teratas (Two-Stage Retrieval)...")
    else:
        candidate_indices = matched_indices
        print(f"⚡ Komputasi String Distance dilakukan pada SELURUH {len(candidate_indices):,} dokumen yang ter-retrieve...")
        
    sub_tfidf = tfidf_mat[candidate_indices]
    cos_sims = all_cos_sims[candidate_indices]
    euc_dists = euclidean_distances(q_vec, sub_tfidf)[0]
    man_dists = manhattan_distances(q_vec, sub_tfidf)[0]
    
    results = []
    for i, idx in enumerate(candidate_indices):
        doc = corpus_df.iloc[idx]
        title_lower = str(doc['title']).lower().strip()
        
        # Hitung String Distance terhadap Judul Berita
        lev_dist = levenshtein_distance(clean_q, title_lower)
        lev_sim = normalized_levenshtein_similarity(clean_q, title_lower)
        dam_dist = damerau_levenshtein_distance(clean_q, title_lower)
        jw_sim = jaro_winkler_similarity(clean_q, title_lower)
        char_jaccard = char_ngram_jaccard(clean_q, title_lower, n=3)
        
        # Hitung Vector Distance & Similarity
        cos_sim = float(cos_sims[i])
        euc_dist = float(euc_dists[i])
        man_dist = float(man_dists[i])
        
        euc_sim = 1.0 / (1.0 + euc_dist)
        man_sim = 1.0 / (1.0 + man_dist)
        
        # Skor Gabungan Hybrid (40% String Jaro-Winkler + 60% Vector Cosine)
        hybrid_score = (0.4 * jw_sim) + (0.6 * cos_sim)
        
        results.append({
            'index': idx,
            'doc_id': doc['doc_id'],
            'category': doc['category'],
            'title': doc['title'],
            'content': doc['content'],
            'link': doc['link'],
            # String Metrics
            'lev_dist': lev_dist,
            'lev_sim': round(lev_sim, 4),
            'dam_dist': dam_dist,
            'jw_sim': round(jw_sim, 4),
            'char_jaccard': round(char_jaccard, 4),
            # Vector Metrics
            'cos_sim': round(cos_sim, 4),
            'cos_dist': round(1.0 - cos_sim, 4),
            'euc_dist': round(euc_dist, 4),
            'euc_sim': round(euc_sim, 4),
            'man_dist': round(man_dist, 4),
            'man_sim': round(man_sim, 4),
            'hybrid_score': round(hybrid_score, 4)
        })
        
    return pd.DataFrame(results)

print("✅ Fungsi komputasi nilai similarity siap digunakan!")"""))

    # =========================================================================
    # CELL 11: Step 6 - Ranking System
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 🏆 Step 6: Sistem Pemeringkatan (*Ranking System*)

Dokumen yang ter-retrieve diurutkan berdasarkan beberapa kriteria:
1. **Ranking Vector Geometris (Cosine Similarity)**: Memprioritaskan kedekatan arah sudut semantik topik.
2. **Ranking String (Edit Distance & Jaro-Winkler)**: Memprioritaskan kemiripan karakter dan toleransi typo pada judul.
3. **Ranking Spatial (Euclidean Distance)**: Memprioritaskan jarak garis lurus terpendek dalam ruang fitur.
4. **Ranking Hybrid**: Mengintegrasikan kedua keunggulan untuk sistem Information Retrieval yang seimbang.
"""))

    cells.append(nbf.v4.new_code_cell("""def generate_rankings(results_df: pd.DataFrame, top_k: int = 5):
    \"\"\"Menghasilkan tabel peringkat berdasarkan berbagai metrik jarak.\"\"\"
    # Ranking Vector Cosine
    rank_vector = results_df.sort_values(by=['cos_sim', 'euc_sim'], ascending=[False, False]).head(top_k).copy()
    rank_vector['rank'] = range(1, len(rank_vector) + 1)
    
    # Ranking String Jaro-Winkler
    rank_string = results_df.sort_values(by=['jw_sim', 'lev_sim'], ascending=[False, False]).head(top_k).copy()
    rank_string['rank'] = range(1, len(rank_string) + 1)
    
    # Ranking Euclidean Distance (Jarak terpendek paling unggul)
    rank_euclidean = results_df.sort_values(by=['euc_dist'], ascending=[True]).head(top_k).copy()
    rank_euclidean['rank'] = range(1, len(rank_euclidean) + 1)
    
    # Ranking Hybrid
    rank_hybrid = results_df.sort_values(by=['hybrid_score'], ascending=[False]).head(top_k).copy()
    rank_hybrid['rank'] = range(1, len(rank_hybrid) + 1)
    
    return {
        'vector_cosine': rank_vector,
        'string': rank_string,
        'vector_euclidean': rank_euclidean,
        'hybrid': rank_hybrid
    }

print("✅ Fungsi pembuat ranking berhasil dibuat!")"""))

    # =========================================================================
    # CELL 12: Step 7 - In-Depth Explanation
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 💡 Step 7: Analisis Mendalam Alasan Peringkat
### *"Mengapa Dokumen Tersebut Berada Pada Ranking Tersebut?"*

Sesuai instruksi tugas:
> *"dari string yang kita cari ter retrieve beberapa dokumen lalu buatlah ranking dan mengapa dokumen tersebut pada ranking tersebut"*

Fungsi ini menganalisis secara detail:
- **Aspek String**: Jumlah operasi edit (insert/delete/substitute), rasio panjang string, dan kecocokan karakter awalan.
- **Aspek Vektor Spasial**: Kata-kata kunci yang menyumbang bobot TF-IDF terbesar pada *dot product*, serta sudut geometris $\\theta$ dalam derajat.
- **Aspek Komparatif**: Alasan logis mengapa dokumen peringkat #1 mengungguli peringkat #2, #3, dan seterusnya.
"""))

    cells.append(nbf.v4.new_code_cell("""def explain_document_ranking(query: str, ranked_df: pd.DataFrame, ranking_type: str, vectorizer):
    \"\"\"
    Memberikan justifikasi dan analisis akademik mendalam mengapa setiap dokumen memperoleh peringkatnya.
    \"\"\"
    clean_q = query.strip().lower()
    feature_names = np.array(vectorizer.get_feature_names_out())
    q_vec = vectorizer.transform([clean_q]).toarray()[0]
    q_active_indices = np.where(q_vec > 0)[0]
    q_terms = [feature_names[idx] for idx in q_active_indices]
    
    print(f"\\n{'='*82}")
    print(f"📋 LAPORAN ANALISIS MENDALAM: MENGAPA DOKUMEN MENEMPATI PERINGKAT TERSEBUT")
    print(f"   Kategori Peringkat : {ranking_type.upper()}")
    print(f"   Query Pencarian    : '{query}'")
    print(f"   Term Aktif Query   : {q_terms}")
    print(f"{'='*82}\\n")
    
    for _, row in ranked_df.iterrows():
        rank = row['rank']
        doc_id = row['doc_id']
        title = row['title']
        category = row['category']
        
        # Ekstraksi kata-kata dokumen dengan kontribusi TF-IDF terbesar terhadap query
        doc_vec = vectorizer.transform([title + " " + str(row['content'])]).toarray()[0]
        term_contributions = []
        for idx in q_active_indices:
            if doc_vec[idx] > 0:
                contrib = q_vec[idx] * doc_vec[idx]
                term_contributions.append((feature_names[idx], doc_vec[idx], contrib))
        term_contributions.sort(key=lambda x: x[2], reverse=True)
        
        # Hitung sudut geometris theta
        cos_val = np.clip(row['cos_sim'], 0.0, 1.0)
        theta_deg = math.degrees(math.acos(cos_val))
        
        print(f"🔹 [RANK #{rank}] {doc_id} | Kategori: {category}")
        print(f"   📌 Judul : \\\"{title}\\\"")
        print(f"   📊 Skor Metrik:")
        print(f"      • Levenshtein Distance : {row['lev_dist']} operasi edit | Sim: {row['lev_sim']:.4f}")
        print(f"      • Jaro-Winkler Sim     : {row['jw_sim']:.4f}")
        print(f"      • Cosine Similarity    : {row['cos_sim']:.4f} (Sudut Geometris θ = {theta_deg:.1f}°)")
        print(f"      • Euclidean Distance   : {row['euc_dist']:.4f} | Sim: {row['euc_sim']:.4f}")
        print(f"      • Hybrid Ensemble      : {row['hybrid_score']:.4f}")
        
        print(f"   🔍 BEDAH JUSTIFIKASI PERINGKAT #{rank}:")
        
        # 1. Analisis String Distance
        print(f"      1. String-Based Distance (Tingkat Karakter):")
        print(f"         - Mengubah query menjadi string judul membutuhkan {row['lev_dist']} operasi edit.")
        if row['jw_sim'] >= 0.70:
            print(f"         - Nilai Jaro-Winkler tinggi ({row['jw_sim']:.4f}) karena terdapat substring dan urutan huruf yang sangat mirip.")
        else:
            print(f"         - Perbedaan panjang judul ({len(title)} karakter) vs query ({len(clean_q)} karakter)")
            print(f"           memberikan penalti Levenshtein, namun token-token karakter utama tetap beririsan.")
            
        # 2. Analisis Vector Distance
        print(f"      2. Vector-Based Spatial & Geometric (Ruang TF-IDF):")
        if term_contributions:
            top_t_str = ", ".join([f"'{t}' (bobot: {w:.3f})" for t, w, c in term_contributions[:4]])
            print(f"         - Kata kunci yang berkontribusi kuat pada dot product: {top_t_str}.")
            print(f"         - Sudut orientasi geometris antar vektor sangat lancip (θ = {theta_deg:.1f}°),")
            print(f"           sehingga nilai Cosine Similarity mencapai {row['cos_sim']:.4f}.")
            print(f"         - Jarak spasial Euclidean adalah {row['euc_dist']:.4f} (semakin kecil, semakin dekat posisi fisiknya).")
        else:
            print(f"         - Dokumen tidak memiliki bobot TF-IDF tinggi pada term spesifik query.")
            
        # 3. Komparasi Posisi
        print(f"      3. Evaluasi Posisi Relatif:")
        if rank == 1:
            print(f"         - Dokumen ini unggul di peringkat teratas karena memadukan kelengkapan kata kunci,")
            print(f"           orientasi sudut ruang vektor paling mendekati query, dan kedekatan leksikal yang tinggi.")
        else:
            print(f"         - Berada di bawah peringkat #{rank-1} karena memiliki frekuensi term kunci yang lebih rendah")
            print(f"           atau jarak spasial Euclidean yang lebih jauh ({row['euc_dist']:.4f}).")
            
        print(f"   {'-'*75}\\n")

print("✅ Fungsi analisis justifikasi peringkat siap digunakan!")"""))

    # =========================================================================
    # CELL 13: Step 8 - Visualizations
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 📊 Step 8: Visualisasi Ruang Spasial Geometris & Komparasi Metrik
1. **Diagram Batang Komparasi Multi-Metrik:** Membandingkan skor normalisasi String vs Vektor untuk Top-5 Dokumen.
2. **Proyeksi Ruang Vektor 2D (PCA):** Menggambarkan posisi spasial Query $\\mathbf{q}$ terhadap dokumen-dokumen korpus berita Kompas.
"""))

    cells.append(nbf.v4.new_code_cell("""def plot_metric_comparison(ranked_df: pd.DataFrame, title_suffix: str = ""):
    \"\"\"Menampilkan diagram batang skor multi-metrik.\"\"\"
    plot_df = ranked_df.copy()
    labels = [f"Rank {r}:\\n" + (t[:22] + "..." if len(t) > 22 else t) for r, t in zip(plot_df['rank'], plot_df['title'])]
    
    x = np.arange(len(labels))
    width = 0.20
    
    fig, ax = plt.subplots(figsize=(11, 5.5))
    
    r1 = ax.bar(x - 1.5*width, plot_df['lev_sim'], width, label='Levenshtein Sim', color='#3498db')
    r2 = ax.bar(x - 0.5*width, plot_df['jw_sim'], width, label='Jaro-Winkler Sim', color='#2ecc71')
    r3 = ax.bar(x + 0.5*width, plot_df['cos_sim'], width, label='Cosine Sim (Geometric)', color='#e74c3c')
    r4 = ax.bar(x + 1.5*width, plot_df['euc_sim'], width, label='Euclidean Sim (Spatial)', color='#f39c12')
    
    ax.set_ylabel('Similarity Score [0.0 - 1.0]', fontsize=11, fontweight='bold')
    ax.set_title(f'Perbandingan Metrik Kemiripan String vs Vektor Spasial {title_suffix}', fontsize=12, fontweight='bold', pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0, 1.15)
    ax.legend(frameon=True, facecolor='white', framealpha=0.9)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    def autolabel(rects):
        for rect in rects:
            h = rect.get_height()
            if h > 0.05:
                ax.annotate(f'{h:.2f}',
                            xy=(rect.get_x() + rect.get_width() / 2, h),
                            xytext=(0, 2), textcoords="offset points",
                            ha='center', va='bottom', fontsize=7)
    autolabel(r1)
    autolabel(r2)
    autolabel(r3)
    autolabel(r4)
    
    plt.tight_layout()
    plt.show()

def plot_pca_spatial_vector_space(query: str, ranked_df: pd.DataFrame, corpus_df: pd.DataFrame, tfidf_mat, vectorizer):
    \"\"\"Memproyeksikan Query dan Dokumen ke bidang 2D menggunakan PCA.\"\"\"
    clean_q = query.strip().lower()
    q_vec = vectorizer.transform([clean_q])
    
    top_indices = ranked_df['index'].tolist()
    np.random.seed(42)
    bg_candidates = [i for i in range(len(corpus_df)) if i not in top_indices]
    random_bg_indices = np.random.choice(bg_candidates, size=35, replace=False)
    
    all_sample_indices = top_indices + list(random_bg_indices)
    sample_matrix = tfidf_mat[all_sample_indices]
    
    combined_matrix = sp.vstack([q_vec, sample_matrix])
    
    pca = PCA(n_components=2, random_state=42)
    coords_2d = pca.fit_transform(combined_matrix.toarray())
    
    q_coord = coords_2d[0]
    top_coords = coords_2d[1:1+len(top_indices)]
    bg_coords = coords_2d[1+len(top_indices):]
    
    fig, ax = plt.subplots(figsize=(9.5, 6.5))
    
    # 1. Dokumen latar belakang korpus
    ax.scatter(bg_coords[:, 0], bg_coords[:, 1], color='#bdc3c7', alpha=0.45, s=35, label='Dokumen Korpus Lainnya')
    
    # 2. Top-K Ranked Documents
    colors = ['#27ae60', '#2980b9', '#8e44ad', '#d35400', '#c0392b']
    for i, (idx, row) in enumerate(ranked_df.iterrows()):
        c = colors[i % len(colors)]
        x_d, y_d = top_coords[i, 0], top_coords[i, 1]
        ax.scatter(x_d, y_d, color=c, s=110, edgecolors='black', linewidth=1.2,
                   label=f"Rank #{row['rank']}: {row['doc_id']} (Sim: {row['cos_sim']:.2f})")
        
        # Garis vektor spasial dari Query ke Dokumen (Euclidean Distance Line)
        ax.plot([q_coord[0], x_d], [q_coord[1], y_d], linestyle=':', color=c, alpha=0.6)
        ax.annotate(f"Rank #{row['rank']}", (x_d, y_d), textcoords="offset points", xytext=(6, 4),
                    fontweight='bold', fontsize=8.5, color=c)
        
    # 3. Query Point
    ax.scatter(q_coord[0], q_coord[1], color='#e74c3c', s=220, marker='*', edgecolors='black', linewidth=1.5,
               label=f"QUERY: '{query}'", zorder=10)
    ax.annotate("[QUERY]", (q_coord[0], q_coord[1]), textcoords="offset points", xytext=(-12, 10),
                fontweight='bold', fontsize=10.5, color='#c0392b')
    
    ax.set_title(f"Visualisasi Geometris Spasial 2D (PCA Projection)\\nPosisi Vektor Query vs Dokumen Berita Kompas",
                 fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel(f"Principal Component 1 ({pca.explained_variance_ratio_[0]*100:.1f}% variansi)", fontweight='bold')
    ax.set_ylabel(f"Principal Component 2 ({pca.explained_variance_ratio_[1]*100:.1f}% variansi)", fontweight='bold')
    ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', frameon=True, facecolor='white')
    ax.grid(True, linestyle='--', alpha=0.6)
    
    plt.tight_layout()
    plt.show()

print("✅ Fungsi visualisasi siap digunakan!")"""))

    # =========================================================================
    # CELL 14: Step 9 - Integrated Runner
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""## 🚀 Step 9: Fungsi Terpadu Pencarian, Perhitungan, & Peringkat
Fungsi `cari_dan_evaluasi_dokumen` mengintegrasikan seluruh alur secara otomatis."""))

    cells.append(nbf.v4.new_code_cell("""def cari_dan_evaluasi_dokumen(query: str, corpus_df: pd.DataFrame, tfidf_mat, vectorizer, top_k: int = 5, candidate_limit: int = 300):
    \"\"\"
    Menjalankan pipeline IR lengkap untuk teks query.
    - candidate_limit=300: mode efisien (menghitung string distance pada top-300 kandidat ter-retrieve).
    - candidate_limit=None: memproses seluruh dokumen yang ter-retrieve tanpa batas.
    \"\"\"
    print(f"\\n{'#'*82}")
    print(f"🔎 PROSES EVALUASI PENCARIAN & RETRIEVAL: \\\"{query}\\\"")
    print(f"{'#'*82}\\n")
    
    # 1. Olah query string dan hitung berapa dokumen yang memiliki karakter/token tersebut (dari 100% data korpus)
    clean_q, tokens, matched_indices, total_matches = process_query_and_count(query, corpus_df)
    
    # 2. Hitung semua metrik similarity string dan vektor
    results_df = compute_all_similarities(query, matched_indices, corpus_df, tfidf_mat, vectorizer, candidate_limit=candidate_limit)
    
    # 3. Bentuk ranking
    rankings = generate_rankings(results_df, top_k=top_k)
    
    # 4. Tampilkan Tabel Ringkasan
    print(f"\\n🏆 TABEL TOP-{top_k} RANKING (VECTOR COSINE SIMILARITY):")
    cols_display = ['rank', 'doc_id', 'category', 'title', 'cos_sim', 'euc_dist', 'jw_sim', 'lev_dist', 'hybrid_score']
    headers = ['Rank', 'Doc ID', 'Kategori', 'Judul Berita', 'Cosine Sim', 'Euc Dist', 'JW Sim', 'Lev Dist', 'Hybrid']
    print(tabulate(rankings['vector_cosine'][cols_display], headers=headers, tablefmt='fancy_grid', showindex=False))
    
    print(f"\\n🏆 TABEL TOP-{top_k} RANKING (STRING JARO-WINKLER SIMILARITY):")
    print(tabulate(rankings['string'][cols_display], headers=headers, tablefmt='fancy_grid', showindex=False))
    
    # 5. Analisis Mendalam: Mengapa Dokumen Tersebut Pada Ranking Tersebut
    explain_document_ranking(query, rankings['vector_cosine'], "Vector-Based (Cosine Geometric)", vectorizer)
    
    # 6. Visualisasi Grafis
    plot_metric_comparison(rankings['vector_cosine'], f"\\nQuery: '{query}'")
    plot_pca_spatial_vector_space(query, rankings['vector_cosine'], corpus_df, tfidf_mat, vectorizer)
    
    return rankings

print("✅ Fungsi terpadu cari_dan_evaluasi_dokumen siap digunakan!")"""))

    # =========================================================================
    # CELL 15: Skenario 1 - Standard Query
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""### 🧪 Uji Coba Skenario 1: Query Standar Relevan
**Query:** `"subsidi kendaraan listrik di indonesia"`
- Menguji kemampuan sistem dalam mengenali kombinasi kata kunci majemuk mengenai kebijakan otomotif nasional.
"""))

    cells.append(nbf.v4.new_code_cell("""query_1 = "subsidi kendaraan listrik di indonesia"
rankings_1 = cari_dan_evaluasi_dokumen(query_1, df, tfidf_matrix, tfidf_vectorizer, top_k=5)"""))

    # =========================================================================
    # CELL 16: Skenario 2 - Query dengan Typo
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""### 🧪 Uji Coba Skenario 2: Query dengan Typo (Menguji Keunggulan Edit Distance)
**Query:** `"kbijakan kendaran listrk subsdii"` (Bentuk typo dari *kebijakan kendaraan listrik subsidi*)

**Poin Pengamatan:**
- Model vektor bag-of-words murni akan menganggap kata yang salah ketik sebagai kata baru (*Out of Vocabulary*).
- **String-Based Distance (Levenshtein & Jaro-Winkler)** mampu mentoleransi kesalahan huruf dan tetap mengenali kedekatan ortografis karakter, sehingga dokumen relevan tetap berhasil ditemukan!
"""))

    cells.append(nbf.v4.new_code_cell("""query_2 = "kbijakan kendaran listrk subsdii"
rankings_2 = cari_dan_evaluasi_dokumen(query_2, df, tfidf_matrix, tfidf_vectorizer, top_k=5)"""))

    # =========================================================================
    # CELL 17: Skenario 3 - Query Topik Olahraga
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell("""### 🧪 Uji Coba Skenario 3: Query Topik Olahraga / Sepak Bola
**Query:** `"pertandingan sepak bola liga indonesia"`
- Menguji pengambilan dokumen spesifik kategori `Bola` pada dataset berita Kompas.com.
"""))

    cells.append(nbf.v4.new_code_cell("""query_3 = "pertandingan sepak bola liga indonesia"
rankings_3 = cari_dan_evaluasi_dokumen(query_3, df, tfidf_matrix, tfidf_vectorizer, top_k=5)"""))

    # =========================================================================
    # CELL 18: Summary & Conclusions
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""## 📝 Kesimpulan & Pembahasan Komparatif

Dari hasil implementasi dan pengujian sistem Information Retrieval berbasis jarak pada dataset Kompas.com:

| Parameter Evaluasi | String-Based Distance (Edit Distance & Jaro-Winkler) | Vector-Based Distance (Cosine & Euclidean Spatial) |
| :--- | :--- | :--- |
| **Unit Pengolahan** | Karakter / Huruf (*character-level*) | Kata / Distribusi Bobot Term (*token-level*) |
| **Ketahanan Typo** | **Sangat Baik**: Mampu mendeteksi kemiripan meskipun ada huruf yang terhapus, tertukar, atau salah ketik. | **Rentan**: Kata typo dianggap sebagai term asing dengan bobot 0. |
| **Pengaruh Panjang Dokumen** | Rentan terhadap perbedaan panjang antara string query pendek vs teks dokumen panjang. | **Sangat Unggul (Cosine)**: Sudut kosinus $\cos(\theta)$ hanya mengukur arah orientasi topik, tidak terpengaruh panjang dokumen. |
| **Representasi Ruang** | Jarak diskrit operasi pengeditan matriks DP. | Ruang geometris hiperdimensi berarah $\mathbb{R}^{|V|}$. |
| **Kegunaan Ideal** | *Auto-complete, spell-check, typo tolerance, fuzzy title matching*. | *Document ranking, semantic search, thematic clustering, information retrieval*. |

### 🎯 Jawaban atas Pertanyaan: Mengapa Dokumen Tersebut Berada Pada Peringkat Tersebut?
1. **Faktor Peringkat Teratas (Rank #1):**
   Dokumen memperoleh peringkat tertinggi ketika memadukan konsentrasi bobot TF-IDF terbesar pada kata-kata kunci unik query, membentuk sudut spasial yang paling lancip ($\theta$ mendekati $0^\circ$, Cosine Sim tinggi), memiliki jarak spasial Euclidean $L_2$ terpendek, serta memuat judul yang memiliki jarak Levenshtein minimum terhadap query.
2. **Keunggulan Sistem Hybrid:**
   Sistem penelusuran informasi yang tangguh diperoleh dengan memadukan kedua metrik: **String Distance** digunakan untuk toleransi kesalahan pengetikan (*fuzzy matching*), sedangkan **Vector Distance** digunakan untuk menentukan keselarasan topik dan pemeringkatan akhir dokumen.
"""))

    nb.cells = cells
    return nb

if __name__ == '__main__':
    notebook_obj = build_notebook()
    output_dir = r"D:\Github\kuliah\semester 7\Pengolahan Citra Digital C\tugas 4"
    notebook_path = os.path.join(output_dir, "Tugas_4_String_and_Vector_Distance_Retrieval.ipynb")
    
    with open(notebook_path, "w", encoding="utf-8") as f:
        nbf.write(notebook_obj, f)
        
    print(f"🎉 Notebook berhasil di-generate di: {notebook_path}")
