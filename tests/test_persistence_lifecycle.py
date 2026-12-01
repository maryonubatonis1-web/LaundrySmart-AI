import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from services.transaction_service import TransactionService


class PersistenceLifecycleTests(unittest.TestCase):
    def test_json_persistence_across_service_instances(self):
        """Menguji bahwa data tersimpan permanen di file JSON dan dapat dibaca ulang oleh instance baru."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transaksi.json"
            service1 = TransactionService()
            with patch.object(service1, "file", path):
                initial_count = len(service1.get_all())

                new_tx, msg = service1.add(
                    customer_name="QA Tester Lifecycle",
                    service_type="Cuci Kering",
                    weight=2.5,
                    price_per_kg=7000.0,
                    paid_amount=17500.0,
                    order_status="Antre",
                    phone="0899999999",
                    note="Test lifecycle persistence"
                )
                self.assertIsNotNone(new_tx)
                created_id = new_tx["id"]

            service2 = TransactionService()
            with patch.object(service2, "file", path):
                all_tx_after = service2.get_all()
                self.assertEqual(len(all_tx_after), initial_count + 1)

                fetched = service2.get_by_id(created_id)
                self.assertIsNotNone(fetched)
                self.assertEqual(fetched["nama_pelanggan"], "QA Tester Lifecycle")
                self.assertEqual(fetched["total_biaya"], 17500.0)
                self.assertEqual(fetched["status_pembayaran"], "Lunas")
                self.assertEqual(fetched["status_pesanan"], "Antre")

                service2.delete(created_id)
                self.assertEqual(len(service2.get_all()), initial_count)
                self.assertIsNone(service2.get_by_id(created_id))


if __name__ == "__main__":
    unittest.main()
