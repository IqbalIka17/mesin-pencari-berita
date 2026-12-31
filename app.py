"""Antarmuka Streamlit untuk Mesin Pencari Berita.

Algoritma berada di folder src/; berkas ini hanya mengatur tampilan.
"""
import html
from pathlib import Path

import streamlit as st

from src.mesin import MesinPencari
from src.pemeringkatan import B, K1
from src.praproses import langkah_praproses
from src.tampilan import RUMUS, gaya_latar, kartu_berita, latex_hitungan

NAMA_METODE = {"bm25": "BM25", "tfidf": "TF-IDF + Cosine"}
SEMUA = "Semua kategori"
CONTOH_KUERI = {
    "Kueri biasa": "revisi UU KPK",
    "Kata berimbuhan": "membakar hutan",
    "Huruf besar dan tanda baca": "HARGA EMAS, naik!",
    "Hanya stopword": "yang di dan",
    "Tidak ada di korpus": "qwertyzxcv",
}

st.set_page_config(page_title="Mesin Pencari Berita", page_icon="📰", layout="wide")


def versi_berkas():
    """Berubah setiap kali kode, indeks, atau gambar diperbarui, supaya cache lama tidak dipakai lagi."""
    akar = Path(__file__).resolve().parent
    return max(p.stat().st_mtime_ns for f in ("src", "index", "assets") for p in (akar / f).iterdir() if p.is_file())


@st.cache_resource(show_spinner="Memuat indeks...", max_entries=1)
def muat_mesin(versi):
    """Indeks dimuat satu kali per versi, lalu dipakai bersama oleh semua pencarian."""
    return MesinPencari()


@st.cache_data(max_entries=1)
def muat_latar(versi):
    return gaya_latar()


def isi_kueri(teks):
    """Dipanggil tombol contoh: mengisi kolom kata kunci, lalu halaman dijalankan ulang."""
    st.session_state["kueri"] = teks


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


