import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
import os
import time

notebook_path = r"D:\Github\kuliah\semester 7\Pengolahan Citra Digital C\tugas 4\Tugas_4_String_and_Vector_Distance_Retrieval.ipynb"
print(f"Memulai eksekusi notebook: {notebook_path}")

with open(notebook_path, 'r', encoding='utf-8') as f:
    nb = nbformat.read(f, as_version=4)

ep = ExecutePreprocessor(timeout=600, kernel_name='python3')

t0 = time.time()
try:
    ep.preprocess(nb, {'metadata': {'path': r"D:\Github\kuliah\semester 7\Pengolahan Citra Digital C\tugas 4"}})
    with open(notebook_path, 'w', encoding='utf-8') as f:
        nbformat.write(nb, f)
    print(f"🎉 Eksekusi sukses dalam {time.time() - t0:.2f} detik! Seluruh output, tabel, dan gambar visualisasi telah tersimpan ke dalam file .ipynb.")
except Exception as e:
    print(f"❌ Error saat eksekusi: {e}")
    raise e
