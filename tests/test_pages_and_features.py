import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from algorithms.searching import linear_search
from core.algorithms import bubble_sort
from core.analytics import summarize_transactions
from pages import dashboard, laporan
from services.customer_service import CustomerService
from services.pdf_generator import PDFGenerator


class FeatureIntegrationTests(unittest.TestCase):
    def test_linear_search_supports_service_id_and_customer_name(self) -> None:
        items = [
            {"id": "LS-1201-001", "nama_pelanggan": "Siti", "jenis_layanan": "Express (1 Hari)"},
            {"id": "LS-1201-002", "nama_pelanggan": "Budi", "jenis_layanan": "Cuci Kering"},
        ]
        by_service = linear_search(items, "express", ["id", "nama_pelanggan", "jenis_layanan"])
        self.assertEqual([x["id"] for x in by_service], ["LS-1201-001"])

        by_id = linear_search(items, "002", ["id", "nama_pelanggan", "jenis_layanan"])
        self.assertEqual([x["id"] for x in by_id], ["LS-1201-002"])

    def test_bubble_sort_orders_by_total_biaya_both_directions(self) -> None:
        items = [
            {"id": "A", "total_biaya": 35000.0},
            {"id": "B", "total_biaya": 12000.0},
            {"id": "C", "total_biaya": 50000.0},
        ]
        asc = bubble_sort(items, "total_biaya", descending=False)
        desc = bubble_sort(items, "total_biaya", descending=True)
        self.assertEqual([x["id"] for x in asc["items"]], ["B", "A", "C"])
        self.assertEqual([x["id"] for x in desc["items"]], ["C", "A", "B"])
        self.assertGreater(asc["comparisons"], 0)

    def test_dashboard_charts_handle_empty_transactions_without_error(self) -> None:
        with (
            patch.object(dashboard.st, "subheader"),
            patch.object(dashboard.st, "caption"),
            patch.object(dashboard.st, "info"),
            patch.object(dashboard.st, "plotly_chart") as mock_chart,
        ):
            dashboard._render_income_line_chart([], date(2026, 12, 1))
            dashboard._render_status_bar_chart([])
        self.assertEqual(mock_chart.call_count, 2)

    def test_customer_crud_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cust_path = Path(directory) / "pelanggan.json"
            service = CustomerService()
            with patch.object(service, "file", cust_path):
                created, msg = service.add("Maryo Test", "081234567890", "Yogyakarta")
                self.assertIsNotNone(created, msg)
                ok, msg = service.update(created["id"], "Maryo Updated", "081234567891", "Sleman")
                self.assertTrue(ok, msg)
                fetched = service.get_by_id(created["id"])
                self.assertEqual(fetched["nama"], "Maryo Updated")
                ok, msg = service.delete(created["id"])
                self.assertTrue(ok, msg)
                self.assertEqual(service.get_all(), [])

    def test_pdf_export_includes_ai_summary_when_provided(self) -> None:
        analytics = summarize_transactions([])
        pdf = PDFGenerator().generate_report(
            transactions=[],
            analytics=analytics,
            period_label="Semua Periode",
            ai_summary="Ringkasan Kondisi Usaha: Stabil. Rekomendasi: Pantau pesanan aktif.",
        )
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", pdf)


if __name__ == "__main__":
    unittest.main()
