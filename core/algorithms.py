"""Manual search and sorting algorithms used by the Algorithm Lab."""

import random
import time
from datetime import date, datetime, timedelta
from typing import Any

from config import ORDER_STATUSES, PAYMENT_STATUSES, SERVICE_CATALOG


def _normalized(value: Any) -> tuple[int, Any]:
    if value is None:
        return (0, "")
    if isinstance(value, bool):
        return (1, int(value))
    if isinstance(value, (int, float)):
        return (1, float(value))
    if isinstance(value, (date, datetime)):
        return (2, value.isoformat())
    return (3, str(value).casefold())


def _compare(left: Any, right: Any) -> int:
    left_value = _normalized(left)
    right_value = _normalized(right)
    if left_value < right_value:
        return -1
    if left_value > right_value:
        return 1
    return 0


def linear_search(
    items: list[dict[str, Any]],
    key: str,
    target: Any,
) -> dict[str, Any]:
    started = time.perf_counter()
    comparisons = 0
    found_index = None
    for index, item in enumerate(items):
        comparisons += 1
        if _compare(item.get(key), target) == 0:
            found_index = index
            break
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "index": found_index,
        "item": items[found_index] if found_index is not None else None,
        "comparisons": comparisons,
        "swaps": 0,
        "elapsed_ms": elapsed_ms,
    }


def binary_search(
    sorted_items: list[dict[str, Any]],
    key: str,
    target: Any,
) -> dict[str, Any]:
    """Search an ascending list; sorting/preparation time is measured separately."""
    started = time.perf_counter()
    low = 0
    high = len(sorted_items) - 1
    comparisons = 0
    found_index = None
    while low <= high:
        middle = (low + high) // 2
        comparisons += 1
        comparison = _compare(sorted_items[middle].get(key), target)
        if comparison == 0:
            found_index = middle
            break
        if comparison < 0:
            low = middle + 1
        else:
            high = middle - 1
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "index": found_index,
        "item": sorted_items[found_index] if found_index is not None else None,
        "comparisons": comparisons,
        "swaps": 0,
        "elapsed_ms": elapsed_ms,
    }


def bubble_sort(
    items: list[dict[str, Any]],
    key: str,
    descending: bool = False,
) -> dict[str, Any]:
    result = [dict(item) for item in items]
    started = time.perf_counter()
    comparisons = 0
    swaps = 0
    for end in range(len(result) - 1, 0, -1):
        changed = False
        for index in range(end):
            comparisons += 1
            relation = _compare(result[index].get(key), result[index + 1].get(key))
            should_swap = relation < 0 if descending else relation > 0
            if should_swap:
                result[index], result[index + 1] = result[index + 1], result[index]
                swaps += 1
                changed = True
        if not changed:
            break
    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "items": result,
        "comparisons": comparisons,
        "swaps": swaps,
        "elapsed_ms": elapsed_ms,
    }


def quick_sort(
    items: list[dict[str, Any]],
    key: str,
    descending: bool = False,
) -> dict[str, Any]:
    result = [dict(item) for item in items]
    started = time.perf_counter()
    comparisons = 0
    swaps = 0
    if len(result) > 1:
        pending = [(0, len(result) - 1)]
        while pending:
            low, high = pending.pop()
            left = low
            right = high
            pivot = result[(low + high) // 2].get(key)

            while left <= right:
                while left <= high:
                    comparisons += 1
                    relation = _compare(result[left].get(key), pivot)
                    advances_left = relation > 0 if descending else relation < 0
                    if advances_left:
                        left += 1
                    else:
                        break
                while right >= low:
                    comparisons += 1
                    relation = _compare(result[right].get(key), pivot)
                    advances_right = relation < 0 if descending else relation > 0
                    if advances_right:
                        right -= 1
                    else:
                        break
                if left <= right:
                    if left < right:
                        result[left], result[right] = result[right], result[left]
                        swaps += 1
                    left += 1
                    right -= 1

            if low < right:
                pending.append((low, right))
            if left < high:
                pending.append((left, high))

    elapsed_ms = (time.perf_counter() - started) * 1000
    return {
        "items": result,
        "comparisons": comparisons,
        "swaps": swaps,
        "elapsed_ms": elapsed_ms,
    }


def generate_simulated_transactions(
    count: int = 1000,
    seed: int = 7,
) -> list[dict[str, Any]]:
    """Create reproducible in-memory demo records; this function never writes files."""
    if isinstance(count, bool) or count < 0:
        raise ValueError("Jumlah data simulasi tidak boleh negatif.")
    generator = random.Random(seed)
    service_names = list(SERVICE_CATALOG)
    result = []
    today = date.today()
    for index in range(1, count + 1):
        service = service_names[(index - 1) % len(service_names)]
        weight = round(generator.uniform(0.5, 8.0), 1)
        price = SERVICE_CATALOG[service]
        total = round(weight * price, 2)
        payment_ratio = generator.choice((0.0, 0.5, 1.0))
        paid = round(total * payment_ratio, 2)
        order_date = today - timedelta(days=generator.randrange(90))
        paid_at = datetime.combine(order_date, datetime.min.time()).replace(
            hour=generator.randrange(8, 20)
        )
        result.append(
            {
                "id": f"SIM-{index:04d}",
                "nama_pelanggan": f"Pelanggan Simulasi {index:04d}",
                "tanggal_transaksi": order_date.isoformat(),
                "jenis_layanan": service,
                "berat_cucian": weight,
                "harga_per_kg": price,
                "total_biaya": total,
                "jumlah_pembayaran": paid,
                "sisa_pembayaran": round(total - paid, 2),
                "status_pembayaran": (
                    PAYMENT_STATUSES[0]
                    if paid == 0
                    else PAYMENT_STATUSES[2]
                    if paid == total
                    else PAYMENT_STATUSES[1]
                ),
                "status_pesanan": generator.choice(ORDER_STATUSES),
                "riwayat_pembayaran": (
                    [{"jumlah": paid, "metode": "Cash", "waktu": paid_at.isoformat()}]
                    if paid > 0
                    else []
                ),
            }
        )
    return result
