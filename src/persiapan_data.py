"""Tahap 1: membersihkan CLICK-ID dan membentuk korpus 5.000 berita.

Jalankan dari folder proyek:  python -m src.persiapan_data
Masukan : data/mentah/*.csv
Keluaran: data/korpus.csv
"""
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parent.parent
FOLDER_MENTAH = AKAR / "data" / "mentah"
BERKAS_KORPUS = AKAR / "data" / "korpus.csv"

# nama berkas -> nama penerbit yang ditampilkan
PENERBIT = {
    "detikNews": "detikNews",
    "kompas": "Kompas",
    "liputan6": "Liputan6",
    "okezone": "Okezone",
    "republika": "Republika",
    "sindonews": "Sindonews",
    "tempo": "Tempo",
}
JUMLAH_KORPUS = 5000
MINIMAL_KATA = 50
SEED = 42

# ---------------------------------------------------------------- kategori
KATEGORI = {
    "Nasional": ["news", "nasional", "regional", "daerah", "metro", "detiknews"],
    "Olahraga": ["bola", "sepak bola", "sports", "sport"],
    "Ekonomi": ["money", "properti", "bisnis", "economy", "ekonomi", "ekbis"],
    "Gaya Hidup": ["lifestyle", "travel", "health", "leisure", "gaya", "cantik"],
    "Teknologi & Otomotif": ["tekno", "techno", "sains", "otomotif", "autotekno",
                             "oto tek", "telko highlight"],
    "Internasional": ["global", "international", "dunia"],
    "Hiburan": ["entertainment", "showbiz", "celebrity", "seleb"],
}
PETA_KATEGORI = {asal: tujuan for tujuan, daftar in KATEGORI.items() for asal in daftar}
SUB_INTERNASIONAL = {"internasional", "international", "abc-australia", "dw"}


def petakan_kategori(kategori, subkategori):
    """Menyeragamkan nama kategori dari tujuh penerbit."""
    kat, sub = kategori.strip().lower(), subkategori.strip().lower()
    if kat in ("news", "detiknews") and sub in SUB_INTERNASIONAL:
        return "Internasional"
    if kat == "detiknews" and sub in ("kolom", "pro kontra"):
        return "Lainnya"
    if (kat, sub) in {("leisure", "senggang"), ("lifestyle", "music"), ("lifestyle", "cinefilm")}:
        return "Hiburan"
    return PETA_KATEGORI.get(kat, "Lainnya")


# ----------------------------------------------------------------- tanggal
BULAN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6, "jul": 7,
         "agu": 8, "agt": 8, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11,
         "des": 12, "dec": 12}


def seragamkan_tanggal(teks):
    """Mengubah berbagai format tanggal menjadi YYYY-MM-DD ('' jika gagal)."""
    if cocok := re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", teks):      # 2019-09-13
        tahun, bulan, hari = map(int, cocok.groups())
    elif cocok := re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", teks):          # 17/09/2019
        hari, bulan, tahun = map(int, cocok.groups())
    elif cocok := re.match(r"(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4})", teks):  # 13 September 2019
        hari, tahun = int(cocok[1]), int(cocok[3])
        bulan = BULAN.get(cocok[2].lower(), 0)
    else:
        return ""
    return f"{tahun:04d}-{bulan:02d}-{hari:02d}" if 1 <= bulan <= 12 and 1 <= hari <= 31 else ""


# ------------------------------------------------------------- isi berita
def bersihkan_detik(isi):
    """Membuang sisa kode situs, tautan 'Baca juga', dan tag di akhir artikel."""
    # Kode iklan diganti baris baru supaya batas antarkalimat tetap terlihat.
    isi = re.sub(r"googletag\.cmd\.push\(function\(\)\s*\{.*?\}\);?", "\n", isi, flags=re.S)
    isi = re.sub(r"window\.googletag = window\.googletag \|\| \{cmd: \[\]\};", " ", isi)
    isi = re.sub(r"(?://\s*)+var tt_comment.*\}", " ", isi, flags=re.S)
    isi = re.sub(r"View in Single Page.*$", " ", isi, flags=re.S)
    # Judul 'Baca juga' menempel dengan kalimat berikutnya, misalnya
    # "...Usia ProduktifPelaksanaan operasi...". Batasnya: huruf kecil/tanda baca
    # yang langsung diikuti huruf besar, tanda kutip, atau baris baru.
    batas = (r"(?=\n|$|\s[\"“])|(?<=[a-z0-9!?.)'\"])(?=[A-Z\"“])"
             r"|(?<=[A-Z]{2})(?=[A-Z][a-z])")
    isi = re.sub(rf"Baca juga:?\s*[^\n]{{10,200}}?(?:{batas})", " ", isi)
    isi = re.sub(r"(?:Simak|Tonton|Lihat|Saksikan)[^.\[]{0,200}\[Gambas:[^\]]*\]", " ", isi)
    isi = re.sub(r"\[Gambas:[^\]]*\]", " ", isi)
    # Inisial wartawan "(fdn/fdn)" menandai akhir artikel; setelahnya hanya tag.
    inisial = list(re.finditer(r"\([a-z]{2,8}/[a-z]{2,8}\)", isi))
    if inisial and len(isi) - inisial[-1].end() <= 300:
        isi = isi[:inisial[-1].start()]
    # Beri spasi pada kalimat yang menempel: "maju.Bobby" -> "maju. Bobby"
    return re.sub(r"(?<=[a-z0-9)\"”][.!?])(?=[A-Z“]|\"\w)", " ", isi)


