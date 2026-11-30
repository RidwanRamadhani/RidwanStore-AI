"""
Aplikasi Web Chatbot Retail & Cicilan Baju "RidwanStore AI"
Sistem Asisten Virtual Berbasis Hybrid NLP
Server Flask Modular & REST API
"""

import os
from flask import Flask, render_template, request, jsonify
import config
from core.classifier import classifier
from core.evaluator import evaluator

app = Flask(__name__)
app.config["SECRET_KEY"] = "ridwanstore-ai-secret-2026"


@app.route("/")
def index():
    """Halaman utama antarmuka pengguna."""
    return render_template(
        "index.html",
        store_name=config.STORE_NAME,
        store_hours=config.STORE_HOURS,
        store_phone=config.STORE_WHATSAPP,
        confidence_threshold=config.CONFIDENCE_THRESHOLD,
        ambiguity_delta=config.AMBIGUITY_DELTA,
        alpha_keyword=config.ALPHA_KEYWORD,
        beta_tfidf=config.BETA_TFIDF
    )


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Endpoint utama percakapan.
    Menerima pesan pengguna, memproses melalui pipeline NLP,
    dan mengembalikan respons beserta metadata transparansi AI.
    """
    data = request.get_json() or {}
    user_message = data.get("message", "")

    # Jalankan klasifikasi hibrida dan penalaran transparan
    result = classifier.classify(user_message)

    return jsonify({
        "status": "success",
        "data": result
    })


@app.route("/api/intents", methods=["GET"])
def get_intents():
    """
    Mengembalikan daftar seluruh intent yang terdaftar dalam basis pengetahuan.
    """
    intents_summary = []
    for intent in classifier.intents:
        intents_summary.append({
            "id": intent["id"],
            "name": intent["name"],
            "description": intent["description"],
            "sample_keywords": list(intent.get("keywords_weighted", {}).keys())[:6],
            "total_training_phrases": len(intent.get("training_phrases", []))
        })

    return jsonify({
        "status": "success",
        "total_intents": len(intents_summary),
        "intents": intents_summary
    })


@app.route("/api/evaluate", methods=["GET", "POST"])
def run_evaluation():
    """
    Menjalankan suite pengujian 27 skenario uji dan mengembalikan metrik akurasi.
    """
    results = evaluator.run_all_tests()
    return jsonify({
        "status": "success",
        "evaluation": results
    })


@app.route("/api/simulate-installment", methods=["POST"])
def simulate_installment():
    """
    Kalkulator simulasi cicilan baju:
    Menerima harga barang (IDR), tenor (bulan), dan persentase DP.
    """
    data = request.get_json() or {}
    try:
        price = float(data.get("price", 300000))
        tenor = int(data.get("tenor", 3))
        dp_percent = float(data.get("dp_percent", 0.0))

        if price <= 0:
            return jsonify({"status": "error", "message": "Harga pakaian harus lebih dari 0"}), 400
        if tenor not in [3, 6, 12]:
            return jsonify({"status": "error", "message": "Tenor yang tersedia adalah 3, 6, atau 12 bulan"}), 400

        # Skema bunga: 3 bulan promo 0%, 6 & 12 bulan 1.5% per bulan
        monthly_interest_rate = 0.0 if tenor == 3 else 0.015

        dp_amount = price * (dp_percent / 100.0)
        principal_loan = price - dp_amount

        total_interest = principal_loan * monthly_interest_rate * tenor
        total_payable = principal_loan + total_interest
        monthly_installment = total_payable / tenor

        return jsonify({
            "status": "success",
            "simulation": {
                "price": price,
                "price_formatted": f"Rp {price:,.0f}".replace(",", "."),
                "tenor_months": tenor,
                "dp_percent": dp_percent,
                "dp_amount": dp_amount,
                "dp_formatted": f"Rp {dp_amount:,.0f}".replace(",", "."),
                "interest_rate_percent": monthly_interest_rate * 100,
                "total_interest": total_interest,
                "total_interest_formatted": f"Rp {total_interest:,.0f}".replace(",", "."),
                "total_payable": total_payable,
                "total_payable_formatted": f"Rp {total_payable:,.0f}".replace(",", "."),
                "monthly_installment": round(monthly_installment),
                "monthly_formatted": f"Rp {round(monthly_installment):,.0f}".replace(",", ".")
            }
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/health", methods=["GET"])
def health_check():
    """Endpoint status server."""
    return jsonify({
        "status": "healthy",
        "app": config.STORE_NAME,
        "version": "1.0.0"
    })


if __name__ == "__main__":
    print(f"Memulai Server Chatbot RidwanStore AI...")
    print(f"Buka browser di: http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
