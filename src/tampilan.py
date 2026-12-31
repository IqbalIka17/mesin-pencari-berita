"""Fungsi bantu untuk menampilkan hasil pencarian."""
import base64
import html
import re
from pathlib import Path

from src.praproses import STOPWORD, praproses

FOLDER_ASET = Path(__file__).resolve().parent.parent / "assets"


def gaya_latar(folder=FOLDER_ASET):
    """CSS gambar latar yang mengikuti tema terang atau gelap.

    light-dark(a, b) memilih warna a pada tema terang dan b pada tema gelap.
    Dua gambar ditumpuk, lalu gambar yang tidak dipakai dibuat hitam (multiply)
    sehingga tidak terlihat saat digabungkan (screen). Dengan cara ini gambar
    langsung berganti ketika pengunjung mengubah tema, tanpa memuat ulang.
    """
    def data_url(nama):
        isi = base64.b64encode((folder / nama).read_bytes()).decode("ascii")
        return f"url(data:image/webp;base64,{isi})"

    return f"""<style>
.stApp {{ isolation: isolate; }}
.stApp::before, .stApp::after {{
    content: ""; position: fixed; inset: 0; pointer-events: none;
    background-size: cover; background-position: right center; background-blend-mode: multiply;
}}
.stApp::before {{
    z-index: -2;
    background-image: linear-gradient(light-dark(white, black), light-dark(white, black)),
                      {data_url("latar-terang.webp")};
}}
.stApp::after {{
    z-index: -1; mix-blend-mode: screen;
    background-image: linear-gradient(light-dark(black, white), light-dark(black, white)),
                      {data_url("latar-gelap.webp")};
}}
[data-testid="stHeader"] {{
    background: light-dark(rgba(243, 249, 254, .8), rgba(8, 15, 24, .8)); backdrop-filter: blur(6px);
}}
[data-testid="stForm"], [class*="st-key-kartu"] {{
    background: light-dark(rgba(255, 255, 255, .9), rgba(13, 23, 35, .9));
}}
@media (max-width: 640px) {{
    .stApp::before, .stApp::after {{ background-position: 25% center; }}
}}
</style>"""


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
