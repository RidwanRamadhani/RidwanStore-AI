# RidwanStore AI - Chatbot Katalog, Cicilan 0% & Layanan Toko Retail
> **Sistem Asisten Virtual Cerdas Berbasis Hybrid NLP (TF-IDF & Weighted Keywords)**  
> Tema: *Chatbot / Virtual Assistant* Toko Retail & Skema Cicilan Busana

---

## 📌 Ringkasan Proyek & Konteks Studi Kasus

**RidwanStore AI** adalah aplikasi web chatbot / asisten virtual interaktif untuk toko retail fashion modern yang melayani pelanggan dalam:
1. Menanyakan **katalog pakaian & size chart** (kemeja, dress, gamis, jaket, celana pria/wanita).
2. Mengecek **harga promo, diskon payday, dan voucher belanja**.
3. Menjelaskan **fasilitas skema cicilan 0% bunga** dengan tenor 3, 6, dan 12 bulan tanpa kartu kredit (via SPayLater, Kredivo, Akulaku).
4. Melakukan **simulasi angsuran cicilan baju** secara interaktif.
5. Menjelaskan **metode pembayaran** (Transfer BCA/Mandiri/BRI, QRIS instan, COD bayar di tempat).
6. Informasi **pengiriman, kurir ekspedisi (JNE, J&T, SiCepat), dan gratis ongkir**.
7. Prosedur **garansi retur & tukar ukuran (size)** jika baju kekecilan/kebesaran.
8. Pelacakan **status pesanan & nomor resi** paket.
9. **Jam operasional** dan lokasi butik offline fisik di Bandung.
10. Sambungan ke **Customer Service / Admin Manusia** via WhatsApp (**0896-6825-1739** / **rramadhani738@gmail.com**).

Aplikasi dibangun menggunakan **Python Flask** dengan mesin **Hybrid NLP Engine (Weighted Keyword & Phrase Matching + TF-IDF Cosine Similarity)** yang deterministik, terstruktur, transparan, dan dapat dijelaskan tahap demi tahap tanpa sekadar membungkus API LLM eksternal.

---

## 🧠 Arsitektur Sistem & Alur Logika AI

```
Masukan Pengguna (Teks Bebas / Slang / Typo)
             │
             ▼
┌────────────────────────────────────────────────────────┐
│ 1. TAHAP PREPROCESSING TEKS (core/preprocessor.py)    │
│  • Case Folding (huruf kecil)                         │
│  • Kompresi Karakter Berulang (misal "haaaalo"->"halo")│
│  • Pembersihan Tanda Baca & Simbol Non-Alfanumerik    │
│  • Kamus Normalisasi Slang, Typo & Singkatan E-commerce│
│    ("dp"->"uang muka", "bju"->"baju", "blm"->"belum") │
│  • Tokenisasi Kata & Stopword Filtering Ringan        │
└────────────────────────────────────────────────────────┘
             │
             ▼
┌────────────────────────────────────────────────────────┐
│ 2. MESIN PENILAIAN HIBRIDA (core/classifier.py)       │
│                                                        │
│  A. Weighted Keyword Matcher (Bobot 55%):             │
│     Pencocokan kata/frasa berbobot dari basis data     │
│  B. TF-IDF Cosine Similarity (Bobot 45%):              │
│     Vektorisasi n-gram (1,2) terhadap korpus latih    │
│                                                        │
│  Rumus Skor Akhir:                                     │
│  Skor = (0.55 × Skor_Keyword) + (0.45 × Skor_TFIDF)   │
└────────────────────────────────────────────────────────┘
             │
             ▼
┌────────────────────────────────────────────────────────┐
│ 3. LOGIKA KEPUTUSAN & PENALARAN TRANSAPARAN            │
│                                                        │
│  [Validasi Kosong?]                                   │
│  ├── Ya  ──► Status: FALLBACK (Pesan kosong)           │
│                                                        │
│  [Skor Top 1 < 0.35 (Threshold)?]                     │
│  ├── Ya  ──► Status: FALLBACK (Out-of-Scope)           │
│              Tampilkan alasan & daftar saran topik    │
│                                                        │
│  [Dual Topic / Selisih Top 1 & Top 2 <= 0.12?]         │
│  ├── Ya  ──► Status: AMBIGU                            │
│              Tampilkan opsi klarifikasi pilihan topik │
│                                                        │
│  [Lainnya (Skor Dominan)]                             │
│  └── Normal► Status: NORMAL                            │
│              Template jawaban + Chip rekomendasi       │
└────────────────────────────────────────────────────────┘
             │
             ▼
Respons Terformat + Data Metadata Transparansi (Panel Kanan)
```

---

## 🗂️ Struktur Folder Proyek

```
ChatBot Cicilan Baju/
├── app.py                     # Entry point server Flask & REST API
├── config.py                  # Konfigurasi parameter AI (Threshold, Delta, Bobot)
├── requirements.txt           # Daftar dependensi Python
├── run_test.py                # Skrip CLI untuk pengujian 27 skenario uji
├── prd.txt                    # Dokumen spesifikasi kebutuhan proyek
├── README.md                  # Dokumentasi lengkap sistem
│
├── core/                      # Modul Inti Kecerdasan Buatan (NLP & Evaluator)
│   ├── __init__.py
│   ├── preprocessor.py        # Pipeline pembersihan teks, typo & slang normalizer
│   ├── classifier.py          # Mesin klasifikasi intent hibrida & deteksi ambigu
│   └── evaluator.py           # Evaluator pengujian otomatis 27 skenario
│
├── data/                      # Basis Pengetahuan & Dataset Uji Terstruktur
│   ├── knowledge_base.json    # Basis pengetahuan 12 intent, keywords berbobot & responses
│   └── test_cases.json        # 27 skenario uji (Normal, Slang/Typo, Ambigu, Fallback)
│
├── templates/
│   └── index.html             # Antarmuka web responsive dengan Tailwind CSS & Lucide
│
└── static/
    ├── css/
    │   └── style.css          # Styling custom, scrollbar, & animasi responsif
    └── js/
        └── app.js             # Logic interaktif: chat, panel transparansi, simulator & uji
```

