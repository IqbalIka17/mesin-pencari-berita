"""Tahap 5: mesin pencari yang dipakai bersama oleh aplikasi dan evaluasi.

Coba dari terminal:  python -m src.mesin "revisi uu kpk"
"""
import json
import sys
import time

import pandas as pd

from src.bangun_indeks import BERKAS_INDEKS, BERKAS_KAMUS, BERKAS_RINGKAS
from src.indeks import InvertedIndex
from src.pemeringkatan import B, K1, idf_bm25, idf_tfidf, skor_bm25, skor_tfidf, urutkan
from src.praproses import praproses


class MesinPencari:
    def __init__(self):
        self.berita = pd.read_csv(BERKAS_RINGKAS, keep_default_na=False).to_dict("records")
        self.indeks = {s: InvertedIndex.muat(berkas) for s, berkas in BERKAS_INDEKS.items()}
        self.kamus_stem = json.loads(BERKAS_KAMUS.read_text(encoding="utf-8"))

    def cari(self, kueri, metode="bm25", stemming=True, kategori=None, jumlah=10, k1=K1, b=B):
        """Mencari berita.

        Mengembalikan dict: kata (kueri setelah diproses), hasil, total, dan waktu_ms.
        'kata' kosong berarti kueri kosong atau hanya berisi stopword.
        """
        mulai = time.perf_counter()
        indeks = self.indeks[stemming]
        kata = praproses(kueri, stemming, self.kamus_stem)
        if metode == "bm25":
            kontribusi = skor_bm25(indeks, kata, k1, b)
        elif metode == "tfidf":
            kontribusi = skor_tfidf(indeks, kata)
        else:
            raise ValueError(f"Metode tidak dikenal: {metode}")

        if kategori:
            kontribusi = {i: k for i, k in kontribusi.items() if self.berita[i]["kategori"] == kategori}
        hasil = [{**self.berita[i], "skor": skor, "kontribusi": kontribusi[i]}
                 for i, skor in urutkan(kontribusi, jumlah)]
        return {"kata": kata, "hasil": hasil, "total": len(kontribusi),
                "waktu_ms": (time.perf_counter() - mulai) * 1000}


    def rincian(self, berita, metode="bm25", stemming=True):
        """tf, df, idf, dan kontribusi tiap kata pada satu hasil pencarian."""
        indeks = self.indeks[stemming]
        hitung_idf = idf_bm25 if metode == "bm25" else idf_tfidf
        return [{"Kata": kata,
                 "tf": next(tf for i, tf in indeks.posting[kata] if i == berita["id"]),
                 "df": indeks.df(kata),
                 "idf": round(hitung_idf(indeks.jumlah_dokumen, indeks.df(kata)), 3),
                 "Kontribusi skor": round(nilai, 3)}
                for kata, nilai in berita["kontribusi"].items()]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    kueri = " ".join(sys.argv[1:]) or "revisi uu kpk"
    mesin = MesinPencari()
    for metode in ("bm25", "tfidf"):
        jawaban = mesin.cari(kueri, metode, jumlah=5)
        print(f"\n[{metode}] kata: {jawaban['kata']} | {jawaban['total']} berita | {jawaban['waktu_ms']:.1f} ms")
        for urutan, h in enumerate(jawaban["hasil"], 1):
            print(f"  {urutan}. {h['skor']:.3f}  {h['judul']}  ({h['penerbit']}, {h['kategori']}, {h['tanggal']})")


if __name__ == "__main__":
    main()
