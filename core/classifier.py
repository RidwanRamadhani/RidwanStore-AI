"""
Mesin Klasifikasi Intent & Penalaran AI Transparan
Menggabungkan:
1. Pencocokan Kata Kunci Berbobot (Weighted Keyword & Phrase Matching)
2. Kemiripan Vektor Teks TF-IDF (Cosine Similarity via Scikit-Learn)
3. Deteksi Pertanyaan Ambigu (Ambiguity Handling)
4. Mekanisme Fallback Cerdas (Out-of-scope & Validasi)
"""

import json
import random
import re
import time
from typing import Dict, Any, List, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import config
from core.preprocessor import preprocessor, TextPreprocessor


class IntentClassifier:
    """Mesin klasifikasi intent hibrida berbasis Keyword Weighting + TF-IDF Cosine Similarity."""

    def __init__(self, kb_path: str = config.KNOWLEDGE_BASE_PATH,
                 confidence_threshold: float = config.CONFIDENCE_THRESHOLD,
                 ambiguity_delta: float = config.AMBIGUITY_DELTA,
                 alpha_keyword: float = config.ALPHA_KEYWORD,
                 beta_tfidf: float = config.BETA_TFIDF):
        self.kb_path = kb_path
        self.confidence_threshold = confidence_threshold
        self.ambiguity_delta = ambiguity_delta
        self.alpha_keyword = alpha_keyword
        self.beta_tfidf = beta_tfidf

        self.knowledge_base: Dict[str, Any] = {}
        self.intents: List[Dict[str, Any]] = []
        self.intent_map: Dict[str, Dict[str, Any]] = {}
        
        # Komponen TF-IDF
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.corpus_phrases: List[str] = []
        self.corpus_intent_ids: List[str] = []
        self.tfidf_matrix = None

        self.load_knowledge_base()
        self.train_tfidf_model()

    def load_knowledge_base(self):
        """Membaca berkas basis pengetahuan JSON."""
        with open(self.kb_path, "r", encoding="utf-8") as f:
            self.knowledge_base = json.load(f)
        self.intents = self.knowledge_base.get("intents", [])
        self.intent_map = {intent["id"]: intent for intent in self.intents}

    def train_tfidf_model(self):
        """
        Mempersiapkan model TF-IDF dari seluruh variasi training phrases.
        Setiap kalimat di-preprocess terlebih dahulu agar seragam.
        """
        self.corpus_phrases = []
        self.corpus_intent_ids = []

        for intent in self.intents:
            intent_id = intent["id"]
            for phrase in intent.get("training_phrases", []):
                # Preprocess training phrase
                proc = preprocessor.process(phrase)
                cleaned = proc["processed_text"] or proc["normalized_text"]
                if cleaned:
                    self.corpus_phrases.append(cleaned)
                    self.corpus_intent_ids.append(intent_id)

        # Inisialisasi TF-IDF Vectorizer dengan unigram & bigram
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            norm="l2"
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(self.corpus_phrases)

    def calculate_keyword_score(self, processed_text: str, intent: Dict[str, Any]) -> float:
        """
        Menghitung kecocokan kata kunci berbobot (Weighted Keyword Score).
        Skor dinormalisasi ke rentang 0.0 - 1.0.
        """
        keywords_weighted = intent.get("keywords_weighted", {})
        if not keywords_weighted or not processed_text:
            return 0.0

        words = processed_text.split()
        text_with_spaces = f" {processed_text} "
        matched_weights = 0.0
        max_possible_weight = 0.0

        # Ambil top 3 bobot tertinggi sebagai patokan normalisasi ideal
        sorted_weights = sorted(keywords_weighted.values(), reverse=True)
        ideal_max = sum(sorted_weights[:3]) if len(sorted_weights) >= 3 else sum(sorted_weights)
        if ideal_max <= 0:
            ideal_max = 1.0

        for kw, weight in keywords_weighted.items():
            kw_clean = preprocessor.clean_text(kw)
            # Pencocokan frasa bertingkat (apakah frasa atau kata terkandung)
            if f" {kw_clean} " in text_with_spaces or kw_clean in words:
                matched_weights += weight

        # Skor dinormalisasi dan dibatasi maksimal 1.0
        score = min(1.0, matched_weights / ideal_max)
        return float(score)

    def calculate_tfidf_scores(self, processed_text: str) -> Dict[str, float]:
        """
        Menghitung cosine similarity masukan pengguna terhadap korpus kalimat latih.
        Untuk setiap intent, ambil kemiripan maksimum (max similarity) dari frasa latihnya.
        """
        if not processed_text.strip() or self.vectorizer is None:
            return {intent["id"]: 0.0 for intent in self.intents}

        try:
            user_vec = self.vectorizer.transform([processed_text])
            similarities = cosine_similarity(user_vec, self.tfidf_matrix).flatten()
        except Exception:
            return {intent["id"]: 0.0 for intent in self.intents}

        # Kumpulkan similarity tertinggi untuk tiap intent
        intent_tfidf_scores: Dict[str, float] = {intent["id"]: 0.0 for intent in self.intents}
        for idx, sim in enumerate(similarities):
            i_id = self.corpus_intent_ids[idx]
            if sim > intent_tfidf_scores[i_id]:
                intent_tfidf_scores[i_id] = float(sim)

        return intent_tfidf_scores

    def classify(self, user_text: str) -> Dict[str, Any]:
        """
        Alur Utama Penalaran Klasifikasi:
        1. Preprocessing teks secara transparan.
        2. Periksa apakah pesan kosong -> Fallback.
        3. Hitung Skor Kata Kunci Berbobot & Skor TF-IDF.
        4. Gabungkan skor hibrida: Alpha * Keyword + Beta * TF-IDF.
        5. Urutkan peringkat intent.
        6. Periksa kondisi Ambigu (selisih Top 1 dan Top 2 <= Delta).
        7. Periksa kondisi Fallback (skor Top 1 < Threshold).
        8. Bentuk respons terstruktur dengan info transparansi penalaran.
        """
        start_time = time.time()

        # 1. Preprocessing
        prep = preprocessor.process(user_text)
        
        # 2. Penanganan Pesan Kosong
        if prep["is_empty"] or not prep["cleaned_text"].strip():
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            fallback_response = (
                "Pesan yang Kakak kirimkan tampaknya masih kosong atau hanya berupa spasi. "
                "Silakan ketikkan pertanyaan seputar katalog baju, cicilan, ongkir, atau bantuan toko ya Kak!"
            )
            return {
                "user_text": user_text,
                "preprocessing": prep,
                "status": "fallback",
                "reason": "Pesan kosong / hanya whitespace",
                "detected_intent": "fallback",
                "intent_name": "Pesan Kosong",
                "confidence": 0.0,
                "confidence_percent": "0.0%",
                "response": fallback_response,
                "suggested_chips": [
                    "Katalog Baju",
                    "Skema Cicilan 0%",
                    "Promo Hari Ini",
                    "Cek Ongkir"
                ],
                "top2_candidates": [],
                "ranking": [],
                "elapsed_ms": elapsed_ms
            }

        # Teks yang dipakai untuk klasifikasi (prioritaskan filtered_tokens yang telah dinormalisasi)
        proc_text = prep["processed_text"] or prep["normalized_text"]

        # 3. Perhitungan Skor TF-IDF untuk semua intent
        tfidf_scores = self.calculate_tfidf_scores(proc_text)

        # 4. Perhitungan Skor Keyword & Gabungan Hibrida
        ranking = []
        for intent in self.intents:
            intent_id = intent["id"]
            kw_score = self.calculate_keyword_score(proc_text, intent)
            tf_score = tfidf_scores.get(intent_id, 0.0)
            
            # Kombinasi Hibrida Berbobot
            final_score = (self.alpha_keyword * kw_score) + (self.beta_tfidf * tf_score)
            
            # Bonus kecil jika kedua metode sama-sama mendeteksi kecocokan positif
            if kw_score > 0.3 and tf_score > 0.3:
                final_score = min(1.0, final_score + 0.05)

            ranking.append({
                "intent_id": intent_id,
                "name": intent["name"],
                "description": intent["description"],
                "keyword_score": round(kw_score, 4),
                "tfidf_score": round(tf_score, 4),
                "final_score": round(final_score, 4),
                "confidence_percent": f"{round(final_score * 100, 1)}%"
            })

        # Urutkan berdasarkan final_score tertinggi
        ranking.sort(key=lambda x: x["final_score"], reverse=True)
        top1 = ranking[0]
        top2 = ranking[1] if len(ranking) > 1 else None

        elapsed_ms = round((time.time() - start_time) * 1000, 2)

        # 5. Cek Kondisi Ambigu
        # Ambigu terjadi jika:
        # A. Selisih skor Top 1 dan Top 2 sangat tipis (<= ambiguity_delta) dengan skor Top 2 cukup kuat,
        #    kecuali jika salah satunya sekadar sapaan pembuka (politeness marker) dan yang lain intent substantif.
        # B. Teks masukan memuat kata kunci primer dari dua domain topik substantif yang berbeda
        #    (misal: cicilan + ongkir, cicilan + COD, cicilan + retur/tukar, cicilan + harga).
        diff_score = abs(top1["final_score"] - top2["final_score"]) if top2 else 1.0
        
        # Deteksi sapaan gabungan: jika salam_sapaan bersaing dengan intent substantif,
        # utamakan intent substantif daripada menganggapnya ambigu.
        is_greeting_overlap = (
            top2 is not None and 
            ((top1["intent_id"] == "salam_sapaan" and top2["intent_id"] != "salam_sapaan") or
             (top2["intent_id"] == "salam_sapaan" and top1["intent_id"] != "salam_sapaan"))
        )

        # Daftar kata kunci primer spesifik per domain
        PRIMARY_TOPIC_KEYWORDS = {
            "skema_cicilan": ["cicilan", "tenor", "angsuran", "kredivo", "spaylater", "akulaku", "uang muka dp"],
            "pengiriman_ongkir": ["ongkir", "ongkos kirim", "ekspedisi", "jne", "jnt", "sicepat", "gratis ongkir"],
            "metode_pembayaran": ["cod", "bayar di tempat", "transfer", "qris", "rekening", "bca", "mandiri"],
            "retur_tukar": ["retur", "tukar", "kekecilan", "kebesaran", "cacat", "rusak", "kembalikan"],
            "harga_promo": ["diskon", "promo", "voucher", "sale", "potongan", "harga"],
            "status_pesanan": ["nomor resi", "lacak", "tracking", "belum sampai", "paket"],
            "jam_operasional": ["operasional", "buka jam", "toko fisik", "butik", "alamat"],
            "komplain_cs": ["komplain", "customer service", "cs manusia", "admin manusia", "keluhan"]
        }

        # Cek apakah ada 2 domain primer yang sama-sama aktif
        active_domains = []
        raw_or_proc = f" {proc_text} "
        for d_id, d_keywords in PRIMARY_TOPIC_KEYWORDS.items():
            for kw in d_keywords:
                if f" {kw} " in raw_or_proc or kw in proc_text:
                    active_domains.append(d_id)
                    break

        dual_substantive_conflict = (len(set(active_domains)) >= 2)

        is_ambiguous = False
        if top2 is not None and top1["final_score"] >= self.confidence_threshold:
            if not is_greeting_overlap and diff_score <= self.ambiguity_delta and top2["final_score"] >= (self.confidence_threshold - 0.10):
                is_ambiguous = True
            elif dual_substantive_conflict and top2["final_score"] >= 0.25:
                is_ambiguous = True
                # Pastikan ranking teratas merefleksikan 2 domain yang berkonflik
                domain_intents = list(set(active_domains))
                if len(domain_intents) >= 2:
                    dom1, dom2 = domain_intents[0], domain_intents[1]
                    # Urutkan agar top1 dan top2 sesuai
                    match_top = [r for r in ranking if r["intent_id"] in (dom1, dom2)]
                    other_top = [r for r in ranking if r["intent_id"] not in (dom1, dom2)]
                    ranking = match_top + other_top
                    top1 = ranking[0]
                    top2 = ranking[1]

        if is_ambiguous:
            intent1_obj = self.intent_map[top1["intent_id"]]
            intent2_obj = self.intent_map[top2["intent_id"]]
            
            ambiguous_response = (
                f"Pertanyaan Kakak tampaknya memiliki kemiripan dengan dua topik layanan kami:\n\n"
                f"1. 📌 **{top1['name']}** (Kecocokan: {top1['confidence_percent']})\n"
                f"2. 📌 **{top2['name']}** (Kecocokan: {top2['confidence_percent']})\n\n"
                f"Agar saya dapat memberikan jawaban yang paling tepat, silakan pilih topik yang Kakak maksudkan di bawah ini ya!"
            )
            
            return {
                "user_text": user_text,
                "preprocessing": prep,
                "status": "ambigu",
                "reason": (
                    f"Skor dua topik teratas sangat berdekatan (Selisih: {round(abs(top1['final_score'] - top2['final_score']), 4)} <= {self.ambiguity_delta}). "
                    f"Memerlukan konfirmasi pengguna."
                ),
                "detected_intent": "ambigu",
                "intent_name": "Pertanyaan Ambigu (Multi-Topik)",
                "confidence": top1["final_score"],
                "confidence_percent": top1["confidence_percent"],
                "response": ambiguous_response,
                "suggested_chips": [
                    top1["name"],
                    top2["name"],
                    "Tanya Bantuan Lain"
                ],
                "top2_candidates": [top1, top2],
                "ranking": ranking[:5],
                "elapsed_ms": elapsed_ms
            }

        # 6. Cek Kondisi Fallback (Skor di bawah Confidence Threshold)
        if top1["final_score"] < self.confidence_threshold:
            fallback_response = (
                f"Mohon maaf Kak, saya belum dapat memahami pertanyaan tersebut secara pasti "
                f"(Tingkat keyakinan: {top1['confidence_percent']}, di bawah batas minimal {int(self.confidence_threshold * 100)}%).\n\n"
                f"Bot ini dirancang khusus untuk melayani informasi **katalog baju, skema cicilan 0%, promo, pengiriman/ongkir, dan layanan toko** RidwanStore AI.\n\n"
                f"Silakan coba tanyakan kembali dengan kata kunci lain atau pilih topik populer di bawah ini:"
            )
            
            return {
                "user_text": user_text,
                "preprocessing": prep,
                "status": "fallback",
                "reason": (
                    f"Skor kecocokan tertinggi ({top1['final_score']}) berada di bawah ambang batas kepercayaan ({self.confidence_threshold}). "
                    f"Kemungkinan pertanyaan di luar lingkup domain (Out-of-Scope) atau minim kata kunci relevan."
                ),
                "detected_intent": "fallback",
                "intent_name": "Tidak Dikenali (Fallback)",
                "confidence": top1["final_score"],
                "confidence_percent": top1["confidence_percent"],
                "response": fallback_response,
                "suggested_chips": [
                    "Katalog Baju Terbaru",
                    "Syarat & Cara Cicilan",
                    "Cek Tarif Ongkir",
                    "Hubungi CS Manusia"
                ],
                "top2_candidates": [top1] if top1 else [],
                "ranking": ranking[:5],
                "elapsed_ms": elapsed_ms
            }

        # 7. Kondisi Normal: Intent Dikenali dengan Baik
        matched_intent = self.intent_map[top1["intent_id"]]
        # Pilih respons secara variatif
        responses = matched_intent.get("responses", ["Halo, ada yang bisa kami bantu?"])
        selected_response = random.choice(responses)
        suggested_chips = matched_intent.get("suggested_chips", [])

        # Penanganan Khusus Spesifikasi Katalog (Baju Pria / Baju Wanita / Size Chart)
        if top1["intent_id"] == "katalog_produk":
            lower_input = user_text.lower()
            # Cek Permintaan Katalog Pria
            if re.search(r'\b(pria|cowok|laki|men|man)\b', lower_input):
                selected_response = (
                    "👔 **Katalog Koleksi Pakaian Pria di RidwanStore AI**:\n\n"
                    "1. **Kemeja Formal Oxford Slim Fit**\n"
                    "   • Pilihan Warna: Putih, Sky Blue, Navy, Hitam\n"
                    "   • Bahan: Katun Oxford 100% Anti Kusut | Size: M, L, XL, XXL\n"
                    "   • Harga: **IDR 189.000** (Cicilan: Rp 63.000/bln x 3 bln)\n\n"
                    "2. **Kemeja Casual Flanel Vintage Premium**\n"
                    "   • Motif: Tartan Plaid Retro | Size: S, M, L, XL, XXL\n"
                    "   • Bahan: Wool Peach Soft Cotton Adem\n"
                    "   • Harga: **IDR 199.000** (Cicilan: Rp 66.300/bln x 3 bln)\n\n"
                    "3. **Polo Shirt Katun Pique Premium**\n"
                    "   • Pilihan: 8 Warna Basic & Pastel | Size: S - XXL\n"
                    "   • Bahan: Pique Combed Halus & Menyerap Keringat\n"
                    "   • Harga: **IDR 149.000**\n\n"
                    "4. **Jaket Denim Trucker Jacket 14oz**\n"
                    "   • Pilihan Warna: Bio Wash & Dark Indigo | Size: M, L, XL\n"
                    "   • Bahan: Heavy Denim 14oz Jahitan Rantai Kuat\n"
                    "   • Harga: **IDR 349.000** (Cicilan: Rp 116.300/bln x 3 bln)\n\n"
                    "5. **Celana Chino Slim Fit Stretch**\n"
                    "   • Pilihan Warna: Khaki, Grey, Black, Army | Size: 28 - 38\n"
                    "   • Bahan: Cotton Twill Stretch Nyaman & Elastis\n"
                    "   • Harga: **IDR 229.000** (Cicilan: Rp 76.300/bln x 3 bln)\n\n"
                    "✨ *Semua pakaian pria original & bergaransi tukar size jika kekecilan/kebesaran. Bisa dicicil 0% bunga tanpa kartu kredit!*"
                )
                suggested_chips = ["Baju Wanita", "Panduan Size Chart", "Hitung Simulasi Cicilan", "Cek Ongkir"]
            # Cek Permintaan Katalog Wanita
            elif re.search(r'\b(wanita|cewek|perempuan|women|gamis|dress|blouse|kulot|tunik)\b', lower_input):
                selected_response = (
                    "👗 **Katalog Koleksi Pakaian Wanita di RidwanStore AI**:\n\n"
                    "1. **Gamis Modern Silk Premium Syari**\n"
                    "   • Pilihan Warna: Mocca, Sage Green, Rose Gold, Dusty Pink\n"
                    "   • Bahan: Silk Blend Jatuh, Mewah & Tidak Menerawang | Size: All Size fit to XL & XXL Jumbo\n"
                    "   • Harga: **IDR 289.000** (Cicilan: Rp 96.300/bln x 3 bln)\n\n"
                    "2. **Casual Floral Dress Korean Style**\n"
                    "   • Motif: Floral Minimalis Vintage | Size: S, M, L, XL\n"
                    "   • Bahan: Rayon Twill Premium Dingin & Flowy\n"
                    "   • Harga: **IDR 219.000** (Cicilan: Rp 73.000/bln x 3 bln)\n\n"
                    "3. **Blouse Elegan Linen Kerja & Semi-Formal**\n"
                    "   • Pilihan Warna: Broken White, Lilac, Olive, Terracotta | Size: S - XXL\n"
                    "   • Bahan: Pure French Linen Ringan & Rapi\n"
                    "   • Harga: **IDR 169.000** (Cicilan: Rp 56.300/bln x 3 bln)\n\n"
                    "4. **Outer Knitwear Cardigan Vintage Korean**\n"
                    "   • Pilihan Warna: Cream, Espresso, Matcha | Size: Oversize fit to XL\n"
                    "   • Bahan: Soft Acrylic Knit Lembut\n"
                    "   • Harga: **IDR 179.000**\n\n"
                    "5. **Kulot Linen Highwaist Pleated**\n"
                    "   • Pilihan Warna: Oat, Camel, Charcoal | Size: M, L, XL\n"
                    "   • Bahan: Linen Rami Tebal dengan Karet Pinggang Elastis\n"
                    "   • Harga: **IDR 159.000**\n\n"
                    "✨ *Semua pakaian wanita original, jahitan butik rapi & bergaransi tukar size jika kekecilan/kebesaran. Bisa dicicil 0% bunga!*"
                )
                suggested_chips = ["Baju Pria", "Panduan Size Chart", "Hitung Simulasi Cicilan", "Promo & Diskon Hari Ini"]
            # Cek Permintaan Size Chart
            elif re.search(r'\b(size\s*chart|panduan\s*ukuran|chart)\b', lower_input):
                selected_response = (
                    "📏 **Panduan Size Chart Resmi RidwanStore AI**:\n\n"
                    "👕 **Size Chart Pakaian Pria (Kemeja, Kaos, Polo)**:\n"
                    "• **S**: Lingkar Dada 96 cm | Panjang Baju 68 cm\n"
                    "• **M**: Lingkar Dada 102 cm | Panjang Baju 70 cm\n"
                    "• **L**: Lingkar Dada 108 cm | Panjang Baju 72 cm\n"
                    "• **XL**: Lingkar Dada 114 cm | Panjang Baju 74 cm\n"
                    "• **XXL**: Lingkar Dada 122 cm | Panjang Baju 76 cm\n\n"
                    "👗 **Size Chart Pakaian Wanita (Gamis, Dress, Blouse)**:\n"
                    "• **S**: Lingkar Dada 90 cm | Panjang Baju 132 cm (Gamis) / 65 cm (Blouse)\n"
                    "• **M**: Lingkar Dada 96 cm | Panjang Baju 135 cm (Gamis) / 67 cm (Blouse)\n"
                    "• **L**: Lingkar Dada 102 cm | Panjang Baju 138 cm (Gamis) / 70 cm (Blouse)\n"
                    "• **XL**: Lingkar Dada 110 cm | Panjang Baju 140 cm (Gamis) / 72 cm (Blouse)\n"
                    "• **XXL**: Lingkar Dada 120 cm | Panjang Baju 142 cm (Gamis) / 74 cm (Blouse)\n\n"
                    "💡 *Tenang Kak, jika ukuran yang diterima kurang pas saat dicoba, Kakak berhak menukar size maksimal 3 hari setelah paket tiba!*"
                )
                suggested_chips = ["Baju Pria", "Baju Wanita", "Syarat Retur & Tukar", "Skema Cicilan 0%"]

        return {
            "user_text": user_text,
            "preprocessing": prep,
            "status": "normal",
            "reason": (
                f"Intent berhasil dikenali dengan tingkat kepercayaan tinggi ({top1['confidence_percent']} >= {int(self.confidence_threshold * 100)}%)."
            ),
            "detected_intent": top1["intent_id"],
            "intent_name": top1["name"],
            "confidence": top1["final_score"],
            "confidence_percent": top1["confidence_percent"],
            "response": selected_response,
            "suggested_chips": suggested_chips,
            "top2_candidates": [top1, top2] if top2 else [top1],
            "ranking": ranking[:5],
            "elapsed_ms": elapsed_ms
        }


# Instance default singleton
classifier = IntentClassifier()
