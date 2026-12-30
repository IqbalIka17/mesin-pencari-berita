"""Membangun dua indeks (dengan dan tanpa stemming) dari korpus.

Jalankan dari folder proyek:  python -m src.bangun_indeks
Masukan : data/korpus.csv
Keluaran: index/*.json dan index/berita_ringkas.csv

Aplikasi hanya membutuhkan folder index/. Teks lengkap berita tetap di data/ dan
tidak ikut dipublikasikan; berita_ringkas.csv hanya memuat cuplikan pendek.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from src.indeks import InvertedIndex
from src.praproses import buang_stopword, praproses, stem_kata, tokenisasi

AKAR = Path(__file__).resolve().parent.parent
BERKAS_KORPUS = AKAR / "data" / "korpus.csv"
FOLDER_INDEKS = AKAR / "index"
BERKAS_INDEKS = {True: FOLDER_INDEKS / "indeks_stemming.json",
                 False: FOLDER_INDEKS / "indeks_tanpa_stemming.json"}
BERKAS_KAMUS = FOLDER_INDEKS / "kamus_stem.json"
BERKAS_RINGKAS = FOLDER_INDEKS / "berita_ringkas.csv"
PANJANG_CUPLIKAN = 250  # karakter


def buat_cuplikan(isi):
    """Awal berita, dipotong pada batas kata."""
    if len(isi) <= PANJANG_CUPLIKAN:
        return isi
    return isi[:PANJANG_CUPLIKAN].rsplit(" ", 1)[0].rstrip(" ,.;:-") + " ..."


def buat_kamus_stem(teks):
    """Stemming setiap kata unik satu kali, dibagi ke beberapa proses."""
    kosakata = sorted({t for isi in teks for t in buang_stopword(tokenisasi(isi))})
    with ProcessPoolExecutor(max_workers=6) as proses:
        return dict(zip(kosakata, proses.map(stem_kata, kosakata, chunksize=250)))


def main():
    korpus = pd.read_csv(BERKAS_KORPUS, keep_default_na=False)
    teks = (korpus.judul + " " + korpus.isi).tolist()  # judul ikut diindeks
    FOLDER_INDEKS.mkdir(exist_ok=True)

    ringkas = korpus.assign(cuplikan=korpus.isi.map(buat_cuplikan))
    ringkas[["id", "judul", "cuplikan", "penerbit", "kategori", "tanggal", "url"]].to_csv(
        BERKAS_RINGKAS, index=False, encoding="utf-8")

    kamus = buat_kamus_stem(teks)
    BERKAS_KAMUS.write_text(json.dumps(kamus, ensure_ascii=False), encoding="utf-8")
    for stemming, berkas in BERKAS_INDEKS.items():
        indeks = InvertedIndex.bangun([praproses(t, stemming, kamus) for t in teks])
        indeks.simpan(berkas)
        print(f"{berkas.name:30s} dokumen={indeks.jumlah_dokumen:,}  kata unik={len(indeks.posting):,}  "
              f"rata-rata panjang={indeks.rata_panjang:.1f} token")


if __name__ == "__main__":
    main()
