"""
Modul Evaluator Pengujian Otomatis Chatbot
Menjalankan 27 skenario uji sistem mencakup:
- Intent normal
- Variasi bahasa gaul / singkatan / typo
- Pertanyaan ambigu (multi-topik)
- Fallback & validasi input kosong / di luar lingkup
"""

import json
from typing import Dict, Any, List
import config
from core.classifier import classifier


class TestEvaluator:
    """Evaluator untuk mengukur akurasi dan kinerja model NLP."""

    def __init__(self, test_cases_path: str = config.TEST_CASES_PATH):
        self.test_cases_path = test_cases_path
        self.test_cases: List[Dict[str, Any]] = []
        self.load_test_cases()

    def load_test_cases(self):
        """Membaca kumpulan skenario uji dari file JSON."""
        with open(self.test_cases_path, "r", encoding="utf-8") as f:
            self.test_cases = json.load(f)

    def run_all_tests(self) -> Dict[str, Any]:
        """
        Menjalankan seluruh kasus uji dan menghitung metrik akurasi.
        """
        results = []
        passed_count = 0
        total_time_ms = 0.0
        category_stats: Dict[str, Dict[str, int]] = {}

        for tc in self.test_cases:
            tc_id = tc.get("id")
            category = tc.get("category", "General")
            user_input = tc.get("input", "")
            expected_intent = tc.get("expected_intent")
            expected_status = tc.get("expected_status", "normal")

            # Inisialisasi statistik kategori
            if category not in category_stats:
                category_stats[category] = {"total": 0, "passed": 0}
            category_stats[category]["total"] += 1

            # Jalankan klasifikasi
            classification = classifier.classify(user_input)
            detected_intent = classification.get("detected_intent")
            detected_status = classification.get("status")
            confidence = classification.get("confidence", 0.0)
            elapsed_ms = classification.get("elapsed_ms", 0.0)
            total_time_ms += elapsed_ms

            # Logika Evaluasi Kesesuaian
            passed = False
            if expected_status == "normal":
                passed = (detected_intent == expected_intent) and (detected_status == "normal")
            elif expected_status == "ambigu":
                passed = (detected_status == "ambigu") or (detected_intent == "ambigu")
            elif expected_status == "fallback":
                passed = (detected_status == "fallback") or (detected_intent == "fallback")

            if passed:
                passed_count += 1
                category_stats[category]["passed"] += 1

            results.append({
                "id": tc_id,
                "category": category,
                "input": user_input,
                "expected_intent": expected_intent,
                "expected_status": expected_status,
                "detected_intent": detected_intent,
                "detected_name": classification.get("intent_name"),
                "detected_status": detected_status,
                "confidence_percent": classification.get("confidence_percent", "0.0%"),
                "passed": passed,
                "reason": classification.get("reason"),
                "elapsed_ms": elapsed_ms
            })

        total_cases = len(self.test_cases)
        accuracy = (passed_count / total_cases * 100) if total_cases > 0 else 0.0
        avg_time = (total_time_ms / total_cases) if total_cases > 0 else 0.0

        return {
            "total_cases": total_cases,
            "passed_cases": passed_count,
            "failed_cases": total_cases - passed_count,
            "accuracy_percent": round(accuracy, 2),
            "avg_elapsed_ms": round(avg_time, 2),
            "category_stats": category_stats,
            "details": results
        }


evaluator = TestEvaluator()
