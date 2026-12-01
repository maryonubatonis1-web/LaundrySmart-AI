import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services.payment_service import PaymentService
from services.order_service import OrderService
from services.report_service import ReportService
from services.transaction_service import TransactionService
from utils.storage import atomic_write_json, read_json


def valid_transaction(
    transaction_id: str = "TR-1",
    total: float = 10000,
    paid: float = 0,
) -> dict:
    return {
        "id": transaction_id,
        "nama_pelanggan": "Pelanggan Uji",
        "nomor_telepon": "081234567890",
        "tanggal_transaksi": "2026-11-26T10:00:00",
        "jenis_layanan": "Cuci Kering",
        "berat_cucian": 1.0,
        "harga_per_kg": total,
        "total_biaya": total,
        "jumlah_pembayaran": paid,
        "sisa_pembayaran": total - paid,
        "status_pembayaran": (
            "Belum Dibayar" if paid == 0 else "Lunas" if paid >= total else "Dibayar Sebagian"
        ),
        "status_pesanan": "Antre",
        "metode_pembayaran": "",
        "riwayat_pembayaran": [],
        "riwayat_status": [{"status": "Antre", "waktu": "2026-11-26T10:00:00"}],
    }


class ServiceTests(unittest.TestCase):
    def test_payment_overpayment_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            atomic_write_json(path, [valid_transaction()])
            service = PaymentService()
            with patch.object(service, "file", path):
                success, message = service.record("TR-1", 12000)
                self.assertFalse(success)
                self.assertIn("tidak boleh melebihi", message)

    def test_payment_method_and_history_are_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            atomic_write_json(path, [valid_transaction()])
            service = PaymentService()
            with patch.object(service, "file", path):
                success, _ = service.record("TR-1", 7000, "QRIS")
                self.assertTrue(success)
                saved = read_json(path, [])[0]
                self.assertEqual(saved["metode_pembayaran"], "QRIS")
                self.assertEqual(saved["riwayat_pembayaran"][0]["jumlah"], 7000)
                self.assertEqual(saved["riwayat_pembayaran"][0]["metode"], "QRIS")
                self.assertEqual(saved["sisa_pembayaran"], 3000)

    def test_method_can_be_added_to_paid_legacy_transaction(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            atomic_write_json(
                path,
                [valid_transaction("TR-1", total=21000, paid=21000)],
            )
            service = PaymentService()
            with patch.object(service, "file", path):
                success, _ = service.set_payment_method("TR-1", "Transfer Bank")
                self.assertTrue(success)
                self.assertEqual(read_json(path, [])[0]["metode_pembayaran"], "Transfer Bank")

    def test_one_kg_at_7000_is_recorded_as_a_paid_order(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            service = TransactionService()
            with patch.object(service, "file", path):
                transaction, _ = service.add(
                    customer_name="Contoh Pelanggan",
                    service_type="Cuci Kering",
                    weight=1,
                    price_per_kg=7000,
                    paid_amount=7000,
                    payment_method="Cash",
                )
                self.assertIsNotNone(transaction)
                self.assertRegex(transaction["id"], r"^LS-\d{4}-\d{3,}$")
                self.assertEqual(transaction["total_biaya"], 7000)
                self.assertEqual(transaction["jumlah_pembayaran"], 7000)
                self.assertEqual(transaction["sisa_pembayaran"], 0)
                self.assertEqual(transaction["status_pembayaran"], "Lunas")

    def test_import_preserves_payment_method_and_history(self):
        service = TransactionService()
        valid, _, imported = service.validate_imported_data([{
            "id": "TR-1",
            "nama_pelanggan": "Contoh Pelanggan",
            "berat_cucian": 1,
            "harga_per_kg": 7000,
            "jumlah_pembayaran": 7000,
            "metode_pembayaran": "QRIS",
            "riwayat_pembayaran": [
                {"jumlah": 7000, "metode": "QRIS", "waktu": "2026-11-26T04:00:00"}
            ],
        }])
        self.assertTrue(valid)
        self.assertEqual(imported[0]["metode_pembayaran"], "QRIS")
        self.assertEqual(imported[0]["riwayat_pembayaran"][0]["metode"], "QRIS")

    def test_order_status_history_is_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            atomic_write_json(path, [valid_transaction()])
            service = OrderService()
            with patch.object(service, "file", path):
                success, _ = service.change_status("TR-1", "Sedang Dicuci")
                self.assertTrue(success)
                saved = read_json(path, [])
                self.assertEqual(saved[0]["status_pesanan"], "Sedang Dicuci")
                self.assertEqual(saved[0]["riwayat_status"][-1]["status"], "Sedang Dicuci")

    def test_registration_payment_and_status_flow_persists_to_one_transaction(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            transactions = TransactionService()
            payments = PaymentService()
            orders = OrderService()
            with (
                patch.object(transactions, "file", path),
                patch.object(payments, "file", path),
                patch.object(orders, "file", path),
            ):
                transaction, message = transactions.add(
                    customer_name="Pelanggan Uji",
                    service_type="Cuci Kering",
                    weight=2,
                    price_per_kg=6000,
                    phone="081234567890",
                    estimated_date="2026-11-28",
                )
                self.assertIsNotNone(transaction, message)
                transaction_id = transaction["id"]

                success, message = payments.record(transaction_id, 5000, "Cash")
                self.assertTrue(success, message)
                self.assertEqual(
                    transactions.get_by_id(transaction_id)["status_pembayaran"],
                    "Dibayar Sebagian",
                )

                success, message = payments.record(transaction_id, 7000, "QRIS")
                self.assertTrue(success, message)
                success, message = orders.change_status(transaction_id, "Siap Diambil")
                self.assertTrue(success, message)

                persisted = transactions.get_by_id(transaction_id)
                self.assertEqual(persisted["jumlah_pembayaran"], 12000)
                self.assertEqual(persisted["sisa_pembayaran"], 0)
                self.assertEqual(persisted["status_pembayaran"], "Lunas")
                self.assertEqual(persisted["status_pesanan"], "Siap Diambil")
                self.assertEqual(len(persisted["riwayat_pembayaran"]), 2)
                self.assertEqual(persisted["riwayat_status"][-1]["status"], "Siap Diambil")

    def test_transaction_crud_operations(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            service = TransactionService()
            with patch.object(service, "file", path):
                # 1. Add
                tx, msg = service.add(
                    customer_name="Budi",
                    service_type="Cuci dan Setrika",
                    weight=3.0,
                    price_per_kg=8000.0,
                    paid_amount=10000.0,
                    order_status="Antre",
                    phone="08123456789",
                    customer_id="PL-TEST",
                    payment_method="Cash",
                )
                self.assertIsNotNone(tx)
                self.assertEqual(tx["total_biaya"], 24000.0)
                self.assertEqual(tx["sisa_pembayaran"], 14000.0)
                # Status pembayaran resmi: Dibayar Sebagian
                self.assertEqual(tx["status_pembayaran"], "Dibayar Sebagian")
                self.assertEqual(tx["status_pesanan"], "Antre")
                self.assertEqual(tx["customer_id"], "PL-TEST")
                self.assertEqual(tx["riwayat_pembayaran"][0]["jumlah"], 10000.0)

                # 2. Update
                ok, u_msg = service.update(
                    transaction_id=tx["id"],
                    customer_name="Budi Santoso",
                    service_type="Cuci dan Setrika",
                    weight=3.0,
                    price_per_kg=8000.0,
                    paid_amount=24000.0,
                    order_status="Siap Diambil",
                    note="Pakaian wangi"
                )
                self.assertTrue(ok)
                updated = service.get_by_id(tx["id"])
                self.assertEqual(updated["status_pembayaran"], "Lunas")
                self.assertEqual(updated["status_pesanan"], "Siap Diambil")

                # 3. Delete
                del_ok, del_msg = service.delete(tx["id"])
                self.assertTrue(del_ok)
                self.assertIsNone(service.get_by_id(tx["id"]))

    def test_pdf_report_is_not_empty_and_valid(self):
        sample_transactions = [
            {
                "id": "TRX-20261126-A1B2",
                "nama_pelanggan": "Nadia Putri",
                "tanggal_transaksi": "2026-11-26T10:00:00",
                "jenis_layanan": "Cuci dan Setrika",
                "berat_cucian": 5.0,
                "total_biaya": 45000.0,
                "jumlah_pembayaran": 45000.0,
                "sisa_pembayaran": 0.0,
                "status_pembayaran": "Lunas",
                "status_pesanan": "Siap Diambil"
            }
        ]
        pdf = ReportService().build_pdf([], sample_transactions, period_label="November 2026", ai_summary="Kondisi usaha sangat sehat.")
        self.assertGreater(len(pdf), 100)
        self.assertTrue(bytes(pdf).startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
