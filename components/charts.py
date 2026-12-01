from collections import defaultdict

import pandas as pd
import plotly.express as px
import streamlit as st


def revenue_chart(transactions: list[dict]) -> None:
    if not transactions:
        st.info("Belum ada transaksi untuk menampilkan grafik pendapatan.")
        return
    totals = defaultdict(float)
    for item in transactions:
        date = str(item["tanggal_transaksi"])[:10]
        totals[date] += float(item["total_biaya"])
    frame = pd.DataFrame({"Tanggal": list(totals.keys()), "Pendapatan": list(totals.values())}).sort_values("Tanggal")
    fig = px.line(frame, x="Tanggal", y="Pendapatan", title="Perkembangan Pendapatan", markers=True)
    fig.update_layout(yaxis_tickprefix="Rp ", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)


def status_chart(transactions: list[dict]) -> None:
    statuses = ["Diterima", "Dicuci", "Dikeringkan", "Disetrika", "Selesai", "Diambil"]
    counts = {status: sum(1 for item in transactions if item["status_pesanan"] == status) for status in statuses}
    frame = pd.DataFrame({"Status": list(counts.keys()), "Jumlah": list(counts.values())})
    fig = px.bar(frame, x="Status", y="Jumlah", title="Jumlah Pesanan berdasarkan Status", text="Jumlah")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