---

## 🏷️ Basis Pengetahuan: 12 Intent yang Diimplementasikan

| No | ID Intent | Nama Intent | Deskripsi & Topik Layanan |
|:--:|:---|:---|:---|
| 1 | `salam_sapaan` | Salam & Sapaan | Sapaan awal, perkenalan bot, ramah tamah |
| 2 | `katalog_produk` | Katalog Produk & Size | Koleksi kemeja, dress, gamis, jaket, panduan size chart S-XXL |
| 3 | `harga_promo` | Harga, Diskon & Promo | Promo payday 35%, voucher diskon, bundle hemat beli 2 |
| 4 | `skema_cicilan` | Skema & Simulasi Cicilan | Tenor 3/6/12 bulan, bunga 0%, DP 0%, tanpa kartu kredit |
| 5 | `metode_pembayaran` | Metode Pembayaran | Transfer BCA/Mandiri/BRI, QRIS instan, COD bayar di tempat |
| 6 | `pengiriman_ongkir` | Pengiriman & Ongkir | Tarif ekspedisi JNE/J&T/SiCepat, estimasi hari, gratis ongkir |
| 7 | `retur_tukar` | Retur & Tukar Ukuran | Garansi tukar size baju kekecilan/kebesaran max 3 hari |
| 8 | `status_pesanan` | Status Pesanan & Resi | Cek nomor resi pengiriman, pelacakan paket belum tiba |
| 9 | `jam_operasional` | Jam Buka & Lokasi Toko | Jadwal buka 08.00-21.00 WIB, alamat butik fisik di Bandung |
| 10 | `komplain_cs` | Komplain & CS Manusia | Sambungan langsung ke WhatsApp customer care manusia (0896-6825-1739 / rramadhani738@gmail.com) |
| 11 | `bantuan_panduan` | Bantuan & Panduan Bot | Panduan fitur chatbot dan daftar hal yang dapat ditanyakan |
| 12 | `terima_kasih_pamit` | Terima Kasih & Pamit | Ucapan terima kasih dan salam penutup |

---

## 🧪 Hasil Evaluasi 27 Skenario Uji Sistem

Sistem telah diuji secara komprehensif menggunakan `python run_test.py` dan fitur antarmuka web, mencakup seluruh variasi input:

| Kategori Pengujian | Jumlah Kasus | Lolos (Pass) | Akurasi |
|:---|:---:|:---:|:---:|
| **Intent Normal (12 Topik Lengkap)** | 12 | 12 | **100%** |
| **Variasi Bahasa Gaul, Singkatan, & Typo** | 7 | 7 | **100%** |
| **Pertanyaan Ambigu (Multi-Topik Berdekatan)** | 4 | 4 | **100%** |
| **Fallback (Out-of-Scope, Kosong, & Simbol)** | 4 | 4 | **100%** |
| **TOTAL KESELURUHAN** | **27** | **27** | **100.0%** |

*Rata-rata waktu komputasi respon: **~1.6 milidetik**.*

---

## 💻 Panduan Instalasi & Menjalankan Aplikasi

### 1. Prasyarat Sistem
- Python versi 3.10, 3.11, atau 3.12 telah terpasang.
- Terminal / Command Prompt / PowerShell.

### 2. Instalasi Dependensi
Buka terminal pada direktori proyek, lalu jalankan:
```bash
pip install -r requirements.txt
```
*Atau instal manual:*
```bash
pip install flask scikit-learn numpy
```

### 3. Menjalankan Server Web Chatbot
Jalankan server aplikasi:
```bash
python app.py
```
Output terminal akan menampilkan:
```
Memulai Server Chatbot RidwanStore AI...
Buka browser di: http://127.0.0.1:5000
```
Buka browser Anda dan akses: **`http://127.0.0.1:5000`**

### 4. Menjalankan Pengujian Otomatis via Terminal (CLI)
Untuk keperluan demonstrasi atau evaluasi cepat:
```bash
python run_test.py
```

---

## 🌟 Fitur Unggulan Sistem

1. **Panel Inspeksi Transparansi AI (Side Drawer)**:
   - Menampilkan input mentah vs input bersih secara visual.
   - Menampilkan daftar kata singkatan/slang/typo yang dinormalisasi secara otomatis (misal `dp` $\rightarrow$ `uang muka dp`, `bju` $\rightarrow$ `baju`).
   - Diagram batang skor ranking 5 intent teratas dengan detail bobot Keyword vs TF-IDF.
   - Penjelasan alasan keputusan mengapa bot memilih respons tersebut atau memicu status ambigu/fallback.
2. **Kalkulator Simulasi Cicilan Baju**:
   - Memungkinkan pengguna mensimulasikan cicilan baju dengan berbagai pilihan harga, DP (0%, 10%, 20%), dan tenor (3 bulan bunga 0%, 6 & 12 bulan).
3. **Modal Evaluator 27 Skenario**:
   - Pengguna dapat mengklik 1 tombol di aplikasi web untuk menjalankan seluruh 27 skenario uji secara instan dan melihat tabel hasil evaluasi real-time.
4. **Contoh Cepat (Quick Prompt Chips)**:
   - Memudahkan pengujian berbagai skenario tanpa perlu mengetik manual (Cicilan, Slang, Katalog, Ongkir, Ambigu, Fallback).

---
*RidwanStore AI - Smart Retail & Installment Chatbot System.*
