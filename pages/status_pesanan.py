import streamlit as st

from components.header import page_header
from config import ORDER_STATUSES
from services.transaction_service import TransactionService
from services.order_service import OrderService


def render():
    page_header("Status Pesanan", "Perbarui dan pantau tahapan pesanan")
    transaction_service = TransactionService()
    order_service = OrderService()
    transactions = transaction_service.get_all()
    if not transactions:
        st.info("Belum ada transaksi.")
        return

    transaction_id = st.selectbox(
        "Pilih transaksi",
        [item["id"] for item in transactions],
        format_func=lambda value: f"{value} - {next((x['nama_pelanggan'] for x in transactions if x['id'] == value), '')}",
    )
    transaction = transaction_service.get_by_id(transaction_id)
    st.info(f"Status terbaru: **{transaction['status_pesanan']}**")
    status = st.selectbox("Status pesanan", ORDER_STATUSES, index=ORDER_STATUSES.index(transaction["status_pesanan"]))
    if st.button("Perbarui Status", type="primary"):
        success, message = order_service.change_status(transaction_id, status)
        st.success(message) if success else st.error(message)

    history = transaction.get("riwayat_status", [])
    if history:
        st.subheader("Riwayat perubahan status")
        for item in reversed(history):
            st.write(f"- **{item['status']}**  |  {item['waktu'][:19].replace('T', ' ')}")
