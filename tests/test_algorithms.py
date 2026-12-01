import unittest

from algorithms.searching import linear_search, linear_search_detailed
from algorithms.sorting import bubble_sort, bubble_sort_detailed


class AlgorithmTests(unittest.TestCase):
    def test_linear_search_by_id_and_name(self):
        items = [
            {"id": "PL-001", "nama": "Budi"},
            {"id": "PL-002", "nama": "Ani"},
        ]
        self.assertEqual(len(linear_search(items, "PL-001", ["id"])), 1)
        self.assertEqual(linear_search(items, "ani", ["nama"])[0]["id"], "PL-002")

    def test_linear_search_detailed_contains_and_not_found(self):
        items = [
            {"id": "TR-1", "nama_pelanggan": "ARYO", "total_biaya": 70000},
            {"id": "TR-2", "nama_pelanggan": "Budi", "total_biaya": 35000},
            {"id": "TR-3", "nama_pelanggan": "Ani", "total_biaya": 50000},
        ]
        # Kasus ditemukan
        res_found = linear_search_detailed(items, "aryo", "nama_pelanggan", match_mode="contains")
        self.assertTrue(res_found["success"])
        self.assertEqual(res_found["found_count"], 1)
        self.assertEqual(res_found["checked_count"], 3)
        self.assertEqual(len(res_found["steps"]), 3)
        self.assertEqual(res_found["results"][0]["id"], "TR-1")

        # Kasus tidak ditemukan
        res_not_found = linear_search_detailed(items, "Zul", "nama_pelanggan", match_mode="contains")
        self.assertFalse(res_not_found["success"])
        self.assertEqual(res_not_found["found_count"], 0)
        self.assertEqual(res_not_found["checked_count"], 3)

        # Kasus exact match
        res_exact = linear_search_detailed(items, "Budi", "nama_pelanggan", match_mode="exact")
        self.assertTrue(res_exact["success"])
        self.assertEqual(res_exact["results"][0]["id"], "TR-2")

        # Kasus query kosong
        res_empty = linear_search_detailed(items, "", "nama_pelanggan")
        self.assertEqual(res_empty["found_count"], 3)

    def test_bubble_sort_descending_and_empty(self):
        items = [{"nilai": 30}, {"nilai": 10}, {"nilai": 20}]
        descending = bubble_sort(items, "nilai", descending=True)
        ascending = bubble_sort(items, "nilai")
        self.assertEqual([item["nilai"] for item in descending], [30, 20, 10])
        self.assertEqual([item["nilai"] for item in ascending], [10, 20, 30])
        self.assertEqual(bubble_sort([], "nilai"), [])

    def test_bubble_sort_detailed_diverse_datasets(self):
        # 1. Dataset numerik total biaya
        items_cost = [
            {"id": "TR-1", "total_biaya": 50000},
            {"id": "TR-2", "total_biaya": 20000},
            {"id": "TR-3", "total_biaya": 80000},
        ]
        res = bubble_sort_detailed(items_cost, "total_biaya", descending=False)
        sorted_totals = [x["total_biaya"] for x in res["sorted_items"]]
        self.assertEqual(sorted_totals, [20000, 50000, 80000])
        self.assertGreater(res["comparisons_count"], 0)
        self.assertGreater(res["swaps_count"], 0)
        self.assertGreater(len(res["steps"]), 0)
        # Verifikasi data asli tidak termutasi
        self.assertEqual([x["total_biaya"] for x in items_cost], [50000, 20000, 80000])

        # 2. Dataset float bobot desimal
        items_weights = [
            {"id": "A", "berat": 10.5},
            {"id": "B", "berat": 2.3},
            {"id": "C", "berat": 7.8},
            {"id": "D", "berat": 1.2},
        ]
        res_wt = bubble_sort_detailed(items_weights, "berat", descending=False)
        self.assertEqual([x["berat"] for x in res_wt["sorted_items"]], [1.2, 2.3, 7.8, 10.5])

        # 3. Dataset string alfabetik descending
        items_names = [
            {"id": "1", "nama": "Candra"},
            {"id": "2", "nama": "Andi"},
            {"id": "3", "nama": "Budi"},
        ]
        res_names = bubble_sort_detailed(items_names, "nama", descending=True)
        self.assertEqual([x["nama"] for x in res_names["sorted_items"]], ["Candra", "Budi", "Andi"])

        # 4. Dataset yang sudah terurut (Optimasi Early Exit)
        already_sorted = [{"val": 1}, {"val": 2}, {"val": 3}]
        res_early = bubble_sort_detailed(already_sorted, "val", descending=False)
        self.assertEqual(res_early["swaps_count"], 0)
        self.assertEqual(len(already_sorted), 3)


if __name__ == "__main__":
    unittest.main()
