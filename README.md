# Mesin Pencari Berita Bahasa Indonesia

Aplikasi temu kembali informasi untuk mencari dan memeringkat berita berbahasa Indonesia.
Inverted index, TF-IDF + Cosine Similarity, dan BM25 ditulis sendiri dengan Python.

## Fitur

- Pencarian dengan BM25 atau TF-IDF + Cosine Similarity
- Stemming bahasa Indonesia yang dapat diaktifkan atau dinonaktifkan
- Filter kategori, serta pengaturan parameter `k1` dan `b`
- Rincian skor tiap kata (tf, df, idf, kontribusi)
- Perbandingan hasil dua metode secara berdampingan

## Struktur

| Berkas | Isi |
|---|---|
| `app.py` | Antarmuka Streamlit |
| `src/praproses.py` | Tokenisasi, stopword removal, stemming |
| `src/indeks.py` | Inverted index |
| `src/pemeringkatan.py` | Rumus TF-IDF dan BM25 |
| `src/mesin.py` | Mesin pencari |
| `src/tampilan.py` | Kartu hasil, sorotan kata, rumus, dan gambar latar |
| `src/persiapan_data.py` | Pembersihan dataset |
| `src/bangun_indeks.py` | Pembuatan indeks |
| `index/` | Indeks dan ringkasan berita yang dipakai aplikasi |
| `tests/` | Pengujian |

## Menjalankan

```
pip install -r requirements.txt
streamlit run app.py
```

Pengujian: `python -m unittest discover -s tests -t .`

Untuk membuat ulang indeks, unduh `raw_click_id_csv.zip` dari sumber di bawah, ekstrak ke
`data/mentah/`, lalu jalankan `python -m src.persiapan_data` dan `python -m src.bangun_indeks`.

## Data

William, A., & Sari, Y. (2020). *CLICK-ID: A Novel Dataset for Indonesian Clickbait Headlines*.
Mendeley Data, V1. https://doi.org/10.17632/k42j7x2kpn.1, lisensi
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Perubahan yang dilakukan: data dibersihkan, diambil sampel 5.000 berita dari tujuh penerbit,
kategorinya diseragamkan, dan isinya diringkas menjadi cuplikan pendek. Teks lengkap berita tidak
disertakan. Hak atas isi berita tetap pada masing-masing penerbit.
