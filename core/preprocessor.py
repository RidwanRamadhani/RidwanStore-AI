"""
Modul Preprocessing Teks untuk Chatbot Retail & Cicilan Baju
Menjalankan tahapan NLP transparan:
1. Case Folding
2. Pembersihan Tanda Baca & Normalisasi Karakter Berulang
3. Normalisasi Singkatan, Slang, Morfologi/Imbuhan & Typo Bahasa Indonesia
4. Tokenisasi Kata
5. Stopword Filtering Ringan (menjaga kata kunci esensial)
"""

import re
from typing import Dict, Any, List

# Kamus Normalisasi Kata Gaul, Morfologi/Imbuhan, Singkatan E-commerce, & Typo Populer
SLANG_TYPO_DICT = {
    # Cicilan & Finansial (termasuk imbuhan di-, me-, -an)
    "dp": "uang muka dp",
    "nyicil": "cicilan",
    "cicil": "cicilan",
    "dicicil": "cicilan",
    "mencicil": "cicilan",
    "cicilannya": "cicilan",
    "kredit": "cicilan",
    "angsur": "angsuran",
    "angsuran": "angsuran",
    "diangsur": "angsuran",
    "mengangsur": "angsuran",
    "tenor": "tenor jangka waktu",
    "bunga": "bunga cicilan",
    "spaylater": "spaylater paylater cicilan",
    "paylater": "paylater cicilan",
    "kredivo": "kredivo cicilan",
    "akulaku": "akulaku cicilan",
    "indodana": "indodana cicilan",
    "pelet": "paylater",
    "cc": "kartu kredit",
    
    # Produk & Pakaian
    "bju": "baju",
    "bj": "baju",
    "bajunya": "baju",
    "klambi": "baju",
    "gamis": "gamis baju",
    "kemeja": "kemeja baju",
    "sz": "ukuran size",
    "size": "ukuran size",
    "ukuran": "ukuran size",
    "ukurannya": "ukuran size",
    "chart": "chart panduan",
    "xl": "ukuran xl",
    "xxl": "ukuran xxl",
    
    # Pengiriman & Ekspedisi
    "ongkir": "ongkir ongkos kirim",
    "ongkos": "ongkos kirim",
    "biaya": "biaya ongkos",
    "kirim": "pengiriman",
    "dikirim": "pengiriman",
    "mengirim": "pengiriman",
    "pengiriman": "pengiriman",
    "pos": "pos pengiriman",
    "jkt": "jakarta",
    "bdg": "bandung",
    "jawa": "jawa",
    "free": "gratis",
    "kurir": "kurir ekspedisi",
    "resi": "nomor resi lacak",
    "blm": "belum",
    "belom": "belum",
    "nyampe": "sampai",
    "sampe": "sampai",
    "dtg": "datang",
    "pdhl": "padahal",
    "sdh": "sudah",
    "udh": "sudah",
    
    # Pembayaran & Transaksi
    "cod": "cod bayar di tempat",
    "bayar": "bayar metode pembayaran",
    "dibayar": "bayar metode pembayaran",
    "membayar": "bayar metode pembayaran",
    "pembayaran": "bayar metode pembayaran",
    "trf": "transfer",
    "tf": "transfer",
    "rek": "nomor rekening",
    "rekening": "nomor rekening",
    "qris": "qris pembayaran",
    "gopay": "gopay ewallet",
    "ovo": "ovo ewallet",
    "dana": "dana ewallet",
    "shopeepay": "shopeepay ewallet",
    
    # Retur & Komplain (termasuk imbuhan)
    "retur": "retur penukaran",
    "tuker": "retur tukar",
    "tukar": "retur tukar",
    "ditukar": "retur tukar",
    "menukar": "retur tukar",
    "penukaran": "retur tukar",
    "balikin": "retur kembalikan",
    "kembalikan": "retur kembalikan",
    "dikembalikan": "retur kembalikan",
    "rusak": "rusak cacat",
    "cacat": "rusak cacat",
    "robek": "rusak cacat",
    "kebesaran": "kebesaran ukuran",
    "kekecilan": "kekecilan ukuran",
    "cs": "customer service admin",
    "admin": "admin customer service",
    "mimin": "admin",
    "min": "admin",
    "wa": "whatsapp",
    "komplain": "komplain keluhan cs",
    
    # Bahasa Percakapan Umum
    "brp": "berapa",
    "brapa": "berapa",
    "hrg": "harga",
    "harga": "harga",
    "klo": "kalau",
    "kalo": "kalau",
    "pke": "pakai",
    "pake": "pakai",
    "bs": "bisa",
    "ga": "tidak",
    "gak": "tidak",
    "ngga": "tidak",
    "nggak": "tidak",
    "tdk": "tidak",
    "bgt": "banget",
    "makasi": "terima kasih",
    "makasih": "terima kasih",
    "thx": "terima kasih",
    "thanks": "terima kasih",
    "tq": "terima kasih",
    "liat": "lihat",
    "syarat2": "syarat",
    "syarat": "syarat",
    "gmn": "bagaimana",
    "gimana": "bagaimana",
    "dpt": "dapat"
}

