"""Uji mesin pencari pada korpus asli (perlu index/; satu uji perlu data/korpus.csv)."""
import math
import unittest

import numpy as np
import pandas as pd

from src.bangun_indeks import BERKAS_KORPUS
from src.mesin import MesinPencari
from src.praproses import langkah_praproses, praproses

KUERI = ["revisi uu kpk", "kabut asap kebakaran hutan", "habibie meninggal dunia",
         "liga champions real madrid", "harga emas naik"]


class UjiMesin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesin = MesinPencari()

    def id_hasil(self, kueri, **opsi):
        return [h["id"] for h in self.mesin.cari(kueri, **opsi)["hasil"]]

    def test_huruf_besar_dan_tanda_baca_tidak_berpengaruh(self):
        self.assertEqual(self.id_hasil("REVISI, UU: KPK!?"), self.id_hasil("revisi uu kpk"))

    def test_kueri_kosong_dan_hanya_stopword(self):
        for kueri in ("", "   ", "?!", "yang di dan"):
            jawaban = self.mesin.cari(kueri)
            self.assertEqual((jawaban["kata"], jawaban["hasil"]), ([], []))

    def test_kata_yang_tidak_ada(self):
        for metode in ("bm25", "tfidf"):
            jawaban = self.mesin.cari("qwertyzxcv", metode)
            self.assertTrue(jawaban["kata"])
            self.assertEqual(jawaban["total"], 0)

    def test_filter_kategori(self):
        hasil = self.mesin.cari("jakarta", kategori="Olahraga", jumlah=50)["hasil"]
        self.assertTrue(hasil)
        self.assertEqual({h["kategori"] for h in hasil}, {"Olahraga"})

    def test_stemming_menyamakan_imbuhan(self):
        self.assertEqual(self.id_hasil("kebakaran"), self.id_hasil("membakar"))
        self.assertNotEqual(self.id_hasil("kebakaran", stemming=False), self.id_hasil("membakar", stemming=False))

    def test_skor_terurut_dan_sama_dengan_jumlah_kontribusi(self):
        for metode in ("bm25", "tfidf"):
            hasil = self.mesin.cari(KUERI[0], metode)["hasil"]
            skor = [h["skor"] for h in hasil]
            self.assertEqual(skor, sorted(skor, reverse=True))
            for h in hasil:
                self.assertAlmostEqual(h["skor"], sum(h["kontribusi"].values()))

    def test_rincian_cocok_dengan_skor(self):
        for metode in ("bm25", "tfidf"):
            berita = self.mesin.cari(KUERI[1], metode)["hasil"][0]
            rincian = self.mesin.rincian(berita, metode)
            self.assertAlmostEqual(sum(r["Kontribusi skor"] for r in rincian), berita["skor"], places=2)

    def test_langkah_praproses_sama_dengan_kueri_yang_dicari(self):
        for kueri in KUERI + ["Yang MEMBAKAR hutan, di Riau!", "yang di dan", "?!"]:
            for stemming in (True, False):
                langkah = langkah_praproses(kueri, stemming, self.mesin.kamus_stem)
                self.assertEqual([x["Kata akhir"] for x in langkah if x["Status"] == "dipakai"],
                                 self.mesin.cari(kueri, stemming=stemming)["kata"])

    def test_isi_posting(self):
        ada, tidak = self.mesin.isi_posting(["kpk", "qwertyzxcv", "kpk"])
        self.assertEqual(ada["df"], self.mesin.cari("kpk")["total"])
        self.assertEqual((tidak["df"], tidak["Nomor berita (tf)"]), (0, "tidak ada di indeks"))

    def test_angka_hitungan_menghasilkan_kontribusi_yang_sama(self):
        for kueri in KUERI + ["kpk kpk revisi"]:
            for stemming in (True, False):
                jawaban = self.mesin.cari(kueri, "bm25", stemming, k1=1.7, b=0.4)
                a = self.mesin.angka_hitungan(jawaban["hasil"][0], jawaban["kata"], "bm25", stemming, 1.7, 0.4)
                self.assertAlmostEqual(a["nilai"], a["tf_kueri"] * a["idf"] * a["tf"] * (a["k1"] + 1) / (
                    a["tf"] + a["k1"] * (1 - a["b"] + a["b"] * a["panjang"] / a["avgdl"])))
                jawaban = self.mesin.cari(kueri, "tfidf", stemming)
                a = self.mesin.angka_hitungan(jawaban["hasil"][0], jawaban["kata"], "tfidf", stemming)
                self.assertAlmostEqual(a["nilai"], a["bobot_kueri"] * a["bobot_berita"]
                                       / (a["norma_kueri"] * a["norma_berita"]))

    @unittest.skipUnless(BERKAS_KORPUS.exists(), "data/korpus.csv tidak tersedia")
    def test_sama_dengan_hitungan_matriks_numpy(self):
        """Menghitung ulang langsung dari teks dengan cara lain, tanpa inverted index."""
        teks = [praproses(b["judul"] + " " + b["isi"], True, self.mesin.kamus_stem) for b in pd.read_csv(BERKAS_KORPUS, keep_default_na=False).to_dict("records")]
        N, panjang = len(teks), np.array([len(t) for t in teks])
        df_semua = {}
        for t in teks:
            for kata in set(t):
                df_semua[kata] = df_semua.get(kata, 0) + 1
        norma = np.array([math.sqrt(sum(((1 + math.log(t.count(k))) * math.log(N / df_semua[k])) ** 2
                                        for k in set(t))) for t in teks])
        for kueri in KUERI:
            kata = praproses(kueri, True, self.mesin.kamus_stem)
            tf = np.array([[t.count(k) for k in kata] for t in teks], dtype=float)
            df = np.array([df_semua[k] for k in kata])
            bm25 = (np.log(1 + (N - df + .5) / (df + .5)) * tf * 2.2
                    / (tf + 1.2 * (.25 + .75 * panjang / panjang.mean())[:, None])).sum(1)
            idf = np.log(N / df)
            w = np.where(tf > 0, 1 + np.log(np.maximum(tf, 1)), 0) * idf
            tfidf = w @ idf / (norma * np.linalg.norm(idf))
            for metode, acuan in (("bm25", bm25), ("tfidf", tfidf)):
                jawaban = self.mesin.cari(kueri, metode, jumlah=N)
                self.assertEqual(jawaban["total"], int((tf.sum(1) > 0).sum()))
                for h in jawaban["hasil"]:
                    self.assertAlmostEqual(h["skor"], acuan[h["id"]], places=9)


if __name__ == "__main__":
    unittest.main()
