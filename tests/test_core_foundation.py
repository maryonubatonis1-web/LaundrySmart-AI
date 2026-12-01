import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from core.data_manager import (
    DataCorruptionError,
    add_transaction,
    delete_transaction,
    generate_transaction_id,
    get_transaction_by_id,
    load_transactions,
    save_transactions,
    update_transaction,
)
from core.validators import (
    validate_date,
    validate_name,
    validate_payment_amount,
    validate_service,
    validate_weight,
    validate_whatsapp,
)
from utils.formatters import format_date, format_rupiah, format_weight


def transaction(transaction_id="TRX-TEST-1", weight=2.0, paid=5000.0):
    total = weight * 7000
    return {
        "id": transaction_id,
        "nama_pelanggan": "Pelanggan Uji",
        "nomor_telepon": "081234567890",
        "tanggal_transaksi": "2026-11-26T10:00:00",
        "jenis_layanan": "Cuci Kering",
        "berat_cucian": weight,
        "harga_per_kg": 7000,
        "total_biaya": total,
        "jumlah_pembayaran": paid,
        "sisa_pembayaran": total - paid,
        "status_pembayaran": "Dibayar Sebagian",
        "status_pesanan": "Antre",
    }


class CoreDataManagerTests(unittest.TestCase):
    def test_create_load_add_get_update_delete_and_id_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            self.assertEqual(load_transactions(path), [])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), [])

            existing = transaction()
            generated_id = generate_transaction_id([existing], path)
            self.assertRegex(generated_id, r"^LS-\d{4}-\d{3,}$")
            self.assertNotEqual(generated_id, existing["id"])

            added = add_transaction(existing, path)
            self.assertEqual(get_transaction_by_id(added["id"], path), existing)
            updated = update_transaction(
                added["id"],
                {
                    "berat_cucian": 3.0,
                    "total_biaya": 21000.0,
                    "jumlah_pembayaran": 7000.0,
                    "sisa_pembayaran": 14000.0,
                },
                path,
            )
            self.assertEqual(updated["berat_cucian"], 3.0)
            self.assertEqual(load_transactions(path), [updated])
            self.assertTrue(delete_transaction(added["id"], path))
            self.assertFalse(delete_transaction(added["id"], path))
            self.assertIsNone(get_transaction_by_id(added["id"], path))

    def test_duplicate_ids_and_invalid_data_are_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            initial = transaction()
            save_transactions([initial], path)
            original = path.read_bytes()

            with self.assertRaisesRegex(ValueError, "duplikat"):
                save_transactions([initial, dict(initial)], path)
            invalid = transaction("TRX-TEST-2", paid=15000)
            with self.assertRaises(ValueError):
                add_transaction(invalid, path)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(load_transactions(path), [initial])

    def test_corrupted_json_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            original = b'{"incomplete":'
            path.write_bytes(original)

            with self.assertRaises(DataCorruptionError):
                load_transactions(path)

            self.assertEqual(path.read_bytes(), original)

    def test_concurrent_additions_do_not_drop_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"

            def add_one(index):
                add_transaction(
                    transaction(f"TRX-THREAD-{index}"),
                    path,
                )

            with ThreadPoolExecutor(max_workers=8) as executor:
                list(executor.map(add_one, range(16)))

            saved = load_transactions(path)
            self.assertEqual(len(saved), 16)
            self.assertEqual(len({item["id"] for item in saved}), 16)


class ValidatorAndFormatterTests(unittest.TestCase):
    def test_input_validation(self):
        self.assertTrue(validate_name("Dewi"))
        self.assertFalse(validate_name(" "))
        self.assertTrue(validate_whatsapp("+62 812-3456-7890"))
        self.assertFalse(validate_whatsapp("12345"))
        self.assertTrue(validate_weight(1.5))
        self.assertFalse(validate_weight(float("inf")))
        self.assertTrue(validate_date("2026-11-26"))
        self.assertFalse(validate_date("2026-13-40"))
        self.assertTrue(validate_service("Cuci Kering"))
        self.assertFalse(validate_service("Tidak Ada"))
        self.assertTrue(validate_payment_amount(0))
        self.assertFalse(validate_payment_amount(-1))
        self.assertFalse(validate_payment_amount(100, maximum=50))

    def test_currency_date_and_weight_formatting(self):
        self.assertEqual(format_rupiah(7000), "Rp7.000")
        self.assertEqual(format_rupiah(0), "Rp0")
        self.assertEqual(format_date("2026-11-26"), "26-11-2026")
        self.assertEqual(format_weight(1.0), "1 kg")
        self.assertEqual(format_weight(1.5), "1,5 kg")


if __name__ == "__main__":
    unittest.main()
