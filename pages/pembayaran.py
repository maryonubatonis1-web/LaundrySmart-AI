from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from algorithms.searching import linear_search
from components.header import page_header
from config import PAYMENT_METHODS, PAYMENT_STATUSES
from core.algorithms import bubble_sort
from services.payment_service import PaymentService
from services.transaction_service import TransactionService
from utils.calculations import payment_totals_by_day
from utils.formatters import format_date, format_rupiah


PAGE_SIZE = 10


def _payment_rows(transactions: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "ID Transaksi": item.get("id", "-"),
            "Pelanggan": item.get("nama_pelanggan", "-"),
            "Tanggal": format_date(item.get("tanggal_transaksi", "")),
            "Total tagihan": format_rupiah(item.get("total_biaya", 0)),
            "Dibayar": format_rupiah(item.get("jumlah_pembayaran", 0)),
            "Sisa": format_rupiah(item.get("sisa_pembayaran", 0)),
            "Status": item.get("status_pembayaran", "-"),
            "Metode terakhir": item.get("metode_pembayaran") or "—",
        }
        for item in transactions
    ])


def render() -> None:
    page_header(
        "Manajemen Pembayaran",
        "Cari tagihan, catat pembayaran sebagian atau pelunasan, dan tinjau riwayat.",
    )
    transactions = TransactionService().get_all()
    total_due = sum(float(item.get("sisa_pembayaran", 0)) for item in transactions)
    partial_count = sum(
        item.get("status_pembayaran") == "Dibayar Sebagian" for item in transactions
    )
    unpaid_count = sum(
        item.get("status_pembayaran") == "Belum Dibayar" for item in transactions
    )
    today = date.today()
    paid_today = payment_totals_by_day(transactions, today, today).get(today, 0.0)

    kpis = st.columns(4)
    kpis[0].metric("Tagihan belum lunas", format_rupiah(total_due))
    kpis[1].metric("Belum dibayar", f"{unpaid_count:,}")
    kpis[2].metric("Dibayar sebagian", f"{partial_count:,}")
    kpis[3].metric("Pembayaran hari ini", format_rupiah(paid_today))

    search_column, status_column, method_column = st.columns([2, 1, 1])
    with search_column:
        query = st.text_input(
            "Cari ID atau nama pelanggan",
            key="payments_search",
            placeholder="Ketik ID atau nama pelanggan",
        ).strip().casefold()
    with status_column:
        status_filter = st.selectbox(
            "Status pembayaran",
            ("Semua status", *PAYMENT_STATUSES),
            key="payments_status_filter",
        )
    with method_column:
        method_filter = st.selectbox(
            "Metode",
            ("Semua metode", *PAYMENT_METHODS),
            key="payments_method_filter",
        )

    filtered = transactions
    if query:
        filtered = linear_search(filtered, query, ["id", "nama_pelanggan"])
    if status_filter != "Semua status":
        filtered = [
            item for item in filtered
            if item.get("status_pembayaran") == status_filter
        ]
    if method_filter != "Semua metode":
        filtered = [
            item for item in filtered
            if item.get("metode_pembayaran") == method_filter
        ]
    filtered = bubble_sort(filtered, "tanggal_transaksi", descending=True)["items"]

    page_count = max(1, (len(filtered) + PAGE_SIZE - 1) // PAGE_SIZE)
    current_page = min(max(int(st.session_state.get("payments_page", 1)), 1), page_count)
    st.session_state["payments_page"] = current_page
    start_index = (current_page - 1) * PAGE_SIZE
    page_items = filtered[start_index : start_index + PAGE_SIZE]
    st.caption(f"{len(filtered)} tagihan ditemukan.")
    if page_items:
        st.dataframe(
            _payment_rows(page_items),
            width="stretch",
            hide_index=True,
            key="payments_table",
        )
    else:
        st.info("Tidak ada tagihan yang cocok dengan pencarian atau filter.")

    previous_column, page_column, next_column = st.columns([1, 2, 1])
    with previous_column:
        if st.button(
            "Sebelumnya",
            disabled=current_page <= 1,
            key="payments_previous_page",
        ):
            st.session_state["payments_page"] = current_page - 1
            st.rerun()
    with page_column:
        st.caption(f"Halaman {current_page} dari {page_count}")
    with next_column:
        if st.button(
            "Berikutnya",
            disabled=current_page >= page_count,
            key="payments_next_page",
        ):
            st.session_state["payments_page"] = current_page + 1
            st.rerun()

    if not transactions:
        return
    st.divider()
    st.subheader("Detail dan pencatatan pembayaran")
    all_items = sorted(
        transactions,
        key=lambda item: str(item.get("tanggal_transaksi", "")),
        reverse=True,
    )
    transactions_by_id = {item["id"]: item for item in all_items}
    transaction_id = st.selectbox(
        "Pilih transaksi",
        list(transactions_by_id),
        format_func=lambda selected_id: (
            f"{selected_id} · "
            f"{transactions_by_id[selected_id].get('nama_pelanggan', '-')} · "
            f"{transactions_by_id[selected_id].get('status_pembayaran', '-')}"
        ),
        key="payment_detail_transaction",
    )
    transaction = transactions_by_id[transaction_id]
    total = float(transaction.get("total_biaya", 0))
    paid = float(transaction.get("jumlah_pembayaran", 0))
    balance = float(transaction.get("sisa_pembayaran", 0))
    detail_columns = st.columns(4)
    detail_columns[0].metric("Total tagihan", format_rupiah(total))
    detail_columns[1].metric("Sudah dibayar", format_rupiah(paid))
    detail_columns[2].metric("Sisa tagihan", format_rupiah(balance))
    detail_columns[3].metric("Status", transaction.get("status_pembayaran", "—"))

    if balance > 0:
        method = st.selectbox(
            "Metode pembayaran baru",
            ("Pilih metode", *PAYMENT_METHODS),
            key="payment_method",
        )
        received_amount = st.number_input(
            "Nominal diterima (Rp)",
            min_value=0.0,
            value=balance,
            step=1000.0,
            key=f"payment_received_{transaction_id}_{balance:.2f}",
        )
        is_cash = method == "Cash"
        change = max(received_amount - balance, 0) if is_cash else 0
        applied_amount = min(received_amount, balance)
        if is_cash and change:
            st.caption(
                f"Dialokasikan ke tagihan: {format_rupiah(applied_amount)} · "
                f"Kembalian: {format_rupiah(change)}"
            )
        elif not is_cash:
            st.caption(
                "Untuk QRIS/transfer, masukkan nominal yang benar-benar diterima; "
                "nominal tidak boleh melebihi sisa tagihan."
            )

        payment_verified = True
        if method in ("QRIS", "Transfer Bank"):
            st.warning(
                "Pembayaran digital belum terhubung ke penyedia pembayaran. "
                "Verifikasi dana masuk secara manual sebelum mencatatnya."
            )
            payment_verified = st.checkbox(
                "Saya sudah memastikan dana pembayaran benar-benar masuk",
                key=(
                    f"payment_verified_{transaction_id}_{method}_"
                    f"{received_amount:.2f}"
                ),
            )
        if st.button(
            "Catat pembayaran",
            type="primary",
            disabled=(
                method not in PAYMENT_METHODS
                or received_amount <= 0
                or not payment_verified
            ),
            key="payment_record",
        ):
            if received_amount > balance and not is_cash:
                st.error("Nominal non-tunai tidak boleh melebihi sisa tagihan.")
            else:
                success, message = PaymentService().record(
                    transaction_id,
                    applied_amount,
                    method,
                )
                if success:
                    suffix = (
                        f" Kembalian {format_rupiah(change)}."
                        if is_cash and change
                        else ""
                    )
                    st.success(f"{message}{suffix}")
                    st.rerun()
                else:
                    st.error(message)
    else:
        st.success("Tagihan ini sudah lunas.")

    payment_history = transaction.get("riwayat_pembayaran", [])
    if payment_history:
        st.markdown("**Riwayat pembayaran**")
        history_rows = [
            {
                "Waktu": format_date(item.get("waktu", "")),
                "Nominal": format_rupiah(item.get("jumlah", 0)),
                "Metode": item.get("metode", "—"),
            }
            for item in reversed(payment_history)
        ]
        st.dataframe(
            pd.DataFrame(history_rows),
            width="stretch",
            hide_index=True,
            key="payment_history_table",
        )
    elif paid > 0:
        st.info("Data pembayaran ini berasal dari transaksi lama; riwayat rinci tidak tersedia.")
