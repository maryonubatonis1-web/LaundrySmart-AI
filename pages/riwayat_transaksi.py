import pandas as pd
import streamlit as st

from algorithms.searching import linear_search
from algorithms.sorting import bubble_sort
from components.header import page_header
from services.transaction_service import TransactionService
from utils.formatters import format_rupiah


def render():
    page_header("Riwayat Transaksi", "Cari dan urutkan seluruh transaksi")
    transactions = TransactionService().get_all()
    search = st.text_input("Cari ID transaksi atau nama pelanggan")
    filtered = linear_search(transactions, search, ["id", "nama_pelanggan", "id_pelanggan"])

    col1, col2 = st.columns(2)
    with col1:
        sort_choice = st.selectbox("Urutkan berdasarkan", ["Tanggal terbaru", "Tanggal terlama", "Nilai transaksi terbesar", "Nilai transaksi terkecil"])
    with col2:
        key_map = {
            "Tanggal terbaru": ("tanggal_transaksi", True),
            "Tanggal terlama": ("tanggal_transaksi", False),
            "Nilai transaksi terbesar": ("total_biaya", True),
            "Nilai transaksi terkecil": ("total_biaya", False),
        }
        key, descending = key_map[sort_choice]
    filtered = bubble_sort(filtered, key, descending=descending)

    if not filtered:
        st.info("Belum ada riwayat transaksi yang cocok.")
        return
    frame = pd.DataFrame([
        {
            "ID Transaksi": item["id"],
            "Pelanggan": item["nama_pelanggan"],
            "Tanggal": item["tanggal_transaksi"][:10],
            "Layanan": item["jenis_layanan"],
            "Berat (kg)": item["berat_cucian"],
            "Total": format_rupiah(item["total_biaya"]),
            "Sudah Dibayar": format_rupiah(item["jumlah_pembayaran"]),
            "Status Pembayaran": item["status_pembayaran"],
            "Status Pesanan": item["status_pesanan"],
        }
        for item in filtered
    ])
    st.dataframe(frame, use_container_width=True, hide_index=True)
