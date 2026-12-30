"""Tahap 4: rumus TF-IDF + Cosine Similarity dan BM25, ditulis sendiri.

Notasi: N = jumlah dokumen, df = jumlah dokumen yang memuat kata,
tf = frekuensi kata dalam dokumen, |d| = panjang dokumen, avgdl = rata-ratanya.
"""
import math
from collections import Counter

K1 = 1.2  # seberapa cepat pengaruh pengulangan kata menjadi jenuh
B = 0.75  # kekuatan koreksi panjang dokumen (0 = tanpa koreksi, 1 = penuh)


# ------------------------------------------------- TF-IDF + Cosine Similarity
def idf_tfidf(N, df):
    """idf = ln(N / df)"""
    return math.log(N / df)


def bobot_tfidf(tf, idf):
    """w = (1 + ln tf) x idf"""
    return (1 + math.log(tf)) * idf


def skor_tfidf(indeks, kata_kueri):
    """cos(q, d) = (q . d) / (|q| x |d|).

    Mengembalikan {id_dokumen: {kata: kontribusi}}; skor = jumlah kontribusi.
    """
    N = indeks.jumlah_dokumen
    bobot_kueri = {}
    for kata, tf in Counter(kata_kueri).items():
        if indeks.df(kata):
            bobot_kueri[kata] = bobot_tfidf(tf, idf_tfidf(N, indeks.df(kata)))
    norma_kueri = math.sqrt(sum(w * w for w in bobot_kueri.values()))

    kontribusi = {}
    for kata, bobot_q in bobot_kueri.items():
        idf = idf_tfidf(N, indeks.df(kata))
        for id_dokumen, tf in indeks.posting[kata]:
            penyebut = norma_kueri * indeks.norma[id_dokumen]
            nilai = bobot_q * bobot_tfidf(tf, idf) / penyebut if penyebut else 0.0
            kontribusi.setdefault(id_dokumen, {})[kata] = nilai
    return kontribusi


# ------------------------------------------------------------------------ BM25
def idf_bm25(N, df):
    """idf = ln(1 + (N - df + 0,5) / (df + 0,5))"""
    return math.log(1 + (N - df + 0.5) / (df + 0.5))


def skor_bm25(indeks, kata_kueri, k1=K1, b=B):
    """skor(q, d) = jumlah idf x tf x (k1 + 1) / (tf + k1 x (1 - b + b x |d| / avgdl)).

    Mengembalikan {id_dokumen: {kata: kontribusi}}; skor = jumlah kontribusi.
    """
    N, avgdl = indeks.jumlah_dokumen, indeks.rata_panjang
    kontribusi = {}
    for kata, tf_kueri in Counter(kata_kueri).items():
        if not indeks.df(kata):
            continue
        idf = idf_bm25(N, indeks.df(kata))
        for id_dokumen, tf in indeks.posting[kata]:
            koreksi_panjang = 1 - b + b * indeks.panjang_dokumen[id_dokumen] / avgdl
            nilai = tf_kueri * idf * tf * (k1 + 1) / (tf + k1 * koreksi_panjang)
            kontribusi.setdefault(id_dokumen, {})[kata] = nilai
    return kontribusi


# ----------------------------------------------------------------- pemeringkatan
def urutkan(kontribusi, jumlah=10):
    """Mengurutkan dokumen dari skor tertinggi. Skor sama: id terkecil dahulu."""
    skor = [(sum(per_kata.values()), id_dokumen) for id_dokumen, per_kata in kontribusi.items()]
    skor.sort(key=lambda s: (-s[0], s[1]))
    return [(id_dokumen, nilai) for nilai, id_dokumen in skor[:jumlah]]
