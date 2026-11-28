"""
Skrip CLI untuk Menjalankan Pengujian 27 Skenario Uji Sistem
Dapat dijalankan langsung dengan perintah:
python run_test.py
"""

import sys
from core.evaluator import evaluator

def main():
    print("=" * 80)
    print("  PENGUJIAN SISTEM CHATBOT RETIL & CICILAN BAJU - RIDWANSTORE AI")
    print("  Sistem Asisten Virtual Retail & Cicilan Baju")
    print("=" * 80)
    print("Menjalankan seluruh skenario pengujian otomatis...\n")

    results = evaluator.run_all_tests()

    print(f"{'ID':<6} | {'Kategori':<25} | {'Input Pengguna':<35} | {'Status':<8} | {'Hasil'}")
    print("-" * 90)

    for r in results["details"]:
        status_symbol = "✅ PASS" if r["passed"] else "❌ FAIL"
        input_preview = (r["input"][:32] + "...") if len(r["input"]) > 32 else (r["input"] or "[KOSONG]")
        print(f"{r['id']:<6} | {r['category']:<25} | {input_preview:<35} | {r['detected_status']:<8} | {status_symbol}")
        if not r["passed"]:
            print(f"   --> Harapan: {r['expected_intent']} ({r['expected_status']}) | Terdeteksi: {r['detected_intent']} ({r['detected_status']})")
            print(f"   --> Alasan: {r['reason']}")

    print("\n" + "=" * 80)
    print(f"RINGKASAN METRIK EVALUASI:")
    print(f"• Total Skenario Diuji : {results['total_cases']}")
    print(f"• Skenario Berhasil    : {results['passed_cases']} ({results['accuracy_percent']}%)")
    print(f"• Skenario Gagal       : {results['failed_cases']}")
    print(f"• Waktu Respon Rata-rata : {results['avg_elapsed_ms']} ms")
    print("-" * 80)
    print("Rincian per Kategori:")
    for cat, stat in results["category_stats"].items():
        pct = round((stat["passed"] / stat["total"]) * 100, 1) if stat["total"] > 0 else 0
        print(f"  - {cat:<28}: {stat['passed']}/{stat['total']} ({pct}%)")
    print("=" * 80)

    if results["accuracy_percent"] >= 90.0:
        print("\n🎉 Evaluasi Berhasil: Sistem memenuhi standar akurasi tinggi!")
        return 0
    else:
        print("\n⚠️ Perlu penyesuaian bobot atau keyword untuk meningkatkan akurasi.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
