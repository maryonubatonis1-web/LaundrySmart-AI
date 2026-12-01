import unittest

from core.algorithms import (
    binary_search,
    bubble_sort,
    generate_simulated_transactions,
    linear_search,
    quick_sort,
)


def is_ordered(items, key, descending=False):
    for index in range(len(items) - 1):
        left = items[index][key]
        right = items[index + 1][key]
        if descending and left < right:
            return False
        if not descending and left > right:
            return False
    return True


class ManualAlgorithmTests(unittest.TestCase):
    def test_linear_and_binary_search_count_comparisons(self):
        items = [
            {"id": "TR-1", "total_biaya": 900},
            {"id": "TR-2", "total_biaya": 300},
            {"id": "TR-3", "total_biaya": 600},
            {"id": "TR-4", "total_biaya": 1200},
        ]
        linear = linear_search(items, "id", "tr-3")
        self.assertEqual(linear["item"]["id"], "TR-3")
        self.assertEqual(linear["comparisons"], 3)
        self.assertGreaterEqual(linear["elapsed_ms"], 0)

        preparation = quick_sort(items, "id")
        binary = binary_search(preparation["items"], "id", "TR-3")
        self.assertEqual(binary["item"]["id"], "TR-3")
        self.assertLessEqual(binary["comparisons"], 3)
        self.assertGreaterEqual(preparation["elapsed_ms"], 0)
        self.assertGreaterEqual(binary["elapsed_ms"], 0)

    def test_bubble_and_quick_sort_order_both_directions_without_mutating_input(self):
        original = [
            {"id": "a", "value": 8},
            {"id": "b", "value": 2},
            {"id": "c", "value": 5},
            {"id": "d", "value": 1},
        ]
        for descending in (False, True):
            bubble = bubble_sort(original, "value", descending)
            quick = quick_sort(original, "value", descending)
            self.assertTrue(is_ordered(bubble["items"], "value", descending))
            self.assertTrue(is_ordered(quick["items"], "value", descending))
            self.assertEqual(bubble["comparisons"] > 0, True)
            self.assertEqual(quick["comparisons"] > 0, True)
            self.assertGreaterEqual(bubble["swaps"], 0)
            self.assertGreaterEqual(quick["swaps"], 0)
            self.assertGreaterEqual(bubble["elapsed_ms"], 0)
            self.assertGreaterEqual(quick["elapsed_ms"], 0)
        self.assertEqual([item["value"] for item in original], [8, 2, 5, 1])

    def test_thousand_simulated_records_are_sorted_without_being_persisted(self):
        dataset = generate_simulated_transactions(1000)
        self.assertEqual(len(dataset), 1000)
        self.assertEqual(len({item["id"] for item in dataset}), 1000)
        self.assertEqual(dataset, generate_simulated_transactions(1000))

        quick = quick_sort(dataset, "total_biaya")
        self.assertEqual(len(quick["items"]), 1000)
        self.assertTrue(is_ordered(quick["items"], "total_biaya"))
        bubble = bubble_sort(dataset, "total_biaya")
        self.assertEqual(len(bubble["items"]), 1000)
        self.assertTrue(is_ordered(bubble["items"], "total_biaya"))


if __name__ == "__main__":
    unittest.main()
