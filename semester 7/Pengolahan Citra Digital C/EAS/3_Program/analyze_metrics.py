"""
Analisis Metrik Kuantitatif dan Pembuatan Visualisasi untuk Dataset X-Ray Processor.
Menghitung: Mean Intensity, Std Dev (RMS Contrast), Shannon Entropy, Edge Density (Sobel),
serta waktu eksekusi dan metadata dari hasil benchmark_php_results.json.
"""
import os
import json
import csv
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATA_DIR = os.path.join(BASE_DIR, '4_Data')
INPUT_DIR = os.path.join(DATA_DIR, 'input')
OUTPUT_DIR = os.path.join(DATA_DIR, 'output')
CHARTS_DIR = os.path.join(DATA_DIR, 'charts')
os.makedirs(CHARTS_DIR, exist_ok=True)


def compute_entropy(gray_arr):
    hist, _ = np.histogram(gray_arr.ravel(), bins=256, range=(0, 256))
    prob = hist / hist.sum()
    prob = prob[prob > 0]
    return float(-np.sum(prob * np.log2(prob)))


def compute_sobel_mean(gray_arr):
    g = gray_arr.astype(np.float64)
    gx = (
        -g[:-2, :-2] + g[:-2, 2:]
        - 2 * g[1:-1, :-2] + 2 * g[1:-1, 2:]
        - g[2:, :-2] + g[2:, 2:]
    )
    gy = (
        -g[:-2, :-2] - 2 * g[:-2, 1:-1] - g[:-2, 2:]
        + g[2:, :-2] + 2 * g[2:, 1:-1] + g[2:, 2:]
    )
    mag = np.sqrt(gx * gx + gy * gy)
    return float(np.mean(mag))


def compute_psnr_ssim(orig, proc):
    o = orig.astype(np.float64)
    p = proc.astype(np.float64)
    mse = np.mean((o - p) ** 2)
    psnr = 100.0 if mse < 1e-10 else float(10.0 * np.log10((255.0 ** 2) / mse))

    mu1 = np.mean(o)
    mu2 = np.mean(p)
    sig1_sq = np.var(o)
    sig2_sq = np.var(p)
    sig12 = np.mean((o - mu1) * (p - mu2))
    c1 = (0.01 * 255) ** 2
    c2 = (0.03 * 255) ** 2
    ssim = float(((2 * mu1 * mu2 + c1) * (2 * sig12 + c2)) / ((mu1 ** 2 + mu2 ** 2 + c1) * (sig1_sq + sig2_sq + c2)))
    return round(psnr, 2), round(ssim, 4)


