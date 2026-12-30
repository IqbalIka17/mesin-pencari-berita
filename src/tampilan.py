"""Fungsi bantu untuk menampilkan hasil pencarian."""
import html
import re

from src.praproses import STOPWORD, praproses


def sorot(teks, kata_kueri, stemming, kamus_stem):
    """Menandai kata yang cocok dengan kueri memakai <mark>. Teks lain di-escape."""
    kata_kueri = set(kata_kueri)

    def tandai(potongan):
        kecil = potongan.lower()
        if kecil in STOPWORD or not kata_kueri.intersection(praproses(potongan, stemming, kamus_stem)):
            return potongan
        return f"<mark>{potongan}</mark>"

    # Memecah menjadi kata dan bukan-kata, dengan pola yang sama seperti tokenisasi.
    bagian = re.split(r"([A-Za-z0-9]+)", teks)
    return "".join(tandai(b) if i % 2 else html.escape(b) for i, b in enumerate(bagian))


def kartu_berita(urutan, berita, kata_kueri, stemming, kamus_stem):
    """HTML untuk satu hasil pencarian."""
    judul = sorot(berita["judul"], kata_kueri, stemming, kamus_stem)
    cuplikan = sorot(berita["cuplikan"], kata_kueri, stemming, kamus_stem)
    keterangan = html.escape(f"{berita['penerbit']} · {berita['kategori']} · {berita['tanggal']}")
    if berita["url"].startswith(("http://", "https://")):
        alamat = html.escape(berita["url"], quote=True)
        judul = f'<a href="{alamat}" target="_blank" rel="noopener noreferrer">{judul}</a>'
    return (f'<div style="font-size:1.1rem;font-weight:600">{urutan}. {judul}</div>'
            f'<div style="opacity:.7;font-size:.85rem;margin:.2rem 0 .4rem">{keterangan} · '
            f'Skor {berita["skor"]:.3f}</div>'
            f"<div>{cuplikan}</div>")
