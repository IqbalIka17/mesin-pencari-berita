"""Tahap 2: preprocessing teks. Dokumen dan kueri WAJIB melalui langkah yang sama.

Urutan: case folding -> tokenisasi -> stopword removal -> stemming
"""
import re

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

STOPWORD = frozenset(StopWordRemoverFactory().get_stop_words())
_stemmer = None


def tokenisasi(teks):
    """Case folding, lalu mengambil deretan huruf dan angka."""
    return re.findall(r"[a-z0-9]+", teks.lower())


def buang_stopword(token):
    return [t for t in token if t not in STOPWORD]


def stem_kata(kata):
    """Kata dasar menurut Sastrawi. Token yang memuat angka dibiarkan."""
    global _stemmer
    if not kata.isalpha():
        return kata
    if _stemmer is None:  # dibuat sekali saja karena harus memuat kamus
        _stemmer = StemmerFactory().create_stemmer()
    return _stemmer.stem(kata)


def praproses(teks, stemming=True, kamus_stem=None):
    """Mengubah teks menjadi daftar kata yang siap diindeks.

    kamus_stem: hasil stemming yang sudah pernah dihitung {kata: kata dasar},
    supaya kata yang sama tidak diproses berulang kali.
    """
    token = buang_stopword(tokenisasi(teks))
    if not stemming:
        return token
    kamus_stem = {} if kamus_stem is None else kamus_stem
    for t in token:
        if t not in kamus_stem:
            kamus_stem[t] = stem_kata(t)
    return [kamus_stem[t] for t in token]


def langkah_praproses(teks, stemming=True, kamus_stem=None):
    """Nasib tiap token kueri, untuk ditampilkan di tab Cara Kerja."""
    token = tokenisasi(teks)
    hasil = iter(praproses(teks, stemming, kamus_stem))
    return [{"Token": t,
             "Status": "stopword, dibuang" if t in STOPWORD else "dipakai",
             "Kata akhir": "-" if t in STOPWORD else next(hasil)}
            for t in token]
