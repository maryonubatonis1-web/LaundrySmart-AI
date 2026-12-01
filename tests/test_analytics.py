import unittest
from datetime import date

from core.analytics import filter_transactions_by_period, summarize_transactions


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.transactions = [
            {
                "id": "TR-1",
                "tanggal_transaksi": "2026-11-25T10:00:00",
                "jenis_layanan": "Cuci Kering",
                "berat_cucian": 2,
                "total_biaya": 10000,
                "jumlah_pembayaran": 5000,
                "sisa_pembayaran": 5000,
                "status_pesanan": "Siap Diambil",
                "status_pembayaran": "Dibayar Sebagian",
                "riwayat_pembayaran": [
                    {"jumlah": 2000, "waktu": "2026-11-26T09:00:00"},
                    {"jumlah": 3000, "waktu": "2026-11-27T09:00:00"},
                ],
            },
            {
                "id": "TR-2",
                "tanggal_transaksi": "2026-11-26T10:00:00",
                "jenis_layanan": "Cuci Kering",
                "berat_cucian": 3,
                "total_biaya": 20000,
                "jumlah_pembayaran": 10000,
                "sisa_pembayaran": 10000,
                "status_pesanan": "Antre",
                "status_pembayaran": "Dibayar Sebagian",
                "riwayat_pembayaran": [
                    {"jumlah": 10000, "waktu": "2026-11-26T11:00:00"}
                ],
            },
        ]

    def test_order_value_and_actual_payment_are_separate_and_period_aware(self):
        summary = summarize_transactions(
            self.transactions,
            date(2026, 11, 26),
            date(2026, 11, 26),
        )
        self.assertEqual(summary["total_transactions"], 1)
        self.assertEqual(summary["total_order_value"], 20000)
        self.assertEqual(summary["payments_received"], 12000)
        self.assertEqual(summary["outstanding_balance"], 10000)
        self.assertEqual(summary["total_weight_kg"], 3)
        self.assertEqual(summary["service_counts"], {"Cuci Kering": 1})
        self.assertEqual(summary["order_status_counts"], {"Antre": 1})
        self.assertEqual(
            summary["daily_order_value"],
            [{"date": "2026-11-26", "amount": 20000.0}],
        )
        self.assertEqual(
            summary["daily_payments_received"],
            [{"date": "2026-11-26", "amount": 12000.0}],
        )

    def test_all_time_payment_total_uses_transaction_payment_totals(self):
        summary = summarize_transactions(self.transactions)
        self.assertEqual(summary["total_order_value"], 30000)
        self.assertEqual(summary["payments_received"], 15000)

    def test_period_filter_handles_custom_bounds_and_invalid_dates(self):
        transactions = self.transactions + [
            {"id": "TR-bad", "tanggal_transaksi": "not-a-date"}
        ]
        filtered = filter_transactions_by_period(
            transactions,
            "Rentang Tanggal Kustom",
            date(2026, 11, 26),
            date(2026, 11, 25),
        )
        self.assertEqual([item["id"] for item in filtered], ["TR-1", "TR-2"])


if __name__ == "__main__":
    unittest.main()
