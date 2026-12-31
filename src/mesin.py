"""Tahap 5: mesin pencari yang dipakai bersama oleh aplikasi dan evaluasi.

Coba dari terminal:  python -m src.mesin "revisi uu kpk"
"""
import json
import math
import sys
import time
from collections import Counter

import pandas as pd

from src.bangun_indeks import BERKAS_INDEKS, BERKAS_KAMUS, BERKAS_RINGKAS
from src.indeks import InvertedIndex
from src.pemeringkatan import (B, K1, bobot_tfidf, idf_bm25, idf_tfidf, skor_bm25, skor_tfidf,
                               urutkan)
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

    def isi_posting(self, kata_kueri, stemming=True, contoh=5):
        """Isi inverted index untuk tiap kata kueri (hanya beberapa posting pertama)."""
        indeks = self.indeks[stemming]
        baris = []
        for kata in dict.fromkeys(kata_kueri):
            posting = indeks.posting.get(kata, [])
            isi = ", ".join(f"{i} ({tf}x)" for i, tf in posting[:contoh])
            baris.append({"Kata": kata, "df": len(posting),
                          "Nomor berita (tf)": (isi + (", ..." if len(posting) > contoh else "")) or "tidak ada di indeks"})
        return baris

    def angka_hitungan(self, berita, kata_kueri, metode="bm25", stemming=True, k1=K1, b=B):
        """Angka yang masuk ke rumus untuk kata dengan kontribusi terbesar pada satu berita."""
        indeks = self.indeks[stemming]
        N, d = indeks.jumlah_dokumen, berita["id"]
        kata = max(berita["kontribusi"], key=berita["kontribusi"].get)
        angka = {"kata": kata, "tf": next(tf for i, tf in indeks.posting[kata] if i == d),
                 "nilai": berita["kontribusi"][kata]}
        tf_kueri = Counter(kata_kueri)
        if metode == "bm25":
            return {**angka, "tf_kueri": tf_kueri[kata], "idf": idf_bm25(N, indeks.df(kata)), "k1": k1, "b": b,
                    "panjang": indeks.panjang_dokumen[d], "avgdl": indeks.rata_panjang}
        bobot = {k: bobot_tfidf(tf, idf_tfidf(N, indeks.df(k))) for k, tf in tf_kueri.items() if indeks.df(k)}
        return {**angka, "bobot_kueri": bobot[kata],
                "bobot_berita": bobot_tfidf(angka["tf"], idf_tfidf(N, indeks.df(kata))),
                "norma_kueri": math.sqrt(sum(w * w for w in bobot.values())), "norma_berita": indeks.norma[d]}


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
