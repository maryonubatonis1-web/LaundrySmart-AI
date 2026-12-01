from typing import Any

import pandas as pd
import streamlit as st

from components.header import page_header
from core.algorithms import (
    binary_search,
    bubble_sort,
    generate_simulated_transactions,
    linear_search,
    quick_sort,
)
from services.transaction_service import TransactionService
from utils.formatters import format_rupiah


SEARCH_FIELDS = {
    "ID transaksi": ("id", "text"),
    "Nama pelanggan": ("nama_pelanggan", "text"),
    "Jenis layanan": ("jenis_layanan", "text"),
    "Total biaya": ("total_biaya", "number"),
    "Berat cucian": ("berat_cucian", "number"),
}
SORT_FIELDS = {
    "Total biaya": "total_biaya",
    "Berat cucian": "berat_cucian",
    "Tanggal transaksi": "tanggal_transaksi",
    "Nama pelanggan": "nama_pelanggan",
}


def _sample_frame(items: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "ID": item.get("id", "-"),
                "Pelanggan": item.get("nama_pelanggan", "-"),
                "Layanan": item.get("jenis_layanan", "-"),
                "Berat": item.get("berat_cucian", 0),
                "Total": format_rupiah(item.get("total_biaya", 0)),
            }
            for item in items[:10]
        ]
    )


def _target_value(value: str, kind: str) -> Any:
    if kind == "number":
        try:
            return float(value)
        except ValueError as exc:
            raise ValueError("Masukkan nilai angka untuk kriteria pencarian ini.") from exc
    return value.strip()


def _comparison_rows(
    linear: dict[str, Any],
    binary: dict[str, Any],
    preparation: dict[str, Any],
) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Algoritma": "Linear Search",
                "Hasil": "Ditemukan" if linear["item"] is not None else "Tidak ditemukan",
                "Perbandingan": linear["comparisons"],
                "Pertukaran": "—",
                "Waktu pencarian (ms)": f"{linear['elapsed_ms']:.4f}",
                "Waktu persiapan (ms)": "0.0000",
            },
            {
                "Algoritma": "Binary Search",
                "Hasil": "Ditemukan" if binary["item"] is not None else "Tidak ditemukan",
                "Perbandingan": binary["comparisons"],
                "Pertukaran": f"{preparation['swaps']:,} (persiapan)",
                "Waktu pencarian (ms)": f"{binary['elapsed_ms']:.4f}",
                "Waktu persiapan (ms)": f"{preparation['elapsed_ms']:.4f}",
            },
        ]
    )


