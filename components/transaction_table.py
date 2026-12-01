from typing import Any

import pandas as pd
import streamlit as st

from utils.formatters import format_rupiah, format_weight


def transaction_frame(transactions: list[dict[str, Any]]) -> pd.DataFrame:
    rows = [
        {
            "ID Transaksi": item.get("id", "-"),
            "Pelanggan": item.get("nama_pelanggan", "-"),
            "Layanan": item.get("jenis_layanan", "-"),
            "Berat": format_weight(float(item.get("berat_cucian", 0))),
            "Total": format_rupiah(float(item.get("total_biaya", 0))),
            "Dibayar": format_rupiah(float(item.get("jumlah_pembayaran", 0))),
            "Sisa": format_rupiah(float(item.get("sisa_pembayaran", 0))),
            "Status Laundry": item.get("status_pesanan", "-"),
            "Status Pembayaran": item.get("status_pembayaran", "-"),
        }
        for item in transactions
    ]
    return pd.DataFrame(rows)


def render_transaction_table(
    transactions: list[dict[str, Any]],
    key: str = "transaction_table",
) -> pd.DataFrame:
    frame = transaction_frame(transactions)
    if frame.empty:
        st.info("Belum ada transaksi pada kriteria yang dipilih.")
        return frame
    st.dataframe(
        frame,
        width="stretch",
        hide_index=True,
        key=key,
    )
    return frame
