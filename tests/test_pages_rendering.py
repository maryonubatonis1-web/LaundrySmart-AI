import unittest
from pages.overview import render as render_overview, _filter_by_period
from pages.transaksi import render as render_transaksi
from pages.algorithm_lab import render as render_lab
from pages.ai_analyst import render as render_ai
from pages.reports import render as render_reports, _filter_report_transactions
from pages.pelanggan import render as render_pelanggan
from services.transaction_service import TransactionService


class PagesIntegrityTests(unittest.TestCase):
    def test_page_imports_and_callable(self):
        """Memverifikasi modul halaman utama memiliki callable render()."""
        pages = [
            ("Overview", render_overview),
            ("Transaksi", render_transaksi),
            ("Pendaftaran Laundry", render_pelanggan),
            ("Algorithm Lab", render_lab),
            ("AI Analyst", render_ai),
            ("Reports", render_reports),
        ]
        for name, func in pages:
            self.assertTrue(callable(func), f"Halaman {name} harus memiliki fungsi render() yang dapat dipanggil.")

    def test_filter_helpers_execution(self):
        """Memverifikasi helper filter pada halaman bekerja tanpa error."""
        txs = TransactionService().get_all()

        # Test overview period filter
        for period in ["Semua Periode", "Hari Ini", "7 Hari Terakhir", "30 Hari Terakhir", "Bulan Ini"]:
            filtered = _filter_by_period(txs, period)
            self.assertIsInstance(filtered, list)

        # Test reports filter
        rep_filtered = _filter_report_transactions(txs, "Semua Periode", None, None)
        self.assertEqual(len(rep_filtered), len(txs))


if __name__ == "__main__":
    unittest.main()