def render() -> None:
    page_header(
        "Algorithm Lab",
        "Bandingkan pencarian dan pengurutan manual pada dataset yang sama.",
    )
    dataset_choice = st.selectbox(
        "Dataset",
        ("Transaksi aktif", "Simulasi 1.000 transaksi"),
        key="algorithm_dataset",
    )
    active_transactions = TransactionService().get_all()
    dataset = (
        active_transactions
        if dataset_choice == "Transaksi aktif"
        else generate_simulated_transactions(1000)
    )
    st.caption(
        f"Dataset terpilih berisi {len(dataset):,} transaksi. "
        "Dataset simulasi hanya berada di memori dan tidak disimpan ke JSON."
    )
    if dataset:
        st.dataframe(
            _sample_frame(dataset),
            width="stretch",
            hide_index=True,
            key="algorithm_dataset_preview",
        )
    elif dataset_choice == "Transaksi aktif":
        st.info("Belum ada transaksi aktif. Pilih dataset simulasi untuk menjalankan demonstrasi.")

    st.subheader("Konfigurasi perbandingan")
    search_column, target_column, sort_column, direction_column = st.columns(
        [1.2, 1.6, 1.3, 1.4]
    )
    with search_column:
        search_label = st.selectbox(
            "Kriteria pencarian",
            tuple(SEARCH_FIELDS),
            key="algorithm_search_field",
        )
    with target_column:
        query = st.text_input(
            "Nilai yang dicari (cocok persis)",
            key="algorithm_search_target",
        )
    with sort_column:
        sort_label = st.selectbox(
            "Kriteria pengurutan",
            tuple(SORT_FIELDS),
            key="algorithm_sort_field",
        )
    with direction_column:
        descending = st.selectbox(
            "Arah pengurutan",
            ("Ascending", "Descending"),
            key="algorithm_sort_direction",
        ) == "Descending"

    run_comparison = st.button(
        "Jalankan perbandingan",
        type="primary",
        disabled=not dataset,
        key="algorithm_run_comparison",
    )
    if run_comparison:
        if not query.strip():
            st.error("Masukkan nilai yang ingin dicari.")
        else:
            search_key, value_kind = SEARCH_FIELDS[search_label]
            try:
                target = _target_value(query, value_kind)
            except ValueError as exc:
                st.error(str(exc))
            else:
                linear_result = linear_search(dataset, search_key, target)
                preparation = quick_sort(dataset, search_key)
                binary_result = binary_search(
                    preparation["items"],
                    search_key,
                    target,
                )
                bubble_result = bubble_sort(
                    dataset,
                    SORT_FIELDS[sort_label],
                    descending=descending,
                )
                quick_result = quick_sort(
                    dataset,
                    SORT_FIELDS[sort_label],
                    descending=descending,
                )
                st.session_state["algorithm_result"] = {
                    "dataset": dataset_choice,
                    "search_label": search_label,
                    "query": query.strip(),
                    "sort_label": sort_label,
                    "descending": descending,
                    "linear": linear_result,
                    "binary": binary_result,
                    "preparation": preparation,
                    "bubble": bubble_result,
                    "quick": quick_result,
                }

    result = st.session_state.get("algorithm_result")
    result_matches_configuration = (
        result
        and result["dataset"] == dataset_choice
        and result["search_label"] == search_label
        and result["query"] == query.strip()
        and result["sort_label"] == sort_label
        and result["descending"] == descending
    )
    if not result_matches_configuration:
        return

    st.divider()
    st.subheader("Perbandingan pencarian")
    st.caption(
        f"Pencarian nilai **{result['query']}** pada field **{result['search_label']}**. "
        "Binary Search mengurutkan salinan data terlebih dahulu; waktu persiapan dipisahkan "
        "dari waktu pencariannya."
    )
    st.dataframe(
        _comparison_rows(
            result["linear"],
            result["binary"],
            result["preparation"],
        ),
        width="stretch",
        hide_index=True,
        key="algorithm_search_results",
    )
    binary_item = result["binary"]["item"]
    if binary_item is not None:
        st.caption(
            "Binary Search memakai urutan hasil Quick Sort persiapan. "
            f"Total waktu termasuk persiapan: "
            f"{result['preparation']['elapsed_ms'] + result['binary']['elapsed_ms']:.4f} ms."
        )
    else:
        st.caption("Kedua algoritma tidak menemukan nilai tersebut pada dataset yang sama.")

    st.subheader("Perbandingan pengurutan")
    sort_rows = pd.DataFrame(
        [
            {
                "Algoritma": "Bubble Sort",
                "Perbandingan": result["bubble"]["comparisons"],
                "Pertukaran": result["bubble"]["swaps"],
                "Waktu (ms)": f"{result['bubble']['elapsed_ms']:.4f}",
            },
            {
                "Algoritma": "Quick Sort",
                "Perbandingan": result["quick"]["comparisons"],
                "Pertukaran": result["quick"]["swaps"],
                "Waktu (ms)": f"{result['quick']['elapsed_ms']:.4f}",
            },
        ]
    )
    st.dataframe(
        sort_rows,
        width="stretch",
        hide_index=True,
        key="algorithm_sort_results",
    )
    sorted_column_a, sorted_column_b = st.columns(2)
    with sorted_column_a:
        st.markdown("**Bubble Sort · 10 data pertama**")
        st.dataframe(
            _sample_frame(result["bubble"]["items"]),
            width="stretch",
            hide_index=True,
            key="algorithm_bubble_preview",
        )
    with sorted_column_b:
        st.markdown("**Quick Sort · 10 data pertama**")
        st.dataframe(
            _sample_frame(result["quick"]["items"]),
            width="stretch",
            hide_index=True,
            key="algorithm_quick_preview",
        )

    with st.container(border=True):
        st.markdown("**Cara membaca hasil**")
        st.markdown(
            "- **Linear Search — O(n):** memeriksa satu per satu hingga nilai ditemukan "
            "atau seluruh data selesai diperiksa.\n"
            "- **Binary Search — O(log n):** berulang kali membagi ruang pencarian menjadi "
            "dua; pengurutan awalnya memiliki waktu dan pertukaran tersendiri.\n"
            "- **Bubble Sort — O(n²):** membandingkan tetangga berulang kali; data yang "
            "sudah berurutan dapat selesai lebih cepat.\n"
            "- **Quick Sort — O(n log n) rata-rata, O(n²) terburuk:** membagi data dengan "
            "pivot. Angka waktu dapat dipengaruhi ukuran data dan kondisi komputer."
        )
