from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from components.header import page_header
from components.metric_card import metric_card
from components.transaction_table import render_transaction_table
from config import ORDER_STATUSES
from services.transaction_service import TransactionService
from utils.calculations import payment_totals_by_day
from utils.formatters import format_rupiah


_STATUS_COLORS = {
    "Antre": "#F59E0B",
    "Sedang Dicuci": "#0284C7",
    "Sedang Dikeringkan": "#6366F1",
    "Siap Diambil": "#16A34A",
    "Sudah Diambil": "#64748B",
}


def _transaction_date(transaction: dict[str, Any]) -> date | None:
    value = transaction.get("tanggal_transaksi")
    try:
        return datetime.fromisoformat(str(value)[:19]).date()
    except (TypeError, ValueError):
        return None


def _render_income_line_chart(
    transactions: list[dict[str, Any]],
    today: date,
) -> None:
    st.subheader("Pendapatan diterima · 7 hari terakhir")
    chart_start = today - timedelta(days=6)
    daily_income = payment_totals_by_day(transactions, chart_start, today)
    frame = pd.DataFrame(
        [
            {"Tanggal": day, "Pembayaran diterima": amount}
            for day, amount in daily_income.items()
        ]
    )
    if frame.empty:
        st.info("Belum ada data pembayaran dalam periode ini.")
        return

    frame["Tanggal"] = pd.to_datetime(frame["Tanggal"])
    frame["Warna"] = frame["Tanggal"].dt.date.apply(
        lambda chart_day: "#2563EB" if chart_day == today else "#93C5FD"
    )
    figure = px.line(
        frame,
        x="Tanggal",
        y="Pembayaran diterima",
        markers=True,
        color_discrete_sequence=["#93C5FD"],
    )
    figure.update_traces(
        marker={"color": frame["Warna"].tolist(), "size": 8},
        line={"color": "#93C5FD", "width": 2},
    )
    figure.update_layout(
        showlegend=False,
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        height=320,
        margin={"l": 10, "r": 10, "t": 15, "b": 10},
        xaxis={"showgrid": False},
        yaxis={"showgrid": True, "gridcolor": "#E5E7EB", "tickprefix": "Rp"},
    )
    if float(frame["Pembayaran diterima"].sum()) == 0.0:
        figure.update_yaxes(range=[0, 10000])
        st.caption("Belum ada penerimaan kas dalam 7 hari terakhir.")
    st.plotly_chart(figure, width="stretch", key="dashboard_income_chart")


def _render_status_bar_chart(filtered: list[dict[str, Any]]) -> None:
    st.subheader("Distribusi status pesanan")
    rows = [
        {
            "Status Pesanan": status,
            "Jumlah": sum(1 for item in filtered if item.get("status_pesanan") == status),
        }
        for status in ORDER_STATUSES
    ]
    frame = pd.DataFrame(rows)
    figure = px.bar(
        frame,
        x="Status Pesanan",
        y="Jumlah",
        text="Jumlah",
        color="Status Pesanan",
        color_discrete_map=_STATUS_COLORS,
    )
    figure.update_traces(textposition="outside", cliponaxis=False)
    figure.update_layout(
        showlegend=False,
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        height=320,
        margin={"l": 10, "r": 10, "t": 15, "b": 10},
        xaxis={"showgrid": False, "title": ""},
        yaxis={"showgrid": True, "gridcolor": "#E5E7EB", "dtick": 1},
    )
    if not filtered:
        figure.update_yaxes(range=[0, 2])
        st.caption("Belum ada transaksi pada rentang tanggal ini.")
    st.plotly_chart(figure, width="stretch", key="dashboard_status_chart")


def render() -> None:
    page_header(
        "Overview Dashboard",
        "Pantau transaksi, penerimaan pembayaran, dan status operasional.",
    )
    today = date.today()
    start_default = today - timedelta(days=6)
    date_range = st.date_input(
        "Filter tanggal transaksi",
        value=(start_default, today),
        key="dashboard_date_range",
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = end_date = date_range
    if not isinstance(start_date, date) or not isinstance(end_date, date):
        start_date, end_date = start_default, today
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    transactions = TransactionService().get_all()
    filtered = [
        transaction
        for transaction in transactions
        if (transaction_date := _transaction_date(transaction)) is not None
        and start_date <= transaction_date <= end_date
    ]
    today_income = payment_totals_by_day(transactions, today, today).get(today, 0.0)
    processing = sum(
        transaction.get("status_pesanan") in ("Sedang Dicuci", "Sedang Dikeringkan")
        for transaction in filtered
    )
    ready = sum(
        transaction.get("status_pesanan") == "Siap Diambil"
        for transaction in filtered
    )

    metric_columns = st.columns(4)
    metrics = [
        ("Transaksi masuk", f"{len(filtered):,}", "Pada rentang tanggal"),
        ("Pembayaran hari ini", format_rupiah(today_income), "Dari riwayat pembayaran"),
        ("Sedang diproses", f"{processing:,}", "Cuci, pengeringan, atau setrika"),
        ("Siap diambil", f"{ready:,}", "Belum diserahkan ke pelanggan"),
    ]
    for column, (label, value, helper) in zip(metric_columns, metrics):
        with column:
            metric_card(label, value, helper)

    chart_col_1, chart_col_2 = st.columns([1.15, 0.85])
    with chart_col_1:
        _render_income_line_chart(transactions, today)
    with chart_col_2:
        _render_status_bar_chart(filtered)

    st.subheader("Status operasional")
    status_columns = st.columns(len(ORDER_STATUSES))
    for column, status in zip(status_columns, ORDER_STATUSES):
        count = sum(item.get("status_pesanan") == status for item in filtered)
        with column:
            metric_card(status, f"{count:,}")

    st.subheader("Transaksi terbaru")
    recent = sorted(
        filtered,
        key=lambda transaction: str(transaction.get("tanggal_transaksi", "")),
        reverse=True,
    )[:5]
    render_transaction_table(recent, key="dashboard_recent_transactions")

    if st.button("Laundry baru", type="primary", key="dashboard_new_laundry"):
        st.session_state["pending_navigation"] = "Pendaftaran Laundry"
        st.rerun()
