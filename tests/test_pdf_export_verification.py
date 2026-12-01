import os
import tempfile
import unittest
from services.report_service import ReportService
from services.transaction_service import TransactionService


class PDFExportVerificationTests(unittest.TestCase):
    def test_pdf_file_structure_and_integrity(self):
        """Memverifikasi bahwa byte PDF yang dihasilkan memiliki struktur file PDF valid (%PDF ... %%EOF)."""
        txs = TransactionService().get_all()
        rep = ReportService()
        pdf_bytes = rep.build_pdf(customers=[], transactions=txs, period_label="Semua Periode")

        self.assertTrue(pdf_bytes.startswith(b"%PDF-1."), "File harus dimulai dengan magic header %PDF-1.x")
        self.assertIn(b"%%EOF", pdf_bytes, "File PDF harus memiliki marker penutup %%EOF")
        self.assertGreater(len(pdf_bytes), 1000, "Ukuran file PDF harus memuat konten valid")

        # Tulis ke file temporer dan verifikasi dapat dibaca ulang
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name

        try:
            self.assertTrue(os.path.exists(tmp_path))
            file_size = os.path.getsize(tmp_path)
            self.assertEqual(file_size, len(pdf_bytes))
            # Baca header langsung dari file fisik
            with open(tmp_path, "rb") as f:
                header = f.read(5)
                self.assertEqual(header, b"%PDF-")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    unittest.main()
