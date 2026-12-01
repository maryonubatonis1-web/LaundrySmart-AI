import json
import unittest
from services.transaction_service import TransactionService
from services.ai_service import AIService
from services.report_service import ReportService


class IntegrationPipelineTests(unittest.TestCase):
    def test_full_pipeline_flow(self):
        # 1. Transaction service
        tx_srv = TransactionService()
        txs = tx_srv.get_all()
        self.assertIsInstance(txs, list)
        self.assertGreater(len(txs), 0)

        # 2. AI Service structured analysis
        ai = AIService()
        summary = {
            "total_transaksi": len(txs),
            "total_pendapatan": sum(float(x.get("total_biaya", 0)) for x in txs),
            "rata_rata_transaksi": 35000.0,
            "total_berat": 20.0,
            "total_dibayar": 50000.0,
            "total_sisa": 20000.0,
            "layanan_populer": {"Cuci Kering": 2, "Cuci dan Setrika": 1},
            "status_pesanan": {"Antre": 1, "Sedang Dicuci": 1, "Siap Diambil": 1},
            "status_pembayaran": {"Lunas": 2, "Dibayar Sebagian": 1},
            "pesanan_belum_selesai": 2
        }
        res = ai.analyze(summary)
        self.assertTrue(res["ok"])
        self.assertIn("sections", res)
        self.assertEqual(len(res["sections"]), 6)

        # 3. Report PDF Generation dengan AI Summary
        rep = ReportService()
        ai_summary_snippet = res["sections"].get("Ringkasan Kondisi Usaha", "")
        pdf_bytes = rep.build_pdf([], txs, period_label="Semua Periode", ai_summary=ai_summary_snippet)
        self.assertGreater(len(pdf_bytes), 500)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        # 4. JSON Export and Import Validation
        exported_str = tx_srv.export_transactions_json()
        parsed_json = json.loads(exported_str)
        is_valid, msg, items = tx_srv.validate_imported_data(parsed_json)
        self.assertTrue(is_valid)
        self.assertEqual(len(items), len(txs))


if __name__ == "__main__":
    unittest.main()
