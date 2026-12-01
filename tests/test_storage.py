import tempfile
import unittest
from pathlib import Path

from utils.storage import read_json, atomic_write_json


class StorageTests(unittest.TestCase):
    def test_atomic_json_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            payload = [{"id": "TR-001", "total": 10000}]
            atomic_write_json(path, payload)
            self.assertEqual(read_json(path, []), payload)

    def test_corrupt_json_is_preserved_and_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            original = "{rusak"
            path.write_text(original, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "dipertahankan"):
                read_json(path, [])
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_wrong_json_root_type_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "dipertahankan"):
                read_json(path, [])
            self.assertEqual(path.read_text(encoding="utf-8"), "{}")


if __name__ == "__main__":
    unittest.main()
