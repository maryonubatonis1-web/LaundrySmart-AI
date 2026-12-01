import unittest
from datetime import date

from utils.calculations import (
    calculate_total,
    calculate_balance,
    payment_status,
    normalize_payment_status,
    normalize_order_status,
    payment_totals_by_day,
)


class CalculationTests(unittest.TestCase):
    def test_calculate_total(self):
        self.assertEqual(calculate_total(3.5, 7000), 24500.0)
        self.assertEqual(calculate_total(5.0, 8000), 40000.0)

    def test_calculate_balance_and_status(self):
        self.assertEqual(calculate_balance(40000, 15000), 25000.0)
        self.assertEqual(calculate_balance(40000, 40000), 0.0)
        self.assertEqual(calculate_balance(40000, 50000), 0.0)

        # Spesifikasi: Belum Dibayar, Dibayar Sebagian, Lunas
        self.assertEqual(payment_status(40000, 0), "Belum Dibayar")
        self.assertEqual(payment_status(40000, 15000), "Dibayar Sebagian")
        self.assertEqual(payment_status(40000, 40000), "Lunas")

    def test_normalize_payment_status(self):
        self.assertEqual(normalize_payment_status("Belum Bayar"), "Belum Dibayar")
        self.assertEqual(normalize_payment_status("Belum Dibayar"), "Belum Dibayar")
        self.assertEqual(normalize_payment_status("Belum Lunas"), "Dibayar Sebagian")
        self.assertEqual(normalize_payment_status("Dibayar Sebagian"), "Dibayar Sebagian")
        self.assertEqual(normalize_payment_status("Lunas"), "Lunas")

    def test_normalize_order_status(self):
        # Lima status pengerjaan resmi
        self.assertEqual(normalize_order_status("Diterima"), "Antre")
        self.assertEqual(normalize_order_status("Antre"), "Antre")
        self.assertEqual(normalize_order_status("Dicuci"), "Sedang Dicuci")
        self.assertEqual(normalize_order_status("Dikeringkan"), "Sedang Dikeringkan")
        self.assertEqual(normalize_order_status("Disetrika"), "Sedang Dikeringkan")
        self.assertEqual(normalize_order_status("Proses"), "Sedang Dicuci")
        self.assertEqual(normalize_order_status("Selesai"), "Siap Diambil")
        self.assertEqual(normalize_order_status("Diambil"), "Sudah Diambil")

    def test_payment_totals_by_day_uses_payment_history(self):
        totals = payment_totals_by_day(
            [
                {
                    "riwayat_pembayaran": [
                        {"jumlah": 2500, "waktu": "2026-11-26T09:00:00"},
                        {"jumlah": 1500, "waktu": "2026-11-26T13:00:00"},
                        {"jumlah": 900, "waktu": "2026-11-25T13:00:00"},
                        {"jumlah": "invalid", "waktu": "2026-11-26T14:00:00"},
                    ]
                }
            ],
            date(2026, 11, 26),
            date(2026, 11, 27),
        )
        self.assertEqual(totals, {
            date(2026, 11, 26): 4000,
            date(2026, 11, 27): 0.0,
        })


if __name__ == "__main__":
    unittest.main()