def halaman_cara_kerja(mesin, kueri, opsi):
    """Menjelaskan pencarian yang sedang berjalan dengan angka dari mesin yang sama."""
    metode, stemming = opsi["metode"], opsi["stemming"]
    indeks = mesin.indeks[stemming]
    with st.container(border=True, key="kartu-langkah-0"):
        st.subheader("Pengindeksan")
        st.markdown(f"""
Dikerjakan satu kali sebelum aplikasi dijalankan.

1. Judul dan isi **{indeks.jumlah_dokumen}** berita diproses seperti kueri di bawah: huruf kecil,
   tokenisasi, stopword removal{", lalu stemming" if stemming else " (stemming sedang dimatikan)"}.
2. Tiap kata dicatat di **inverted index**: kata itu ada di berita nomor berapa dan muncul berapa kali (tf).
   Hasilnya **{len(indeks.posting)}** kata unik.
3. Panjang tiap berita disimpan untuk BM25 (rata-rata **{indeks.rata_panjang:.2f}** token), dan panjang
   vektornya untuk Cosine Similarity.
""")
    if not kueri.strip():
        st.info("Masukkan kata kunci atau pilih contoh untuk melihat pemrosesan kueri langkah demi langkah.")
        return

    with st.container(border=True, key="kartu-langkah-1"):
        st.subheader("1. Kueri diproses")
        st.caption("Kueri asli, lalu setelah diubah menjadi huruf kecil:")
        st.code(f"{kueri}\n{kueri.lower()}", language=None)
        langkah = langkah_praproses(kueri, stemming, mesin.kamus_stem)
        if langkah:
            st.caption("Kueri dipecah menjadi token, stopword dibuang, "
                       + ("lalu sisanya diubah menjadi kata dasar." if stemming else "tanpa stemming."))
            st.table(langkah)
    jawaban = mesin.cari(kueri, **opsi)
    if not jawaban["kata"]:
        st.warning("Tidak ada kata yang tersisa, jadi pencarian berhenti di sini.")
        return

    with st.container(border=True, key="kartu-langkah-2"):
        st.subheader("2. Kata dicari di inverted index")
        st.caption("df = jumlah berita yang memuat kata itu. Hanya lima isi pertama yang ditampilkan.")
        st.table(mesin.isi_posting(jawaban["kata"], stemming))
        saringan = f" dalam kategori {opsi['kategori']}" if opsi["kategori"] else ""
        st.markdown(f"**{jawaban['total']}** berita{saringan} memuat minimal satu kata kueri dan menjadi kandidat.")
    if not jawaban["hasil"]:
        st.warning("Tidak ada kandidat, jadi tidak ada skor yang dihitung.")
        return

    teratas = jawaban["hasil"][0]
    with st.container(border=True, key="kartu-langkah-3"):
        st.subheader(f"3. Skor dihitung dengan {NAMA_METODE[metode]}")
        for rumus in RUMUS[metode]:
            st.latex(rumus)
        st.html(f"Contoh pada hasil teratas: <b>{html.escape(teratas['judul'])}</b>")
        st.caption("Kata dengan kontribusi terbesar, dengan angka yang sudah dimasukkan ke rumus:")
        angka = mesin.angka_hitungan(teratas, jawaban["kata"], metode, stemming, opsi["k1"], opsi["b"])
        st.latex(latex_hitungan(metode, angka))
        st.caption("Kontribusi semua kata pada berita itu:")
        st.table(mesin.rincian(teratas, metode, stemming))
        st.markdown(f"Jumlah kontribusi = skor berita = **{teratas['skor']:.3f}**")

    with st.container(border=True, key="kartu-langkah-4"):
        st.subheader("4. Berita diurutkan")
        st.caption("Dari skor tertinggi. Urutan ini sama dengan yang tampil di tab Pencarian.")
        st.table([{"Peringkat": i, "Nomor berita": h["id"], "Skor": f"{h['skor']:.3f}"}
                  for i, h in enumerate(jawaban["hasil"][:5], 1)])


def halaman_tentang(mesin):
    indeks = mesin.indeks[True]
    for kolom, (nama, nilai) in zip(st.columns(3), {
        "Berita": f"{indeks.jumlah_dokumen:,}".replace(",", "."),
        "Kata unik (stemming)": f"{len(indeks.posting):,}".replace(",", "."),
        "Rata-rata panjang": f"{indeks.rata_panjang:.0f} token",
    }.items()):
        kolom.metric(nama, nilai)
    st.container(border=True, key="kartu-tentang").markdown("""
**Metode**

Inverted index, TF-IDF + Cosine Similarity, dan BM25 ditulis sendiri dengan Python. Langkahnya dapat
dilihat di tab Cara Kerja.

**Data**

Sampel 5.000 berita dari tujuh penerbit, hampir semuanya terbit pada September 2019. Sumber:
[CLICK-ID](https://data.mendeley.com/datasets/k42j7x2kpn/1) oleh Andika William dan Yunita Sari (2020),
lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Data telah dibersihkan, disampel,
dan diringkas. Hak atas isi berita tetap pada masing-masing penerbit.
""")


def main():
    versi = versi_berkas()
    st.html(muat_latar(versi))
    mesin = muat_mesin(versi)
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
        kueri = st.text_input("Kata kunci", key="kueri", placeholder="Contoh: revisi UU KPK")
        ditekan = st.form_submit_button("Cari", type="primary")

    st.caption("Coba contoh kueri:")
    with st.container(horizontal=True):
        for nama, teks in CONTOH_KUERI.items():
            st.button(nama, key=f"contoh-{nama}", help=f"Kueri: {teks}", on_click=isi_kueri, args=(teks,))

    cari, cara, banding, tentang = st.tabs(["Pencarian", "Cara Kerja", "Perbandingan metode", "Tentang"])
    with cara:
        halaman_cara_kerja(mesin, kueri, opsi)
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
