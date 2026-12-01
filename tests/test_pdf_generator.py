import re
import unittest
import zlib

from core.analytics import summarize_transactions
from services.pdf_generator import PDFGenerator


def extract_pdf_stream_text(pdf: bytes) -> bytes:
    parts = []
    for stream in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", pdf, re.S):
        try:
            parts.append(zlib.decompress(stream))
        except zlib.error:
            continue
    return b"\n".join(parts)


class PDFGeneratorTests(unittest.TestCase):
    def test_multi_page_pdf_contains_period_and_financial_sections(self):
        transactions = []
        for index in range(120):
            day = index % 26 + 1
            transactions.append(
                {
                    "id": f"LS-{index:04d}",
                    "nama_pelanggan": f"Pelanggan Uji {index:04d} dengan nama panjang",
                    "tanggal_transaksi": f"2026-11-{day:02d}",
                    "jenis_layanan": "Cuci dan Setrika",
                    "berat_cucian": 2.5,
                    "total_biaya": 17500,
                    "jumlah_pembayaran": 10000,
                    "sisa_pembayaran": 7500,
                    "status_pesanan": "Siap Diambil",
                    "status_pembayaran": "Dibayar Sebagian",
                    "riwayat_pembayaran": [
                        {
                            "jumlah": 10000,
                            "waktu": f"2026-11-{day:02d}T12:00:00",
                        }
                    ],
                }
            )
        report = PDFGenerator().generate_report(
            transactions,
            summarize_transactions(transactions),
            "November 2026",
        )
        pages = re.findall(rb"/Type\s*/Page\b", report)
        content = extract_pdf_stream_text(report)
        self.assertTrue(report.startswith(b"%PDF-"))
        self.assertTrue(report.rstrip().endswith(b"%%EOF"))
        self.assertGreater(len(pages), 1)
        self.assertIn(b"LaundrySmart AI", content)
        self.assertIn(b"Pembayaran diterima", content)

    def test_pdf_always_keeps_required_period_and_total_with_optional_sections_off(self):
        analytics = summarize_transactions([])
        report = PDFGenerator().generate_report(
            [],
            analytics,
            "Hari Ini",
            include={
                "kpis": False,
                "daily": False,
                "transactions": False,
                "unpaid": False,
            },
        )
        content = extract_pdf_stream_text(report)
        self.assertTrue(report.startswith(b"%PDF-"))
        self.assertIn(b"Hari Ini", content)
        self.assertIn(b"Total nilai pesanan", content)


if __name__ == "__main__":
    unittest.main()
