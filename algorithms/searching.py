import time
from typing import Any


def linear_search(items: list[dict], value: str, fields: list[str]) -> list[dict]:
    """
    Pencarian linier manual: memeriksa setiap elemen satu per satu
    pada list item berdasarkan kecocokan substring pada atribut tertentu.
    """
    needle = value.strip().lower()
    if not needle:
        return list(items)
    results = []
    for item in items:
        for field in fields:
            text = str(item.get(field, "")).lower()
            if needle in text:
                results.append(item)
                break
    return results


def linear_search_detailed(
    items: list[dict],
    query: str,
    attribute: str,
    match_mode: str = "contains"
) -> dict[str, Any]:
    """
    Implementasi Linear Search manual dengan pelacakan langkah (step-by-step trace),
    jumlah elemen yang diperiksa, dan waktu eksekusi untuk keperluan Algorithm Lab.

    Algoritma:
    1. Mulai dari indeks 0 hingga n-1.
    2. Pada setiap indeks i:
       a. Ambil nilai atribut yang dipilih dari elemen ke-i.
       b. Bandingkan nilai tersebut dengan query yang dicari.
       c. Catat log perbandingan langkah ke-i.
       d. Jika cocok, masukkan ke hasil ditemukan.
    3. Kembalikan hasil, log langkah, total elemen yang diperiksa, dan waktu eksekusi.
    """
    start_time = time.perf_counter()
    steps = []
    found_items = []
    needle = query.strip().lower()

    if not needle:
        elapsed = (time.perf_counter() - start_time) * 1000
        return {
            "results": list(items),
            "steps": [{"step": 1, "index": 0, "status": "Query kosong", "detail": "Menampilkan seluruh data tanpa filter."}],
            "checked_count": 0,
            "found_count": len(items),
            "elapsed_ms": round(elapsed, 4),
            "success": True,
        }

    total_checked = 0
    for idx, item in enumerate(items):
        total_checked += 1
        raw_val = item.get(attribute, "")
        target_str = str(raw_val).strip().lower()
        
        is_match = False
        if match_mode == "exact":
            is_match = (target_str == needle)
        else:
            is_match = (needle in target_str)

        step_info = {
            "step": idx + 1,
            "index": idx,
            "item_id": item.get("id", f"Item-{idx}"),
            "attribute": attribute,
            "value": raw_val,
            "query": query,
            "is_match": is_match,
            "detail": f"Langkah {idx + 1}: Periksa indeks [{idx}] ({item.get('id', '-')}) -> '{raw_val}' {'==' if match_mode == 'exact' else 'mengandung'} '{query}' ? -> {'COCOK (Ditemukan)' if is_match else 'TIDAK COCOK'}"
        }
        steps.append(step_info)

        if is_match:
            found_items.append(item)

    elapsed = (time.perf_counter() - start_time) * 1000

    return {
        "results": found_items,
        "steps": steps,
        "checked_count": total_checked,
        "found_count": len(found_items),
        "elapsed_ms": round(elapsed, 4),
        "success": len(found_items) > 0,
    }