# Stopwords ringan (hanya membuang kata partikel tak esensial tanpa membuang kata tanya penting)
LIGHT_STOPWORDS = {
    "dan", "atau", "yang", "untuk", "pada", "ke", "di", "dari", "ini", "itu",
    "tersebut", "lah", "kah", "pun", "dong", "sih", "ya", "yaa", "deh", "kan",
    "sekalian", "sambil"
}


class TextPreprocessor:
    """Kelas untuk memproses teks masukan pengguna secara bertahap dan transparan."""

    def __init__(self, slang_dict: Dict[str, str] = None, stopwords: set = None):
        self.slang_dict = slang_dict or SLANG_TYPO_DICT
        self.stopwords = stopwords or LIGHT_STOPWORDS

    def clean_text(self, text: str) -> str:
        """
        1. Case Folding: ubah ke huruf kecil
        2. Normalisasi karakter berulang (misal 'haaaalo' -> 'halo', 'donggg' -> 'dong')
        3. Hapus tanda baca dan karakter non-alfanumerik
        """
        if not text:
            return ""
        # 1. Lowercase
        text = text.lower()
        
        # 2. Kompresi karakter berulang lebih dari 2 kali menjadi 1 kali
        text = re.sub(r'(.)\1{2,}', r'\1', text)
        
        # 3. Ganti tanda baca dengan spasi, sisakan huruf, angka, dan spasi
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        
        # 4. Hapus spasi ganda
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def normalize_slang(self, text: str) -> tuple[str, List[Dict[str, str]]]:
        """
        Mencocokkan setiap kata dengan kamus singkatan/slang/typo/morfologi.
        Mengembalikan teks ternormalisasi dan riwayat penggantian.
        """
        words = text.split()
        normalized_words = []
        replacements = []

        for w in words:
            if w in self.slang_dict:
                replacement = self.slang_dict[w]
                normalized_words.append(replacement)
                replacements.append({"original": w, "normalized": replacement})
            else:
                normalized_words.append(w)

        normalized_text = " ".join(normalized_words)
        return normalized_text, replacements

    def tokenize(self, text: str) -> List[str]:
        """Memecah teks menjadi token kata."""
        if not text:
            return []
        return [w for w in text.split() if len(w) > 0]

    def filter_stopwords(self, tokens: List[str]) -> List[str]:
        """Menghapus stopwords ringan."""
        return [t for t in tokens if t not in self.stopwords]

    def process(self, raw_text: str) -> Dict[str, Any]:
        """
        Menjalankan seluruh tahapan pipeline preprocessing teks.
        Mengembalikan struktur data lengkap untuk konsumsi engine AI & panel transparansi UI.
        """
        is_empty = not raw_text or not raw_text.strip()
        if is_empty:
            return {
                "raw_text": raw_text or "",
                "is_empty": True,
                "cleaned_text": "",
                "normalized_text": "",
                "tokens": [],
                "filtered_tokens": [],
                "processed_text": "",
                "replacements_applied": []
            }

        cleaned = self.clean_text(raw_text)
        normalized, replacements = self.normalize_slang(cleaned)
        tokens = self.tokenize(normalized)
        filtered = self.filter_stopwords(tokens)
        processed_text = " ".join(filtered) if filtered else normalized

        return {
            "raw_text": raw_text,
            "is_empty": False,
            "cleaned_text": cleaned,
            "normalized_text": normalized,
            "tokens": tokens,
            "filtered_tokens": filtered,
            "processed_text": processed_text,
            "replacements_applied": replacements
        }


preprocessor = TextPreprocessor()