def main():
    json_path = os.path.join(DATA_DIR, 'benchmark_php_results.json')
    with open(json_path, 'r', encoding='utf-8') as f:
        records = json.load(f)

    input_files = {
        'normal': os.path.join(INPUT_DIR, 'normal.jpeg'),
        'pneumonia': os.path.join(INPUT_DIR, 'pneumonia.jpeg'),
        'non_fractured': os.path.join(INPUT_DIR, 'non_fractured.jpg'),
        'im_0003_0001': os.path.join(INPUT_DIR, 'im_0003_0001.jpeg'),
    }

    orig_arrays = {}
    baseline_rows = []
    for key, path in input_files.items():
        arr = np.array(Image.open(path).convert('L'))
        orig_arrays[key] = arr
        baseline_rows.append({
            'image': key,
            'tag': 'original_grayscale',
            'mode': 'baseline',
            'width': arr.shape[1],
            'height': arr.shape[0],
            'time_ms': 0.0,
            'mean_intensity': round(float(np.mean(arr)), 2),
            'std_rms_contrast': round(float(np.std(arr)), 2),
            'entropy_bits': round(compute_entropy(arr), 4),
            'sobel_gradient_mean': round(compute_sobel_mean(arr), 2),
            'psnr_db': '-',
            'ssim': '-',
            'output_kb': round(os.path.getsize(path) / 1024.0, 1),
            'meta': 'Citra asli grayscale',
        })

    enriched = list(baseline_rows)
    for rec in records:
        key = rec['image']
        out_abs = os.path.join(BASE_DIR, rec['output_path'])
        arr = np.array(Image.open(out_abs).convert('L'))
        psnr, ssim = compute_psnr_ssim(orig_arrays[key], arr)
        enriched.append({
            'image': key,
            'tag': rec['tag'],
            'mode': rec['mode'],
            'width': rec['width'],
            'height': rec['height'],
            'time_ms': rec['time_ms'],
            'mean_intensity': round(float(np.mean(arr)), 2),
            'std_rms_contrast': round(float(np.std(arr)), 2),
            'entropy_bits': round(compute_entropy(arr), 4),
            'sobel_gradient_mean': round(compute_sobel_mean(arr), 2),
            'psnr_db': psnr,
            'ssim': ssim,
            'output_kb': round(rec['output_bytes'] / 1024.0, 1),
            'meta': rec['meta'],
        })

    csv_path = os.path.join(DATA_DIR, 'hasil_eksperimen_lengkap.csv')
    fieldnames = list(enriched[0].keys())
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(enriched)

    with open(os.path.join(DATA_DIR, 'hasil_eksperimen_lengkap.json'), 'w', encoding='utf-8') as f:
        json.dump(enriched, f, indent=2, ensure_ascii=False)

    print(f"Saved metrics CSV ({len(enriched)} rows) to {csv_path}")

    # --- Chart 1: Comparison Grid for Normal & Pneumonia across 5 Modes ---
    fig, axes = plt.subplots(2, 6, figsize=(15, 5.8), dpi=220)
    cols = [
        ('Original', None),
        ('CLAHE (A=50, R=3)', 'clahe_A50_R3'),
        ('Threshold (T=128)', 'threshold_T128_bin'),
        ('CLAHE + Thresh', 'both_A50R3_T128'),
        ('Otsu Overlay', 'seg_otsu_overlay'),
        ('CLAHE + K-Means', 'clahe_seg_kmeans3_overlay'),
    ]
    for row_idx, (img_key, row_label) in enumerate([('normal', 'Normal Thorax'), ('pneumonia', 'Pneumonia Thorax')]):
        for col_idx, (col_title, tag) in enumerate(cols):
            ax = axes[row_idx, col_idx]
            p = input_files[img_key] if tag is None else os.path.join(OUTPUT_DIR, f"{img_key}_{tag}.jpg")
            im = Image.open(p)
            ax.imshow(im, cmap='gray' if im.mode == 'L' else None)
            if row_idx == 0:
                ax.set_title(col_title, fontsize=10, fontweight='bold', pad=6)
            if col_idx == 0:
                ax.set_ylabel(row_label, fontsize=10, fontweight='bold')
            ax.set_xticks([])
            ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, 'fig1_perbandingan_mode.png'), bbox_inches='tight', dpi=220)
    plt.close()

    # --- Chart 2: 4 Segmentation Methods Comparison (Without vs With CLAHE) on normal.jpeg ---
    fig, axes = plt.subplots(2, 4, figsize=(12, 6.2), dpi=220)
    seg_cols = [
        ('Otsu Thresholding', 'seg_otsu_overlay', 'clahe_seg_otsu_overlay'),
        ('K-Means (K=3)', 'seg_kmeans3_overlay', 'clahe_seg_kmeans3_overlay'),
        ('Adaptive Mean (R=5, C=5)', 'seg_adaptive_overlay', 'clahe_seg_adaptive_overlay'),
        ('Sobel Edge (T=40)', 'seg_sobel_overlay', 'clahe_seg_sobel_overlay'),
    ]
    for col_idx, (title, tag_no, tag_yes) in enumerate(seg_cols):
        im_no = Image.open(os.path.join(OUTPUT_DIR, f"normal_{tag_no}.jpg"))
        im_yes = Image.open(os.path.join(OUTPUT_DIR, f"normal_{tag_yes}.jpg"))
        axes[0, col_idx].imshow(im_no)
        axes[0, col_idx].set_title(title, fontsize=10, fontweight='bold')
        axes[1, col_idx].imshow(im_yes)
        for r in (0, 1):
            axes[r, col_idx].set_xticks([])
            axes[r, col_idx].set_yticks([])
    axes[0, 0].set_ylabel('Tanpa CLAHE', fontsize=10, fontweight='bold')
    axes[1, 0].set_ylabel('Dengan CLAHE\n(A=50, R=3)', fontsize=10, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, 'fig2_perbandingan_segmentasi.png'), bbox_inches='tight', dpi=220)
    plt.close()

    # --- Chart 3: Bar chart of Quantitative Metrics (Entropy, RMS Contrast, Sobel Edge) across CLAHE params ---
    clahe_tags = ['original_grayscale', 'clahe_A30_R2', 'clahe_A50_R3', 'clahe_A80_R5']
    clahe_labels = ['Original', 'A=30, R=2', 'A=50, R=3', 'A=80, R=5']
    lookup = {(r['image'], r['tag']): r for r in enriched}

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.0), dpi=220)
    metrics = [
        ('std_rms_contrast', 'Kontras RMS (Std. Dev.)'),
        ('entropy_bits', 'Entropi Shannon (bit)'),
        ('sobel_gradient_mean', 'Gradien Tepi Sobel Rata-rata'),
    ]
    x = np.arange(len(clahe_tags))
    w = 0.2
    img_keys = ['normal', 'pneumonia', 'non_fractured', 'im_0003_0001']
    img_names = ['Normal', 'Pneumonia', 'Non-Fractured', 'IM-0003']
    colors = ['#2563eb', '#dc2626', '#059669', '#d97706']

    for m_idx, (m_key, m_title) in enumerate(metrics):
        ax = axes[m_idx]
        for i_idx, (ik, iname) in enumerate(zip(img_keys, img_names)):
            vals = [lookup[(ik, t)][m_key] for t in clahe_tags]
            ax.bar(x + (i_idx - 1.5) * w, vals, width=w, label=iname, color=colors[i_idx])
        ax.set_xticks(x)
        ax.set_xticklabels(clahe_labels, fontsize=8.5)
        ax.set_title(m_title, fontsize=10, fontweight='bold')
        ax.grid(axis='y', linestyle='--', alpha=0.4)
        if m_idx == 2:
            ax.legend(fontsize=8, loc='upper left')
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, 'fig3_metrik_kuantitatif_clahe.png'), bbox_inches='tight', dpi=220)
    plt.close()

    # --- Chart 4: Execution Time Comparison across Image Resolutions ---
    proc_tags = ['clahe_A50_R3', 'threshold_T128_bin', 'seg_otsu_overlay', 'seg_kmeans3_overlay', 'seg_adaptive_overlay', 'seg_sobel_overlay']
    proc_labels = ['CLAHE', 'Threshold', 'Otsu', 'K-Means', 'Adaptive', 'Sobel']
    fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=220)
    x = np.arange(len(proc_tags))
    for i_idx, (ik, iname) in enumerate(zip(img_keys, img_names)):
        vals = [lookup[(ik, t)]['time_ms'] / 1000.0 for t in proc_tags]
        ax.bar(x + (i_idx - 1.5) * w, vals, width=w, label=f"{iname} ({lookup[(ik,'original_grayscale')]['width']}x{lookup[(ik,'original_grayscale')]['height']})", color=colors[i_idx])
    ax.set_xticks(x)
    ax.set_xticklabels(proc_labels, fontsize=9)
    ax.set_ylabel('Waktu Eksekusi (detik)', fontsize=9.5)
    ax.set_title('Waktu Pemrosesan PHP GD Native Berdasarkan Resolusi Citra', fontsize=10.5, fontweight='bold')
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, 'fig4_waktu_eksekusi.png'), bbox_inches='tight', dpi=220)
    plt.close()

    # --- Chart 5: Histogram Shift Comparison (Original vs CLAHE A=50, R=3) on normal & pneumonia ---
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=220)
    for idx, (ik, title) in enumerate([('normal', 'Chest X-Ray Normal'), ('pneumonia', 'Chest X-Ray Pneumonia')]):
        orig_g = orig_arrays[ik]
        clahe_g = np.array(Image.open(os.path.join(OUTPUT_DIR, f"{ik}_clahe_A50_R3.jpg")).convert('L'))
        axes[idx].hist(orig_g.ravel(), bins=64, range=(0, 255), alpha=0.55, label='Original Grayscale', color='#64748b')
        axes[idx].hist(clahe_g.ravel(), bins=64, range=(0, 255), alpha=0.55, label='CLAHE (A=50, R=3)', color='#2563eb')
        axes[idx].set_title(f'Distribusi Histogram: {title}', fontsize=10, fontweight='bold')
        axes[idx].set_xlabel('Intensitas Piksel (0-255)', fontsize=9)
        axes[idx].set_ylabel('Frekuensi Piksel', fontsize=9)
        axes[idx].legend(fontsize=8)
        axes[idx].grid(axis='y', linestyle='--', alpha=0.35)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, 'fig5_histogram_clahe.png'), bbox_inches='tight', dpi=220)
    plt.close()

    print("Charts generated successfully in", CHARTS_DIR)


if __name__ == '__main__':
    main()
