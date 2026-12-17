"""Ringkas satu log dari 3_jalankan_robot.py.

  python 4_analisis_log.py                          -> log terbaru
  python 4_analisis_log.py hasil/log_xxx.csv
  python 4_analisis_log.py --harap MAJU             -> skenario: objek mouse ditunjukkan
  python 4_analisis_log.py --harap BERHENTI         -> skenario: tangan kosong / tanpa objek

Dengan --harap, dihitung:
  - persentase frame dengan perintah sesuai harapan
  - latensi: waktu dari frame pertama sampai perintah harapan pertama kali muncul
  - persentase frame dengan gerak yang SALAH (perintah gerak selain harapan)
"""
import argparse
import csv
import statistics
from collections import Counter
from pathlib import Path

import config


def main():
    p = argparse.ArgumentParser()
    p.add_argument("log", nargs="?", help="berkas log; kosong = terbaru di folder hasil")
    p.add_argument("--harap", choices=sorted(set(config.NAMA_PERINTAH.values())))
    args = p.parse_args()

    if args.log:
        path = Path(args.log)
    else:
        semua = sorted(config.HASIL.glob("log_*.csv"))
        if not semua:
            raise SystemExit("Belum ada log di folder hasil.")
        path = semua[-1]
    with open(path, encoding="utf-8") as f:
        baris = list(csv.DictReader(f))
    if len(baris) < 2:
        raise SystemExit("Log terlalu pendek.")

    t = [float(b["waktu"]) for b in baris]
    ms = [float(b["inferensi_ms"]) for b in baris]
    perintah = [b["perintah"] for b in baris]
    durasi = t[-1] - t[0]
    ms_urut = sorted(ms)
    print(f"Log            : {path.name}  (catatan: {baris[0].get('catatan', '')})")
    print(f"Frame          : {len(baris)} dalam {durasi:.1f} detik "
          f"-> {(len(baris) - 1) / max(durasi, 1e-9):.1f} FPS")
    print(f"Inferensi (ms) : rata-rata {statistics.mean(ms):.1f}, median {statistics.median(ms):.1f}, "
          f"p95 {ms_urut[int(0.95 * (len(ms_urut) - 1))]:.1f}")
    print(f"Byte terkirim  : {sum(1 for b in baris if b.get('dikirim'))}")
    print("Sebaran perintah:")
    for k, v in Counter(perintah).most_common():
        print(f"  {k:9s} {v:6d}  ({v / len(perintah):.1%})")
    print("Sebaran kelas terprediksi:")
    for k, v in Counter(b["kelas"] for b in baris).most_common():
        print(f"  {k:9s} {v:6d}  ({v / len(baris):.1%})")

    if args.harap:
        sesuai = sum(x == args.harap for x in perintah)
        salah = sum(x not in (args.harap, "BERHENTI") for x in perintah)
        print(f"\nSkenario harapan: {args.harap}")
        print(f"  Sesuai harapan : {sesuai}/{len(perintah)} ({sesuai / len(perintah):.1%})")
        print(f"  Gerak SALAH    : {salah}/{len(perintah)} ({salah / len(perintah):.1%})")
        pertama = next((i for i, x in enumerate(perintah) if x == args.harap), None)
        if pertama is None:
            print("  Latensi        : perintah harapan tidak pernah muncul")
        else:
            print(f"  Latensi        : {t[pertama] - t[0]:.2f} detik (frame ke-{pertama + 1})")


if __name__ == "__main__":
    main()
