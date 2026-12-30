"""Tahap 3: inverted index beserta statistik yang dibutuhkan TF-IDF dan BM25."""
import json
import math
from collections import Counter

from src.pemeringkatan import bobot_tfidf, idf_tfidf


class InvertedIndex:
    """Memetakan kata ke dokumen yang memuatnya.

    posting         : {kata: [(id_dokumen, tf), ...]}
    panjang_dokumen : [jumlah token tiap dokumen]
    norma           : [panjang vektor TF-IDF tiap dokumen]
    """

    def __init__(self):
        self.posting = {}
        self.panjang_dokumen = []
        self.norma = []

    # ---- statistik
    @property
    def jumlah_dokumen(self):  # N
        return len(self.panjang_dokumen)

    @property
    def rata_panjang(self):  # avgdl
        return sum(self.panjang_dokumen) / max(self.jumlah_dokumen, 1)

    def df(self, kata):
        """Jumlah dokumen yang memuat kata."""
        return len(self.posting.get(kata, ()))

    # ---- pembangunan
    @classmethod
    def bangun(cls, dokumen):
        """dokumen: daftar berisi daftar token; id dokumen = nomor urutnya."""
        indeks = cls()
        for id_dokumen, token in enumerate(dokumen):
            indeks.panjang_dokumen.append(len(token))
            for kata, tf in Counter(token).items():
                indeks.posting.setdefault(kata, []).append((id_dokumen, tf))
        indeks._hitung_norma()
        return indeks

    def _hitung_norma(self):
        """Norma = akar jumlah kuadrat bobot TF-IDF semua kata dalam dokumen."""
        kuadrat = [0.0] * self.jumlah_dokumen
        for daftar in self.posting.values():
            idf = idf_tfidf(self.jumlah_dokumen, len(daftar))
            for id_dokumen, tf in daftar:
                kuadrat[id_dokumen] += bobot_tfidf(tf, idf) ** 2
        self.norma = [math.sqrt(k) for k in kuadrat]

    # ---- penyimpanan
    def simpan(self, berkas):
        with open(berkas, "w", encoding="utf-8") as f:
            json.dump(self.__dict__, f, ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def muat(cls, berkas):
        indeks = cls()
        with open(berkas, encoding="utf-8") as f:
            indeks.__dict__.update(json.load(f))
        return indeks
