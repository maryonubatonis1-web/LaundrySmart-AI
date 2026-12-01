import time
from typing import Any


def bubble_sort(items: list[dict], key: str, descending: bool = False) -> list[dict]:
    """
    Implementasi manual Bubble Sort pada list of dictionary.
    Tidak menggunakan sorted() atau list.sort() bawaan.
    Mengembalikan copy list yang telah terurut.
    """
    result = [dict(item) for item in items]
    n = len(result)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            left = result[j].get(key)
            right = result[j + 1].get(key)

            # Normalisasi tipe data untuk perbandingan yang aman
            left_val = _normalize_sort_val(left)
            right_val = _normalize_sort_val(right)

            should_swap = left_val < right_val if descending else left_val > right_val
            if should_swap:
                result[j], result[j + 1] = result[j + 1], result[j]
                swapped = True
        if not swapped:
            break
    return result


def bubble_sort_detailed(
    items: list[dict],
    key: str,
    descending: bool = False,
    max_step_records: int = 150
) -> dict[str, Any]:
    """
    Implementasi Bubble Sort manual dengan pencatatan komprehensif
    untuk demonstrasi di Algorithm Lab.

    Mencatat:
    - Perbandingan antar elemen (comparisons count)
    - Pertukaran antar elemen (swaps count)
    - Log langkah perbandingan dan pertukaran
    - Waktu eksekusi (milidetik)
    - Data sebelum dan sesudah
    """
    start_time = time.perf_counter()
    # Salin data agar tidak mengubah data asli secara permanen
    arr = [dict(item) for item in items]
    n = len(arr)

    comparisons_count = 0
    swaps_count = 0
    steps = []

    for pass_idx in range(n):
        swapped = False
        for j in range(0, n - pass_idx - 1):
            comparisons_count += 1
            left_item = arr[j]
            right_item = arr[j + 1]

            left_raw = left_item.get(key)
            right_raw = right_item.get(key)

            left_val = _normalize_sort_val(left_raw)
            right_val = _normalize_sort_val(right_raw)

            should_swap = left_val < right_val if descending else left_val > right_val

            if len(steps) < max_step_records:
                action_text = (
                    f"TUKAR: '{left_raw}' ↔ '{right_raw}'"
                    if should_swap
                    else f"TETAP: '{left_raw}' {'<=' if not descending else '>='} '{right_raw}'"
                )
                steps.append({
                    "pass": pass_idx + 1,
                    "comparison": comparisons_count,
                    "index_pair": (j, j + 1),
                    "left_id": left_item.get("id", f"[{j}]"),
                    "right_id": right_item.get("id", f"[{j+1}]"),
                    "left_val": left_raw,
                    "right_val": right_raw,
                    "swapped": should_swap,
                    "description": f"Pass {pass_idx + 1}, Cek [{j}] & [{j+1}]: {action_text}"
                })

            if should_swap:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
                swaps_count += 1

        # Optimasi Bubble Sort: jika tidak ada pertukaran pada satu lintasan, data sudah terurut
        if not swapped:
            if len(steps) < max_step_records:
                steps.append({
                    "pass": pass_idx + 1,
                    "comparison": comparisons_count,
                    "index_pair": (-1, -1),
                    "left_id": "-",
                    "right_id": "-",
                    "left_val": "-",
                    "right_val": "-",
                    "swapped": False,
                    "description": f"Pass {pass_idx + 1}: Tidak ada pertukaran data. Proses dihentikan lebih awal (sudah terurut sempurna)."
                })
            break

    elapsed = (time.perf_counter() - start_time) * 1000

    return {
        "sorted_items": arr,
        "original_items": [dict(item) for item in items],
        "comparisons_count": comparisons_count,
        "swaps_count": swaps_count,
        "steps": steps,
        "elapsed_ms": round(elapsed, 4),
        "key": key,
        "descending": descending,
        "item_count": n,
    }


def _normalize_sort_val(val: Any) -> Any:
    """Mengonversi nilai agar dapat diperbandingkan tanpa TypeError di Python."""
    if val is None:
        return ""
    if isinstance(val, (int, float)):
        return val
    try:
        # Coba parse float jika numerik
        return float(val)
    except (ValueError, TypeError):
        return str(val).lower()