def bersihkan_isi(isi, berkas):
    """Merapikan isi berita dari satu penerbit."""
    if berkas == "detikNews":
        isi = bersihkan_detik(isi)
    isi = re.sub(r"^[\s,]*(?:REPUBLIKA|TEMPO)\.CO(?:\.ID)?\s*,?", "", isi)
    isi = re.sub(r"https?://\S+|pic\.twitter\.com/\S+", " ", isi)
    isi = re.sub(r"<[a-zA-Z/][^>]*>", "", isi)
    isi = re.sub(r"(?:Baca juga|Baca Juga|BACA JUGA)\s*:?", " ", isi)
    return rapikan_tanda_baca(isi).strip(" ,-–.\u00a0") + "."


def rapikan_tanda_baca(teks):
    """Di dataset, koma menjadi pemisah paragraf dan bekas tautan yang hilang."""
    teks = re.sub(r"([.!?:][\"”’)]?)\s*,+\s*", r"\1 ", teks)     # "ini.,Pada" -> "ini. Pada"
    teks = re.sub(r"\([\s,]*\)", " ", teks)                      # "( ,)"      -> ""
    teks = re.sub(r"\(\s*,\s*", "(", teks)
    teks = re.sub(r"\s*,(?:\s*,)+\s*|\s+,\s*", " ", teks)       # koma yatim
    teks = re.sub(r",(?=[A-Za-z“]|\"\w)", ", ", teks)
    teks = re.sub(r"\s+", " ", teks)
    return re.sub(r"[ ,]+(?=[.!?])| (?=,)", "", teks).strip()


def kunci(teks):
    """Bentuk ringkas teks untuk mendeteksi duplikat."""
    return re.sub(r"\W+", " ", teks.lower()).strip()


def berbahasa_inggris(isi):
    kata = isi.lower().split()
    return sum(k in ("the", "and", "of", "with") for k in kata) / max(len(kata), 1) > 0.06


# --------------------------------------------------------------- alur utama
def baca_mentah():
    bagian = []
    for berkas, penerbit in PENERBIT.items():
        data = pd.read_csv(FOLDER_MENTAH / f"{berkas}.csv", dtype=str,
                           encoding="utf-8-sig", keep_default_na=False)
        data["berkas"], data["penerbit"] = berkas, penerbit
        bagian.append(data)
    return pd.concat(bagian, ignore_index=True)


def bersihkan_paralel(data):
    """Membersihkan isi dengan beberapa proses sekaligus agar cepat."""
    with ProcessPoolExecutor(max_workers=6) as proses:
        return list(proses.map(bersihkan_isi, data.content, data.berkas, chunksize=500))


def bersihkan(data):
    """Mengembalikan data bersih dan catatan jumlah yang dibuang."""
    catatan = [("baris asli", len(data))]

    def saring(kondisi, alasan):
        nonlocal data
        sebelum = len(data)
        data = data[kondisi]
        catatan.append((f"dibuang: {alasan}", sebelum - len(data)))

    saring(data.url != "url", "baris judul kolom yang terulang")
    data = data.assign(
        judul=data.title.map(rapikan_tanda_baca),
        isi=bersihkan_paralel(data),
    )
    saring(data.judul != "", "tanpa judul")
    saring(data.isi.str.split().str.len() >= MINIMAL_KATA, f"isi di bawah {MINIMAL_KATA} kata")
    saring(~data.url.duplicated(), "duplikat URL")
    saring(~data.isi.map(kunci).duplicated(), "duplikat isi")
    saring(~data.isi.map(berbahasa_inggris), "berbahasa Inggris")
    catatan.append(("bersih", len(data)))
    return data, catatan


def ambil_sampel(data):
    """Sampel acak dengan jumlah seimbang dari tiap penerbit."""
    dasar, sisa = divmod(JUMLAH_KORPUS, len(PENERBIT))
    bagian = [data[data.berkas == berkas].sample(dasar + (i < sisa), random_state=SEED)
              for i, berkas in enumerate(PENERBIT)]
    return pd.concat(bagian, ignore_index=True)


def main():
    bersih, catatan = bersihkan(baca_mentah())
    sampel = ambil_sampel(bersih)
    korpus = pd.DataFrame({
        "id": range(len(sampel)),
        "judul": sampel.judul,
        "isi": sampel.isi,
        "penerbit": sampel.penerbit,
        "kategori": [petakan_kategori(k, s) for k, s in zip(sampel.category, sampel["sub-category"])],
        "tanggal": sampel.date.str.strip().map(seragamkan_tanggal),
        "url": sampel.url.str.strip(),
    })
    korpus.to_csv(BERKAS_KORPUS, index=False, encoding="utf-8")
    for nama, jumlah in catatan:
        print(f"{nama:45s} {jumlah:>7,}")
    print(f"\nKorpus: {len(korpus):,} berita -> {BERKAS_KORPUS}")
    print(korpus.penerbit.value_counts().to_string())
    print(korpus.kategori.value_counts().to_string())


if __name__ == "__main__":
    main()
