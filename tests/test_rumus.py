"""Uji rumus pada korpus mini yang skornya dihitung manual.

d0 = beras beras harga        (|d| = 3)
d1 = harga cabai              (|d| = 2)
d2 = banjir jakarta kota besar (|d| = 4)
N = 3, avgdl = 3, df(beras) = 1, df(harga) = 2. Kueri: "beras harga".
"""
import tempfile
import unittest
from pathlib import Path

from src.indeks import InvertedIndex
from src.pemeringkatan import skor_bm25, skor_tfidf, urutkan

DOKUMEN = [["beras", "beras", "harga"], ["harga", "cabai"], ["banjir", "jakarta", "kota", "besar"]]
KUERI = ["beras", "harga"]


def total(kontribusi):
    return {i: sum(k.values()) for i, k in kontribusi.items()}


class UjiIndeks(unittest.TestCase):
    def setUp(self):
        self.indeks = InvertedIndex.bangun(DOKUMEN)

    def test_posting_dan_statistik(self):
        self.assertEqual(self.indeks.posting["harga"], [(0, 1), (1, 1)])
        self.assertEqual(self.indeks.posting["beras"], [(0, 2)])
        self.assertEqual((self.indeks.jumlah_dokumen, self.indeks.rata_panjang), (3, 3))
        self.assertEqual((self.indeks.df("harga"), self.indeks.df("tidakada")), (2, 0))

    def test_simpan_lalu_muat_memberi_skor_sama(self):
        with tempfile.TemporaryDirectory() as folder:
            berkas = Path(folder) / "indeks.json"
            self.indeks.simpan(berkas)
            dimuat = InvertedIndex.muat(berkas)
        self.assertEqual(skor_bm25(dimuat, KUERI), skor_bm25(self.indeks, KUERI))
        self.assertEqual(skor_tfidf(dimuat, KUERI), skor_tfidf(self.indeks, KUERI))


class UjiRumus(unittest.TestCase):
    def setUp(self):
        self.indeks = InvertedIndex.bangun(DOKUMEN)

    def test_bm25(self):
        # idf(beras) = ln(1 + 2,5/1,5) = 0,980829 ; idf(harga) = ln(1 + 1,5/2,5) = 0,470004
        # d0: beras 0,980829 x 2 x 2,2 / (2 + 1,2) = 1,348640 ; harga 0,470004 x 2,2 / 2,2 = 0,470004
        # d1: harga 0,470004 x 2,2 / (1 + 1,2 x 0,75) = 0,544215
        skor = total(skor_bm25(self.indeks, KUERI, k1=1.2, b=0.75))
        self.assertAlmostEqual(skor[0], 1.818644, places=5)
        self.assertAlmostEqual(skor[1], 0.544215, places=5)
        self.assertNotIn(2, skor)  # tidak memuat kata kueri

    def test_tfidf_cosine(self):
        # idf(beras) = idf(cabai) = ln 3 = 1,098612 ; idf(harga) = ln 1,5 = 0,405465
        # d0 = (1,860100 ; 0,405465), norma 1,903779 ; kueri = (1,098612 ; 0,405465), norma 1,171047
        # cos(q, d0) = 2,207931 / (1,903779 x 1,171047) = 0,990363 ; cos(q, d1) = 0,119883
        skor = total(skor_tfidf(self.indeks, KUERI))
        self.assertAlmostEqual(skor[0], 0.990363, places=5)
        self.assertAlmostEqual(skor[1], 0.119883, places=5)

    def test_b_nol_mengabaikan_panjang_dokumen(self):
        indeks = InvertedIndex.bangun([["a"], ["a", "x", "y", "z"], ["w"]])
        tanpa, dengan = total(skor_bm25(indeks, ["a"], b=0)), total(skor_bm25(indeks, ["a"], b=1))
        self.assertAlmostEqual(tanpa[0], tanpa[1])
        self.assertGreater(dengan[0], dengan[1])

    def test_kata_tidak_dikenal(self):
        self.assertEqual(skor_bm25(self.indeks, ["xyz"]), {})
        self.assertEqual(skor_tfidf(self.indeks, ["xyz"]), {})

    def test_urutan_skor_sama_memakai_id(self):
        self.assertEqual(urutkan({5: {"a": 1.0}, 2: {"a": 1.0}, 9: {"a": 2.0}}, 2), [(9, 2.0), (2, 1.0)])


if __name__ == "__main__":
    unittest.main()
