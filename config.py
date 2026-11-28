"""
Konfigurasi Aplikasi Chatbot Cicilan & Retail Baju "RidwanStore AI"
Sistem Asisten Virtual Berbasis Hybrid NLP
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Path Data
KNOWLEDGE_BASE_PATH = os.path.join(BASE_DIR, "data", "knowledge_base.json")
TEST_CASES_PATH = os.path.join(BASE_DIR, "data", "test_cases.json")

# Parameter Model AI & Penalaran
# Ambang batas kepercayaan minimal (Confidence Threshold)
CONFIDENCE_THRESHOLD = 0.35

# Ambang batas ambiguitas (jika selisih skor Top 1 dan Top 2 <= AMBIGUITY_DELTA)
AMBIGUITY_DELTA = 0.12

# Bobot kombinasi hybrid: Skor Akhir = (ALPHA * Skor_Keyword) + ((1 - ALPHA) * Skor_TFIDF)
ALPHA_KEYWORD = 0.55
BETA_TFIDF = 0.45

# Profil Toko & Kontak
STORE_NAME = "RidwanStore AI Retail & Fashion Installment"
STORE_ADDRESS = "Jl. Sukajadi No. 128, Bandung, Jawa Barat"
STORE_HOURS = "Senin - Minggu: 08.00 - 21.00 WIB"
STORE_WHATSAPP = "0896-6825-1739"
STORE_WHATSAPP_LINK = "https://wa.me/6289668251739?text=Halo%20Admin%20RidwanStore%20AI,%20saya%20butuh%20bantuan%20layanan%20toko"
STORE_EMAIL = "rramadhani738@gmail.com"
