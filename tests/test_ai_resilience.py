import unittest
from unittest.mock import patch
from services.ai_service import AIService


class AIResilienceTests(unittest.TestCase):
    def test_http_503_service_unavailable_handled_gracefully(self):
        """Uji penanganan error HTTP 503 (Service Unavailable) pada Gemini API."""
        ai = AIService()
        ai.api_key = "fake_test_key_for_testing"

        # Simulasikan panggilan API melempar HTTP 503 / Exception
        with patch.object(ai, "_call_gemini_api", side_effect=Exception("503 The model is overloaded. Please try again later.")):
            summary = {
                "total_transaksi": 4,
                "total_pendapatan": 140000.0,
                "rata_rata_transaksi": 35000.0,
                "total_berat": 18.0,
                "layanan_populer": {"Cuci Kering": 3},
                "status_pesanan": {"Antre": 1, "Sedang Dicuci": 1, "Siap Diambil": 2},
                "status_pembayaran": {"Lunas": 3, "Dibayar Sebagian": 1},
                "total_dibayar": 100000.0,
                "total_sisa": 40000.0,
                "pesanan_belum_selesai": 2
            }
            # Harapannya: sistem tidak crash, ok=True, is_fallback=True, sections ada 6
            res = ai.analyze(summary)
            self.assertTrue(res["ok"])
            self.assertTrue(res["is_fallback"])
            self.assertIn("503", res.get("error", ""))
            self.assertIn("sections", res)
            self.assertEqual(len(res["sections"]), 6)
            self.assertIn("Ringkasan Kondisi Usaha", res["sections"])
            self.assertIn("Rekomendasi Operasional & Strategi Bisnis", res["sections"])

    def test_mode_without_api_key(self):
        """Uji eksekusi AI saat API key tidak disetel."""
        ai = AIService()
        ai.api_key = ""  # Pastikan kosong

        summary = {
            "total_transaksi": 2,
            "total_pendapatan": 80000.0,
            "rata_rata_transaksi": 40000.0,
            "total_berat": 10.0,
            "layanan_populer": {"Cuci dan Setrika": 2},
            "status_pesanan": {"Siap Diambil": 2},
            "status_pembayaran": {"Lunas": 2},
            "total_dibayar": 80000.0,
            "total_sisa": 0.0,
            "pesanan_belum_selesai": 0
        }
        res = ai.analyze(summary)
        self.assertTrue(res["ok"])
        self.assertTrue(res["is_fallback"])
        self.assertIn("Rule-Based", res["provider"])
        self.assertEqual(len(res["sections"]), 6)

    def test_example_api_key_placeholder_is_not_treated_as_a_secret(self):
        ai = AIService(api_key="ISI_API_KEY_GEMINI")
        self.assertFalse(ai.has_api_key())

    def test_gemini_model_uses_aggregate_data_only(self):
        ai = AIService(api_key="mock-key")
        response_text = "\n".join(
            [
                f"### {index}. {title}"
                for index, title in enumerate(
                    (
                        "Ringkasan Kondisi Usaha",
                        "Analisis Pendapatan & Efektivitas Kas",
                        "Analisis Layanan Populer",
                        "Analisis Pembayaran",
                        "Analisis Status Pesanan di Workshop",
                        "Rekomendasi Operasional & Strategi Bisnis",
                    ),
                    1,
                )
            ]
        )
        with patch("google.genai.Client") as client_class:
            client = client_class.return_value
            client.models.generate_content.return_value.text = response_text
            result = ai.analyze(
                {
                    "total_transactions": 2,
                    "total_order_value": 80000,
                    "payments_received": 50000,
                    "outstanding_balance": 30000,
                    "customer_name": "Nama Rahasia",
                    "phone": "081234567890",
                }
            )

        self.assertFalse(result["is_fallback"])
        self.assertEqual(result["provider"], "Google Gemini (gemini-2.5-flash)")
        client_class.assert_called_once_with(api_key="mock-key")
        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], "gemini-2.5-flash")
        self.assertNotIn("Nama Rahasia", request["contents"])
        self.assertNotIn("081234567890", request["contents"])
        self.assertIn("Analisis Pembayaran", result["sections"])

    def test_question_fallback_uses_aggregates_without_api_key(self):
        ai = AIService(api_key="")
        result = ai.ask_question(
            "Berapa pembayaran yang diterima?",
            {
                "payments_received": 25000,
                "outstanding_balance": 10000,
                "nama_pelanggan": "Nama Rahasia",
            },
        )
        self.assertTrue(result["is_fallback"])
        self.assertIn("25,000", result["answer"])
        self.assertNotIn("Nama Rahasia", result["answer"])

    def test_customer_identity_in_question_is_not_sent_to_gemini(self):
        ai = AIService(api_key="mock-key")
        with patch.object(ai, "_generate_content") as generate_content:
            result = ai.ask_question(
                "Berapa pembayaran Budi Santoso?",
                {"payments_received": 25000},
                private_values=["Budi Santoso", "081234567890"],
            )
        self.assertTrue(result["is_fallback"])
        self.assertIn("Dibatasi privasi", result["provider"])
        generate_content.assert_not_called()


if __name__ == "__main__":
    unittest.main()
