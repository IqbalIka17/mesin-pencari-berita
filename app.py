"""Antarmuka Streamlit untuk Mesin Pencari Berita.

Algoritma berada di folder src/; berkas ini hanya mengatur tampilan.
"""
import streamlit as st

from src.mesin import MesinPencari
from src.pemeringkatan import B, K1
from src.tampilan import gaya_latar, kartu_berita

NAMA_METODE = {"bm25": "BM25", "tfidf": "TF-IDF + Cosine"}
SEMUA = "Semua kategori"

st.set_page_config(page_title="Mesin Pencari Berita", page_icon="📰", layout="wide")


@st.cache_resource(show_spinner="Memuat indeks...")
def muat_mesin():
    """Indeks dimuat satu kali, lalu dipakai bersama oleh semua pencarian."""
    return MesinPencari()


@st.cache_data
def muat_latar():
    return gaya_latar()


def tampilkan_hasil(mesin, jawaban, metode, stemming, dengan_rincian):
    for urutan, berita in enumerate(jawaban["hasil"], 1):
        # Awalan "kartu" pada key dipakai CSS untuk memberi latar pada kartu.
        with st.container(border=True, key=f"kartu-{metode}-{urutan}-{dengan_rincian}"):
            st.html(kartu_berita(urutan, berita, jawaban["kata"], stemming, mesin.kamus_stem))
            if dengan_rincian:
                with st.expander("Rincian skor"):
                    st.table(mesin.rincian(berita, metode, stemming))


def halaman_pencarian(mesin, kueri, opsi):
    jawaban = mesin.cari(kueri, **opsi)
    st.caption(f"Kata kueri setelah diproses: {', '.join(jawaban['kata'])}")
    if not jawaban["hasil"]:
        st.info("Tidak ada berita yang cocok. Coba kata lain atau pilih semua kategori.")
        return
    st.write(f"Ditemukan **{jawaban['total']}** berita ({jawaban['waktu_ms']:.1f} ms), "
             f"menampilkan {len(jawaban['hasil'])} teratas.")
    tampilkan_hasil(mesin, jawaban, opsi["metode"], opsi["stemming"], dengan_rincian=True)


def halaman_perbandingan(mesin, kueri, opsi):
    st.caption("Kueri dan pengaturan yang sama, diurutkan oleh dua metode. "
               "Skor kedua metode memakai skala berbeda, jadi bandingkan urutannya, bukan angkanya.")
    jawaban = {m: mesin.cari(kueri, **{**opsi, "metode": m}) for m in NAMA_METODE}
    sama = set.intersection(*({h["id"] for h in j["hasil"]} for j in jawaban.values()))
    st.write(f"**{len(sama)}** berita muncul di kedua daftar.")
    for kolom, (metode, isi) in zip(st.columns(2), jawaban.items()):
        with kolom:
            st.subheader(NAMA_METODE[metode])
            tampilkan_hasil(mesin, isi, metode, opsi["stemming"], dengan_rincian=False)


def halaman_tentang(mesin):
    indeks = mesin.indeks[True]
    for kolom, (nama, nilai) in zip(st.columns(3), {
        "Berita": f"{indeks.jumlah_dokumen:,}".replace(",", "."),
        "Kata unik (stemming)": f"{len(indeks.posting):,}".replace(",", "."),
        "Rata-rata panjang": f"{indeks.rata_panjang:.0f} token",
    }.items()):
        kolom.metric(nama, nilai)
    st.container(border=True, key="kartu-tentang").markdown("""
**Cara kerja**

1. Kueri diubah menjadi huruf kecil, dipecah menjadi kata, dibuang stopword-nya, lalu di-stemming.
2. Inverted index mengambil berita yang memuat minimal satu kata kueri.
3. BM25 atau TF-IDF + Cosine Similarity menghitung skor tiap berita.
4. Berita diurutkan dari skor tertinggi.

Inverted index, TF-IDF, dan BM25 ditulis sendiri dengan Python.

**Data**

Sampel 5.000 berita dari tujuh penerbit, hampir semuanya terbit pada September 2019. Sumber:
[CLICK-ID](https://data.mendeley.com/datasets/k42j7x2kpn/1) oleh Andika William dan Yunita Sari (2020),
lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Data telah dibersihkan, disampel,
dan diringkas. Hak atas isi berita tetap pada masing-masing penerbit.
""")


def main():
    st.html(muat_latar())
    mesin = muat_mesin()
    st.title("📰 Mesin Pencari Berita")

    with st.sidebar:
        st.header("Pengaturan")
        metode = st.radio("Metode", list(NAMA_METODE), format_func=NAMA_METODE.get)
        stemming = st.toggle("Stemming", value=True, help="Menyamakan kata berimbuhan, misalnya "
                             "'kebakaran' dan 'membakar'.")
        kategori = st.selectbox("Kategori", [SEMUA, *sorted({b["kategori"] for b in mesin.berita})])
        jumlah = st.slider("Jumlah hasil", 5, 30, 10, 5)
        with st.expander("Parameter BM25"):
            k1 = st.slider("k1", 0.0, 3.0, K1, 0.1, help="Pengaruh pengulangan kata.")
            b = st.slider("b", 0.0, 1.0, B, 0.05, help="Kekuatan koreksi panjang dokumen.")
    opsi = {"metode": metode, "stemming": stemming, "jumlah": jumlah, "k1": k1, "b": b,
            "kategori": None if kategori == SEMUA else kategori}

    with st.form("pencarian"):
        kueri = st.text_input("Kata kunci", placeholder="Contoh: revisi UU KPK")
        ditekan = st.form_submit_button("Cari", type="primary")

    cari, banding, tentang = st.tabs(["Pencarian", "Perbandingan metode", "Tentang"])
    with tentang:
        halaman_tentang(mesin)

    if not kueri.strip():
        pesan = "Isi kata kunci terlebih dahulu." if ditekan else None
    elif not mesin.cari(kueri, stemming=stemming)["kata"]:
        pesan = "Kueri hanya berisi kata umum atau tanda baca. Tambahkan kata yang lebih spesifik."
    else:
        with cari:
            halaman_pencarian(mesin, kueri, opsi)
        with banding:
            halaman_perbandingan(mesin, kueri, opsi)
        return
    for tab in (cari, banding):
        with tab:
            if pesan:
                st.warning(pesan)
            else:
                st.info("Masukkan kata kunci untuk mulai mencari berita.")


main()
