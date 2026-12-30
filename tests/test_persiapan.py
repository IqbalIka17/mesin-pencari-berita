"""Uji pembersihan teks, tanggal, dan pemetaan kategori."""
import unittest

from src.persiapan_data import bersihkan_isi, petakan_kategori, seragamkan_tanggal
from src.praproses import praproses


class UjiPersiapan(unittest.TestCase):
    def test_kode_situs_dan_tag_detik_dibuang(self):
        isi = ("Medan - Bobby maju.Dia siap.Baca juga: Operasi Patuh di Cirebon Didominasi Usia ProduktifPelaksanaan "
               "operasi lancar. googletag.cmd.push(function() { googletag.display('div-1'); }); (fdn/fdn) medan nasdem")
        self.assertEqual(bersihkan_isi(isi, "detikNews"),
                         "Medan - Bobby maju. Dia siap. Pelaksanaan operasi lancar.")

    def test_koma_yatim_dibuang_tanpa_merusak_angka(self):
        self.assertEqual(bersihkan_isi("Laga melawan  , pada , pertama naik 1,37 persen.,Bukan main", "kompas"),
                         "Laga melawan pada pertama naik 1,37 persen. Bukan main.")

    def test_tanggal(self):
        for teks in ("2019-09-13", "13/09/2019", "13 September 2019", "13 Sep 2019", "2019/09/13"):
            self.assertEqual(seragamkan_tanggal(teks), "2019-09-13")
        self.assertEqual(seragamkan_tanggal("kemarin"), "")

    def test_kategori(self):
        self.assertEqual(petakan_kategori("Sepak Bola", "Sepak Bola"), "Olahraga")
        self.assertEqual(petakan_kategori("News", "International"), "Internasional")
        self.assertEqual(petakan_kategori("Khazanah", "Khazanah"), "Lainnya")

    def test_praproses(self):
        self.assertEqual(praproses("Pendidikan yang BERKUALITAS di 2019!"), ["didik", "kualitas", "2019"])
        self.assertEqual(praproses("Pendidikan yang baik", stemming=False)[0], "pendidikan")


if __name__ == "__main__":
    unittest.main()
