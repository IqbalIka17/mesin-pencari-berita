"""Uji sorotan kata dan kartu hasil."""
import unittest

from src.tampilan import gaya_latar, kartu_berita, sorot


class UjiTampilan(unittest.TestCase):
    def test_kata_berimbuhan_ikut_disorot(self):
        self.assertEqual(sorot("Kebakaran hutan!", ["bakar"], True, {}), "<mark>Kebakaran</mark> hutan!")
        self.assertEqual(sorot("Kebakaran hutan!", ["bakar"], False, {}), "Kebakaran hutan!")

    def test_latar_memuat_dua_gambar(self):
        gaya = gaya_latar()
        self.assertEqual(gaya.count("url(data:image/webp;base64,"), 2)
        self.assertEqual(gaya.count("{"), gaya.count("}"))

    def test_html_dari_data_tidak_dijalankan(self):
        berita = {"judul": "<script>x</script>", "cuplikan": 'a & "b"', "penerbit": "P", "kategori": "K",
                  "tanggal": "2019-09-13", "url": "javascript:alert(1)", "skor": 1.0}
        kartu = kartu_berita(1, berita, [], True, {})
        self.assertNotIn("<script>", kartu)
        self.assertNotIn("javascript:", kartu)


if __name__ == "__main__":
    unittest.main()
